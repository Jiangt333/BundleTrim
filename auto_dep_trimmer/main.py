import argparse
import sys
import os
import subprocess
import logging
import time
from datetime import datetime
from utils.logger import setup_logger
from utils.lambda_main import prepare_entry_script
from pipeline.trim import run_trim_passes
from support.library_backup import (
    original_backup_path as _original_backup_path,
    backup_original_libraries as _backup_original_libraries,
    restore_original_libraries as _restore_original_libraries,
    cleanup_original_backups as _cleanup_original_backups,
)

logger = setup_logger()


def _load_optional_env_files() -> None:
    """
    Load KEY=VALUE from optional local files (only fills keys not already in os.environ).
    Put secrets in auto_dep_trimmer/.env once — no need to export every shell session.
    Searched paths (first hit wins): <this_dir>/.env, <this_dir>/auto_trimmer.env
    """
    base = os.path.dirname(os.path.abspath(__file__))
    for name in (".env", "auto_trimmer.env"):
        path = os.path.join(base, name)
        if not os.path.isfile(path):
            continue
        loaded = 0
        try:
            with open(path, "r", encoding="utf-8") as ef:
                for raw in ef:
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("export "):
                        line = line[7:].strip()
                    if "=" not in line:
                        continue
                    key, _, val = line.partition("=")
                    key, val = key.strip(), val.strip().strip('"').strip("'")
                    if not key:
                        continue
                    if key not in os.environ:
                        os.environ[key] = val
                        loaded += 1
        except OSError as e:
            logger.warning("Could not read env file %s: %s", path, e)
            continue
        logger.info("已加载本地环境文件 %s（仅写入当前 shell 未设置的键，共 %d 项）", path, loaded)
        return


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _apply_branch_feature_args(args) -> None:
    """Bridge CLI feature switches to runtime env knobs."""
    os.environ["AUTO_TRIMMER_LIB_BRANCH_HINTS"] = "1" if bool(args.lib_branch_hints) else "0"
    os.environ["AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS"] = str(int(args.lib_branch_max_call_targets))
    os.environ["AUTO_TRIMMER_LIB_BRANCH_MAX_HINTS_TOTAL"] = str(int(args.lib_branch_max_hints_total))

# Directory for timestamped detailed logs (absolute path under auto_dep_trimmer).
LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log"))

# Top-level names from RECORD to skip as trim roots (tests noise, tooling, common AWS SDK if desired).
_SCOPE_EXCLUDED_TOP_LEVEL = frozenset(
    {
        "tests",
        "testing",
        "test",
        "bin",
        "Scripts",
        "boto3",
        "botocore",
        "s3transfer",
        "urllib3",
        "dateutil",
        "jmespath",
    }
)


def _normalize_req_name(req_name):
    return req_name.lower().replace("-", "_")


