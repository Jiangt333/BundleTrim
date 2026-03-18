import argparse
import sys
import os
import shutil
import subprocess
import logging
from datetime import datetime
from utils.logger import setup_logger
from utils.lambda_main import ensure_lambda_main

logger = setup_logger()
MAX_TRIM_PASSES = 3

# Directory for timestamped detailed logs (absolute path under auto_dep_trimmer).
LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log"))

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


def _collect_library_paths(target_dir):
    library_paths = []

    # 1) Prefer dist-info/egg-info metadata (best for true top-level packages)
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

    # 2) Fallback: parse requirements.txt and match directory/module names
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


def _original_backup_path(library_path):
    return library_path + ".origbak"


def _backup_original_libraries(library_paths):
    for path in library_paths:
        backup_path = _original_backup_path(path)
        if os.path.exists(backup_path):
            continue
        if os.path.isdir(path):
            shutil.copytree(path, backup_path, dirs_exist_ok=True)
        elif os.path.isfile(path):
            shutil.copy2(path, backup_path)


def _restore_original_libraries(library_paths):
    for path in library_paths:
        backup_path = _original_backup_path(path)
        if not os.path.exists(backup_path):
            continue
        if os.path.isdir(backup_path):
            if os.path.exists(path):
                shutil.rmtree(path)
            shutil.copytree(backup_path, path, dirs_exist_ok=True)
        else:
            shutil.copy2(backup_path, path)


def _cleanup_original_backups(library_paths):
    for path in library_paths:
        backup_path = _original_backup_path(path)
        if os.path.isdir(backup_path):
            shutil.rmtree(backup_path)
        elif os.path.exists(backup_path):
            os.remove(backup_path)

def main():
    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and installed dependencies")
    
    args = parser.parse_args()
    target_dir = os.path.abspath(args.target_dir)
    target_script = os.path.join(target_dir, "lambda.py")

    if not os.path.exists(target_script):
        logger.error(f"Target script not found: {target_script}")
        return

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

    # 2) File log in target_dir
    log_path = os.path.join(target_dir, "auto_trimmer_steps.log")
    try:
        file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(file_handler)
        logger.info(f"Target-dir log: {log_path}")
    except Exception as e:
        logger.warning(f"Failed to attach file log handler ({e}); continuing with console-only.")

    # 3) Ensure lambda can be run as script (python lambda.py) for tracer/oracle
    if ensure_lambda_main(target_script, handler_name="handler", test_file="data.json"):
        logger.info("Lambda had no 'if __name__ == \"__main__\":' block; injected one (data.json -> handler).")

    # 4) If requirements.txt exists, ensure dependencies are installed into target dir (pip install -r requirements.txt -t .)
    _ensure_requirements_installed(target_dir)

    library_paths = _collect_library_paths(target_dir)
    logger.info(f"Detected {len(library_paths)} libraries to trim: {library_paths}")

    if not library_paths:
        logger.error("No library paths identified. Aborting.")
        return

    _backup_original_libraries(library_paths)

    prev_signature = None

    for pass_idx in range(1, MAX_TRIM_PASSES + 1):
        logger.info(f"=== Trim pass {pass_idx}/{MAX_TRIM_PASSES} ===")

        # ----- Tracer -----
        logger.info("==== Tracer ====")
        logger.info("[Tracer] 阶段开始")
        from core.tracer import Tracer
        tracer = Tracer(target_script, library_paths)
        covered_lines_map = tracer.run_trace()
        if not covered_lines_map:
            logger.warning("No coverage data collected for the libraries; continuing with empty coverage (static-only trimming).")
            covered_lines_map = {}
        else:
            logger.info(f"Coverage collected for {len(covered_lines_map)} files.")
        logger.info("[Tracer] 阶段结束")

        # ----- Usage -----
        logger.info("==== Usage ====")
        logger.info("[Usage] 阶段开始")
        from core.usage import analyze_target_usage
        target_usage = analyze_target_usage(target_script, library_paths)
        logger.info(f"Detected target package usage: {target_usage}")
        logger.info("[Usage] 阶段结束")

        # ----- SymbolGraph (pre) -----
        logger.info("==== SymbolGraph(pre) ====")
        logger.info("[SymbolGraph(pre)] 阶段开始")
        from core.symbol_graph import LibrarySymbolGraph
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(pre)] 阶段结束")

        # ----- PackageEntrySlimmer -----
        logger.info("==== PackageEntrySlimmer ====")
        logger.info("[PackageEntrySlimmer] 阶段开始")
        if any(covered_lines_map.values()):
            from core.package_slimmer import PackageEntrySlimmer
            PackageEntrySlimmer(library_paths, target_usage, pre_slim_graph).slim()
            logger.info("Package entry slimming completed.")
        else:
            logger.info("No per-line coverage available; skipping PackageEntrySlimmer (will rely on HDD only).")
        logger.info("[PackageEntrySlimmer] 阶段结束")

        # ----- 补全 covered_lines_map -----
        logger.info("==== 补全 covered_lines_map ====")
        logger.info("[补全 covered_lines_map] 阶段开始")
        for lp in library_paths:
            if os.path.isdir(lp):
                for root, dirs, files in os.walk(lp):
                    for file in files:
                        if file.endswith(".py"):
                            fullpath = os.path.join(root, file)
                            if fullpath not in covered_lines_map:
                                covered_lines_map[fullpath] = set()
            elif os.path.isfile(lp) and lp.endswith(".py"):
                if lp not in covered_lines_map:
                    covered_lines_map[lp] = set()
        logger.info("[补全 covered_lines_map] 阶段结束")

        # ----- SymbolGraph (完整) -----
        logger.info("==== SymbolGraph(完整) ====")
        logger.info("[SymbolGraph(完整)] 阶段开始")
        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(完整)] 阶段结束")

        # ----- ASTRewriter -----
        logger.info("==== ASTRewriter ====")
        logger.info("[ASTRewriter] 阶段开始")
        if any(covered_lines_map.values()):
            from core.rewriter import ASTRewriter
            rewriter = ASTRewriter(library_paths, covered_lines_map, symbol_graph)
            rewriter.rewrite()
            logger.info("Coverage-based rewriting completed.")
        else:
            logger.info("No per-line coverage available; skipping ASTRewriter (will rely on package slimming + HDD).")
        logger.info("[ASTRewriter] 阶段结束")

        # ----- HDD -----
        logger.info("==== HDD ====")
        logger.info("[HDD] 阶段开始")
        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }
        from core.hdd import HDDController
        hdd = HDDController(target_script, library_paths, protected_files=protected_files)
        success = hdd.prune(covered_lines_map)
        logger.info("[HDD] 阶段结束")

        if not success:
            _restore_original_libraries(library_paths)
            logger.error("Trimming failed or broke the script. Check logs.")
            return

        hdd.cleanup()

        signature = tuple(sorted((path, tuple(sorted(lines))) for path, lines in covered_lines_map.items() if lines))
        if signature == prev_signature:
            logger.info("Reached a fixed point; stopping iterative trimming.")
            break
        prev_signature = signature

    _cleanup_original_backups(library_paths)
    logger.info("Auto-Trimmer completed successfully.")

if __name__ == "__main__":
    main()
