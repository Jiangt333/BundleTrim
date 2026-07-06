import argparse
import ast
import importlib.metadata as importlib_metadata
import importlib.util
import json
import sys
import os
import logging
import time
from datetime import datetime
try:
    from packaging.requirements import Requirement as PackagingRequirement
except Exception:  # packaging may not be importable as top-level (pip vendors it)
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

def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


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


def _collect_library_paths(target_dir):
    library_paths = _collect_library_paths_from_site_packages(target_dir)
    if not library_paths:
        logger.warning("No site-packages libraries identified from lambda imports.")
    return library_paths


def main():
    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and installed dependencies")
    args = parser.parse_args()
    target_dir = os.path.abspath(args.target_dir)
    lambda_script = os.path.join(target_dir, "lambda.py")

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