def _parse_requirement_names(target_dir):
    """Return list of normalized package names from requirements.txt, or [] if no file."""
    req_file = os.path.join(target_dir, "requirements.txt")
    if not os.path.isfile(req_file):
        return []
    names = []
    with open(req_file, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            req = line.split(";")[0].strip()
            for sep in ("==", ">=", "<=", "~=", "!=", ">", "<"):
                if sep in req:
                    req = req.split(sep)[0].strip()
                    break
            names.append(_normalize_req_name(req))
    return names


def _requirement_satisfied(target_dir, req_name, entries=None):
    """Return True if target_dir has a dir or .dist-info matching req_name (or python_X -> X)."""
    if entries is None:
        entries = os.listdir(target_dir)
    entry_norm_map = {_normalize_req_name(e): e for e in entries}
    if req_name in entry_norm_map:
        p = os.path.join(target_dir, entry_norm_map[req_name])
        if os.path.isdir(p) or os.path.isfile(p):
            return True
    if req_name.startswith("python_"):
        alt = req_name[7:]
        if alt in entry_norm_map:
            p = os.path.join(target_dir, entry_norm_map[alt])
            if os.path.isdir(p) or os.path.isfile(p):
                return True
    for e in entries:
        if e.endswith(".dist-info"):
            # e.g. python_snappy-0.7.3.dist-info -> package part is before first "-"
            pkg_part = e.replace(".dist-info", "").split("-")[0]
            if _normalize_req_name(pkg_part) == req_name:
                return True
    return False


def _ensure_requirements_installed(target_dir):
    """If requirements.txt exists and any dependency is missing, run pip install -r requirements.txt -t . in target_dir."""
    req_names = _parse_requirement_names(target_dir)
    if not req_names:
        return
    entries = os.listdir(target_dir)
    missing = [n for n in req_names if not _requirement_satisfied(target_dir, n, entries)]
    if not missing:
        logger.info("Requirements already present in target dir; skipping pip install.")
        return
    req_file = os.path.join(target_dir, "requirements.txt")
    logger.info("Installing dependencies from requirements.txt into target dir (missing: %s).", missing)
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-t", "."],
            cwd=target_dir,
            check=True,
            capture_output=True,
            timeout=300,
        )
        logger.info("pip install -r requirements.txt -t . completed.")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, Exception) as e:
        err_msg = ""
        if isinstance(e, subprocess.CalledProcessError) and e.stderr:
            err_msg = e.stderr.decode("utf-8", errors="replace")[:500]
        elif isinstance(e, subprocess.TimeoutExpired):
            err_msg = "pip install timed out (300s)."
        else:
            err_msg = str(e)
        logger.error("依赖安装失败: %s", err_msg)
        logger.error(
            "请手动将依赖安装到当前工程目录下，例如在工程目录下执行: pip install -r requirements.txt -t ."
        )
        raise SystemExit(1)


def _record_path_top_level(rel_path):
    """First path component of a RECORD entry (POSIX-style in wheels)."""
    if not rel_path or ".." in rel_path:
        return None
    rel_path = rel_path.replace("\\", "/").strip()
    if not rel_path or rel_path.startswith("."):
        return None
    return rel_path.split("/")[0]


def _collect_library_paths_from_records(target_dir):
    """
    Build library_paths by scanning all *.dist-info/RECORD under target_dir.
    Aggregates top-level directory (or single .py module) names — does not rely on top_level.txt.
    """
    target_dir = os.path.abspath(target_dir)
    roots = set()
    dist_info_dirs = [
        d for d in os.listdir(target_dir) if d.endswith(".dist-info") and os.path.isdir(os.path.join(target_dir, d))
    ]
    for dname in sorted(dist_info_dirs):
        record_path = os.path.join(target_dir, dname, "RECORD")
        if not os.path.isfile(record_path):
            continue
        try:
            with open(record_path, "r", encoding="utf-8") as rf:
                for raw in rf:
                    line = raw.strip()
                    if not line:
                        continue
                    rel = line.split(",", 1)[0].strip()
                    top = _record_path_top_level(rel)
                    if not top:
                        continue
                    low = top.lower()
                    if low.endswith(".dist-info") or low.endswith(".egg-info"):
                        continue
                    if low in {x.lower() for x in _SCOPE_EXCLUDED_TOP_LEVEL}:
                        continue
                    # skip stray binary-only roots (e.g. _cffi_backend....so)
                    if top.endswith((".so", ".pyd", ".dll", ".dylib")):
                        continue
                    full = os.path.join(target_dir, top)
                    if os.path.isdir(full):
                        roots.add(os.path.abspath(full))
                    elif top.endswith(".py") and os.path.isfile(full):
                        roots.add(os.path.abspath(full))
        except OSError:
            continue

    # Filter: excluded by case-insensitive name match on basename
    excluded_lower = {x.lower() for x in _SCOPE_EXCLUDED_TOP_LEVEL}
    filtered = []
    for p in sorted(roots):
        base = os.path.basename(p)
        if base.lower() in excluded_lower:
            continue
        if os.path.isdir(p) or (os.path.isfile(p) and p.endswith(".py")):
            filtered.append(p)
    return filtered


