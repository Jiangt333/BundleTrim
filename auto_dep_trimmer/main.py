import argparse
import ast
import importlib.metadata as importlib_metadata
import importlib.util
import json
import sys
import os
import subprocess
import logging
import time
from datetime import datetime
try:
    from packaging.requirements import Requirement as PackagingRequirement
except Exception:  # pragma: no cover - packaging is normally available with pip
    PackagingRequirement = None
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

# 加载本地环境变量文件
# 从 .env 或 auto_trimmer.env 文件加载配置，只填充系统环境变量中不存在的键，避免覆盖已有设置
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
        entries = sorted(os.listdir(target_dir))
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
    """Dependencies are installed into the Docker Python environment by the Dockerfile."""
    req_names = _parse_requirement_names(target_dir)
    if req_names:
        logger.info(
            "Requirements are expected in Docker site-packages; skipping pip install -t target dir."
        )


def _stdlib_names():
    names = set(getattr(sys, "stdlib_module_names", set()))
    names.update(sys.builtin_module_names)
    names.update({"__future__", "typing"})
    return names


def _top_level_imports_from_lambda(lambda_script):
    try:
        with open(lambda_script, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=lambda_script)
    except (OSError, SyntaxError) as exc:
        logger.warning("Failed to parse lambda imports from %s: %s", lambda_script, exc)
        return []

    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name:
                    names.add(alias.name.split(".", 1)[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names.add(node.module.split(".", 1)[0])
    stdlib = _stdlib_names()
    third_party = []
    for name in sorted(names):
        if name in stdlib:
            continue
        spec = importlib.util.find_spec(name)
        if spec is None:
            logger.info("Import %s is not resolvable in current environment; skip as library root.", name)
            continue
        origin = spec.origin or ""
        if origin in {"built-in", "frozen"}:
            continue
        third_party.append(name)
    logger.info("Third-party top-level imports from lambda.py: %s", third_party)
    return third_party


def _normalize_dist_name(name):
    return name.lower().replace("-", "_").replace(".", "_")


def _dist_name_from_requirement(requirement):
    if PackagingRequirement is not None:
        try:
            req = PackagingRequirement(requirement)
            if req.marker is not None and not req.marker.evaluate({"extra": ""}):
                return ""
            return req.name
        except Exception:
            pass
    req = requirement.split(";", 1)[0].strip()
    req = req.split("[", 1)[0].strip()
    for sep in ("===", "==", ">=", "<=", "~=", "!=", ">", "<"):
        if sep in req:
            req = req.split(sep, 1)[0].strip()
            break
    return req.strip()


def _installed_distributions_by_name():
    out = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            out[_normalize_dist_name(name)] = dist
    return out


def _expand_distribution_closure(seed_dist_names):
    by_name = _installed_distributions_by_name()
    queue = [_normalize_dist_name(n) for n in seed_dist_names]
    seen = set()
    result = []
    while queue:
        key = queue.pop(0)
        if key in seen:
            continue
        seen.add(key)
        dist = by_name.get(key)
        if dist is None:
            logger.info("Distribution %s is not installed; skip dependency expansion.", key)
            continue
        result.append(dist)
        for req in dist.requires or []:
            dep = _dist_name_from_requirement(req)
            if dep:
                dep_key = _normalize_dist_name(dep)
                if dep_key not in seen:
                    queue.append(dep_key)
    return result


def _top_levels_for_distribution(dist):
    roots = set()
    dist_infos = set()
    try:
        files = list(dist.files or [])
    except Exception:
        files = []
    base = os.path.abspath(str(dist.locate_file("")))
    for file in files:
        rel = str(file).replace("\\", "/")
        top = _record_path_top_level(rel)
        if not top:
            continue
        full = os.path.abspath(str(dist.locate_file(top)))
        low = top.lower()
        if low.endswith((".dist-info", ".egg-info")):
            if os.path.isdir(full):
                dist_infos.add(full)
            continue
        if low in {"bin", "scripts", "__pycache__"}:
            continue
        if os.path.isdir(full) or (os.path.isfile(full) and top.endswith((".py", ".so", ".pyd"))):
            roots.add(full)
    return base, roots, dist_infos


def _dist_names_for_imports(import_names):
    packages = importlib_metadata.packages_distributions()
    seed = set()
    for name in import_names:
        mapped = packages.get(name) or []
        if mapped:
            seed.update(mapped)
            continue
        seed.add(name)
    return sorted(seed)


def _collect_library_paths_from_site_packages(target_dir):
    lambda_script = os.path.join(target_dir, "lambda.py")
    import_names = _top_level_imports_from_lambda(lambda_script)
    seed_dist_names = _dist_names_for_imports(import_names)
    dists = _expand_distribution_closure(seed_dist_names)

    copy_paths = set()
    trim_roots = set()
    dist_info_paths = set()
    site_roots = set()
    excluded_lower = {x.lower() for x in _SCOPE_EXCLUDED_TOP_LEVEL}

    for dist in dists:
        base, roots, dist_infos = _top_levels_for_distribution(dist)
        if base:
            site_roots.add(base)
        copy_paths.update(roots)
        copy_paths.update(dist_infos)
        dist_info_paths.update(dist_infos)
        for root in roots:
            base_name = os.path.basename(root)
            if base_name.lower() in excluded_lower:
                continue
            if os.path.isdir(root) or (os.path.isfile(root) and root.endswith((".py", ".so", ".pyd"))):
                trim_roots.add(os.path.abspath(root))

    library_paths = sorted(trim_roots)
    manifest = {
        "mode": "site-packages",
        "lambda_imports": import_names,
        "seed_distributions": seed_dist_names,
        "distributions": sorted({dist.metadata.get("Name", "") for dist in dists if dist.metadata.get("Name")}),
        "site_roots": sorted(site_roots),
        "library_paths": library_paths,
        "copy_paths": sorted(os.path.abspath(p) for p in copy_paths),
        "dist_info_paths": sorted(os.path.abspath(p) for p in dist_info_paths),
    }
    manifest_path = os.path.join(target_dir, "autotrim_library_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    logger.info("Site-packages library manifest written to %s", manifest_path)
    logger.info("Detected site-packages libraries to trim: %s", library_paths)
    return library_paths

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
        d for d in sorted(os.listdir(target_dir)) if d.endswith(".dist-info") and os.path.isdir(os.path.join(target_dir, d))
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


def _collect_library_paths_from_target_dir_fallback(target_dir):
    # 1) Primary: merge all *.dist-info/RECORD → top-level package dirs (robust vs missing top_level.txt)
    library_paths = _collect_library_paths_from_records(target_dir)
    if library_paths:
        logger.info(
            "library_paths 由 target-dir *.dist-info/RECORD 自动聚合得到，共 %d 个根: %s",
            len(library_paths),
            library_paths,
        )

    # 2) If RECORD produced nothing, use dist-info top_level.txt / egg-info
    if not library_paths:
        for d in sorted(os.listdir(target_dir)):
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

    # Deduplicate and keep existing paths only
    uniq = []
    seen = set()
    for lp in library_paths:
        ab = os.path.abspath(lp)
        if ab not in seen and (os.path.isdir(ab) or os.path.isfile(ab)):
            seen.add(ab)
            uniq.append(ab)
    return uniq


def _collect_library_paths(target_dir):
    library_paths = _collect_library_paths_from_site_packages(target_dir)
    if library_paths:
        return library_paths
    logger.warning("No site-packages libraries identified from lambda imports; falling back to target-dir scan.")
    return _collect_library_paths_from_target_dir_fallback(target_dir)


def main():
    _load_optional_env_files()

    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and installed dependencies")
    args = parser.parse_args()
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
        logger.exception("Pipeline crashed — timestamped log is kept for debugging.")
        raise
    finally:
        elapsed = time.perf_counter() - t0
        logger.info("==== 总执行时间: %.2f 秒 (%.2f 分钟) ====", elapsed, elapsed / 60.0)


def _main_run(args, target_dir, lambda_script):
    main_stage_timings = []

    def _record_main_stage(name, started):
        elapsed = time.perf_counter() - started
        main_stage_timings.append((name, elapsed))
        logger.info("[STAGE-TIME] %s: %.3f 秒 (%.2f 分钟)", name, elapsed, elapsed / 60.0)

    logger.info("流程计时起点: %s (monotonic 基准已记录)", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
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
    stage_started = time.perf_counter()
    entry_script = prepare_entry_script(lambda_script, handler_name="handler", test_file="data.json")
    _record_main_stage("PrepareEntryScript", stage_started)
    logger.info(f"Prepared auto-trim entry script (for tracer/oracle): {entry_script}")

    # 4) Dependencies are installed by Dockerfile into site-packages; do not install into /var/task
    stage_started = time.perf_counter()
    _ensure_requirements_installed(target_dir)
    _record_main_stage("DependencyInstall", stage_started)

    stage_started = time.perf_counter()
    library_paths = _collect_library_paths(target_dir)
    _record_main_stage("LibraryDiscovery", stage_started)
    logger.info(f"Detected {len(library_paths)} libraries to trim: {library_paths}")

    if not library_paths:
        logger.error("No library paths identified. Aborting.")
        return

    max_trim_passes = _env_int("AUTO_TRIMMER_MAX_TRIM_PASSES", 1)

    stage_started = time.perf_counter()
    success, _artifacts = run_trim_passes(
        lambda_script=lambda_script,
        entry_script=entry_script,
        library_paths=library_paths,
        logger=logger,
        max_trim_passes=max_trim_passes,
    )
    _record_main_stage("TrimPipeline", stage_started)
    logger.info("==== 顶层阶段耗时汇总 ====")
    logger.info("%-28s %12s %12s", "Stage", "Seconds", "Minutes")
    logger.info("-" * 56)
    for stage_name, elapsed in main_stage_timings:
        logger.info("%-28s %12.3f %12.2f", stage_name, elapsed, elapsed / 60.0)
    if not success:
        logger.error("Pipeline failed — timestamped log is kept for debugging: %s", detailed_log_path)
        raise SystemExit(1)
    logger.info("Auto-Trimmer completed successfully.")
    logger.info(f"Full log saved to: {detailed_log_path}")

if __name__ == "__main__":
    main()