def _collect_library_paths(target_dir):
    # 1) Primary: merge all *.dist-info/RECORD → top-level package dirs (robust vs missing top_level.txt)
    library_paths = _collect_library_paths_from_records(target_dir)
    if library_paths:
        logger.info(
            "library_paths 由 *.dist-info/RECORD 自动聚合得到，共 %d 个根: %s",
            len(library_paths),
            library_paths,
        )

    # 2) If RECORD produced nothing, use dist-info top_level.txt / egg-info
    if not library_paths:
        for d in os.listdir(target_dir):
            if d.endswith(".dist-info") or d.endswith(".egg-info"):
                top_level = os.path.join(target_dir, d, "top_level.txt")
                if os.path.exists(top_level):
                    with open(top_level, "r") as f:
                        for line in f:
                            top_name = line.strip()
                            if not top_name:
                                continue
                            pkg_path = os.path.join(target_dir, top_name)
                            if os.path.isdir(pkg_path) or os.path.isfile(pkg_path + ".py"):
                                library_paths.append(pkg_path if os.path.isdir(pkg_path) else (pkg_path + ".py"))

    # 3) Fallback: parse requirements.txt and match directory/module names
    if not library_paths:
        req_file = os.path.join(target_dir, "requirements.txt")
        if os.path.exists(req_file):
            req_names = []
            with open(req_file, "r") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    req = line.split(";")[0].strip()
                    for sep in ("==", ">=", "<=", "~=", "!=", ">", "<"):
                        if sep in req:
                            req = req.split(sep)[0].strip()
                            break
                    req_names.append(_normalize_req_name(req))

            entries = os.listdir(target_dir)
            for req_name in req_names:
                for entry in entries:
                    entry_norm = _normalize_req_name(entry)
                    entry_path = os.path.join(target_dir, entry)
                    if entry_norm == req_name and os.path.isdir(entry_path):
                        library_paths.append(entry_path)
                    if entry_norm == f"{req_name}.py" and os.path.isfile(entry_path):
                        library_paths.append(entry_path)
                # e.g. requirements "python-snappy" -> req_name "python_snappy"; match dir "snappy"
                if req_name.startswith("python_"):
                    alt_name = req_name[7:]
                    for entry in entries:
                        entry_norm = _normalize_req_name(entry)
                        entry_path = os.path.join(target_dir, entry)
                        if entry_norm == alt_name and os.path.isdir(entry_path):
                            library_paths.append(entry_path)
                        if entry_norm == f"{alt_name}.py" and os.path.isfile(entry_path):
                            library_paths.append(entry_path)

    # Deduplicate and keep existing paths only
    uniq = []
    seen = set()
    for lp in library_paths:
        ab = os.path.abspath(lp)
        if ab not in seen and (os.path.isdir(ab) or os.path.isfile(ab)):
            seen.add(ab)
            uniq.append(ab)
    return uniq


def main():
    _load_optional_env_files()

    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and installed dependencies")
    llm_group = parser.add_mutually_exclusive_group()
    llm_group.add_argument(
        "--with-llm",
        action="store_true",
        help="Enable LLM-generated tests and multi-round trimming (needs AUTO_TRIMMER_LLM_API_KEY and optional BASE_URL/MODEL).",
    )
    llm_group.add_argument(
        "--with-llm-contract",
        action="store_true",
        dest="with_llm_contract",
        help="One-shot: stage1 contract draft → terminal yes/no → write approved → stage2 tests + trim (mutually exclusive with --with-llm).",
    )
    parser.add_argument(
        "--generate-contract",
        action="store_true",
        help="Stage 1 only: AST summary + LLM → autotrim_test_contract.json in target-dir, then exit (no trim).",
    )
    parser.add_argument(
        "--use-test-contract",
        action="store_true",
        help="With --with-llm only: require autotrim_test_contract.approved.json; generate tests from contract + fixtures. (--with-llm-contract always uses the contract flow.)",
    )

    parser.add_argument(
        "--lib-branch-hints",
        dest="lib_branch_hints",
        action="store_true",
        default=True,
        help="Enable static library branch-hints injection into LLM prompts (default: enabled).",
    )
    parser.add_argument(
        "--no-lib-branch-hints",
        dest="lib_branch_hints",
        action="store_false",
        help="Disable static library branch-hints injection.",
    )
    parser.add_argument(
        "--lib-branch-max-call-targets",
        type=int,
        default=_env_int("AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS", 24),
        help="Max distinct static library call targets to analyze for branch hints (default: 24).",
    )
    parser.add_argument(
        "--lib-branch-max-hints-total",
        type=int,
        default=_env_int("AUTO_TRIMMER_LIB_BRANCH_MAX_HINTS_TOTAL", 120),
        help="Max total library branch hints before truncation (default: 120).",
    )

    args = parser.parse_args()
    if args.generate_contract and args.with_llm_contract:
        parser.error("--generate-contract 不能与 --with-llm-contract 同时使用。")
    target_dir = os.path.abspath(args.target_dir)
    lambda_script = os.path.join(target_dir, "lambda.py")

    case_name = os.path.basename(target_dir.rstrip(os.sep)) or "run"
    safe_case = "".join(c if c.isalnum() or c in "._-" else "_" for c in case_name)

    t0 = time.perf_counter()
    try:
        if not os.path.exists(lambda_script):
            logger.error(f"Target script not found: {lambda_script}")
            return
        _main_run(args, target_dir, lambda_script)
    except Exception:
        logger.exception("Pipeline crashed — removing timestamped log.")
        import glob as _glob
        for _f in _glob.glob(os.path.join(LOG_DIR, f"trim_{safe_case}_*.log")):
            try:
                os.remove(_f)
            except Exception:
                pass
        raise
    finally:
        elapsed = time.perf_counter() - t0
        # Subtract LLM API wait time so trimming time is reported accurately
        try:
            from llm.llm_test_generator import llm_wait_seconds as _llm_wait
            llm_wait = _llm_wait
        except Exception:
            llm_wait = 0.0
        trim_time = elapsed - llm_wait
        logger.info("==== 总执行时间: %.2f 秒 (%.2f 分钟) ====", elapsed, elapsed / 60.0)
        if llm_wait > 0:
            logger.info("==== 其中 LLM API 等待: %.2f 秒 (%.2f 分钟) ====", llm_wait, llm_wait / 60.0)
            logger.info("==== 实际瘦身时间（扣除 LLM 等待）: %.2f 秒 (%.2f 分钟) ====", trim_time, trim_time / 60.0)


def _main_run(args, target_dir, lambda_script):
    logger.info("流程计时起点: %s (monotonic 基准已记录)", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    _apply_branch_feature_args(args)
    logger.info(
        "Branch feature switches: lib_branch_hints=%s trace_branch_coverage=always_on max_call_targets=%s max_hints=%s",
        bool(args.lib_branch_hints),
        int(args.lib_branch_max_call_targets),
        int(args.lib_branch_max_hints_total),
    )

    if getattr(args, "use_test_contract", False) and not (
        getattr(args, "with_llm", False) or getattr(args, "with_llm_contract", False)
    ):
        logger.error("--use-test-contract 需要同时指定 --with-llm 或 --with-llm-contract。")
        raise SystemExit(1)

    # 1) Timestamped log under auto_dep_trimmer/log (attach first so all stages are captured)
    os.makedirs(LOG_DIR, exist_ok=True)
    case_name = os.path.basename(target_dir.rstrip(os.sep)) or "run"
    safe_case = "".join(c if c.isalnum() or c in "._-" else "_" for c in case_name)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    detailed_log_path = os.path.abspath(os.path.join(LOG_DIR, f"trim_{safe_case}_{ts}.log"))
    try:
        detailed_handler = logging.FileHandler(detailed_log_path, mode="w", encoding="utf-8")
        detailed_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(detailed_handler)
        logger.info(f"Log directory (timestamped): {LOG_DIR}")
        logger.info(f"Timestamped run log: {detailed_log_path}")
    except Exception as e:
        logger.warning(f"Failed to attach timestamped log handler ({e}).")

    # 2) File log in target_dir (always written)
    log_path = os.path.join(target_dir, "auto_trimmer_steps.log")
    try:
        file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"Failed to attach file log handler ({e}); continuing with console-only.")

    # 3) Prepare a runnable entry script for tracer/oracle (do NOT modify original lambda.py)
    entry_script = prepare_entry_script(lambda_script, handler_name="handler", test_file="data.json")
    logger.info(f"Prepared auto-trim entry script (for tracer/oracle): {entry_script}")

    if getattr(args, "generate_contract", False):
        from llm.llm_test_generator import DEFAULT_API_KEY
        from llm.llm_contract_generator import (
            generate_contract_dict,
            interactive_revise_contract_draft_loop,
            read_contract_user_requirements,
            write_draft_contract,
        )

        if not (DEFAULT_API_KEY or "").strip():
            logger.error(
                "--generate-contract 需要 AUTO_TRIMMER_LLM_API_KEY（与 --with-llm 相同）。"
            )
            raise SystemExit(1)
        rp = os.path.join(target_dir, "requirements.txt")
        requirements_path = rp if os.path.isfile(rp) else None
        assume_yes = (os.environ.get("AUTO_TRIMMER_CONTRACT_ASSUME_YES") or "").strip().lower() in (
            "1",
            "true",
            "yes",
            "y",
        )
        user_req = read_contract_user_requirements(allow_tty_prompt=sys.stdin.isatty() and not assume_yes)
        logger.info("Stage 1: generating test contract draft (LLM + AST)...")
        contract = generate_contract_dict(
            lambda_script,
            requirements_path,
            logger,
            target_dir=target_dir,
            user_requirements=user_req or None,
        )
        out_path = write_draft_contract(target_dir, contract)
        interactive_revise_contract_draft_loop(
            os.path.abspath(out_path),
            lambda_script,
            requirements_path,
            logger,
            target_dir=target_dir,
            assume_yes=assume_yes,
        )
        logger.info("Contract draft written: %s — review/copy to autotrim_test_contract.approved.json for stage 2.", out_path)
        return

    # 4) If requirements.txt exists, ensure dependencies are installed into target dir (pip install -r requirements.txt -t .)
    _ensure_requirements_installed(target_dir)

    library_paths = _collect_library_paths(target_dir)
    logger.info(f"Detected {len(library_paths)} libraries to trim: {library_paths}")

    if not library_paths:
        logger.error("No library paths identified. Aborting.")
        return

    max_trim_passes = _env_int("AUTO_TRIMMER_MAX_TRIM_PASSES", 1)

    if getattr(args, "with_llm_contract", False):
        from llm.llm_integration import run_llm_contract_interactive_pipeline

        rp = os.path.join(target_dir, "requirements.txt")
        requirements_path = rp if os.path.isfile(rp) else None
        run_llm_contract_interactive_pipeline(
            target_dir=target_dir,
            lambda_script=lambda_script,
            entry_script=entry_script,
            library_paths=library_paths,
            logger=logger,
            requirements_path=requirements_path,
        )
        logger.info("Auto-Trimmer (--with-llm-contract) completed successfully.")
        return

    if args.with_llm:
        from llm.llm_integration import run_llm_trim_loop

        rp = os.path.join(target_dir, "requirements.txt")
        requirements_path = rp if os.path.isfile(rp) else None
        run_llm_trim_loop(
            target_dir=target_dir,
            lambda_script=lambda_script,
            entry_script=entry_script,
            library_paths=library_paths,
            logger=logger,
            requirements_path=requirements_path,
            use_test_contract=getattr(args, "use_test_contract", False),
        )
        logger.info("Auto-Trimmer (with LLM) completed successfully.")
        return

    success, _artifacts = run_trim_passes(
        lambda_script=lambda_script,
        entry_script=entry_script,
        library_paths=library_paths,
        logger=logger,
        max_trim_passes=max_trim_passes,
    )
    if not success:
        logger.error("Pipeline failed — removing timestamped log.")
        try:
            if os.path.exists(detailed_log_path):
                os.remove(detailed_log_path)
        except Exception:
            pass
        return
    logger.info("Auto-Trimmer completed successfully.")
    logger.info(f"Full log saved to: {detailed_log_path}")

if __name__ == "__main__":
    main()
