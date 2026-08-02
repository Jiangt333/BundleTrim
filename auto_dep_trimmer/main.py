import argparse
import ast
import importlib.metadata as importlib_metadata
import importlib.util
import json
import sys
import os
import logging
import subprocess
import time
from datetime import datetime
try:
    from packaging.requirements import Requirement as PackagingRequirement
except Exception:  # packaging may not be importable as top-level (pip vendors it)
    PackagingRequirement = None
from utils.logger import setup_logger
from utils.lambda_main import prepare_entry_script
from pipeline.trim import run_trim_passes

logger = setup_logger()


_SCOPE_EXCLUDED_TOP_LEVEL = frozenset({
    "tests", "testing", "test", "bin", "Scripts",
    "boto3", "botocore", "s3transfer", "urllib3",
    "dateutil", "jmespath",
})

_NON_TRIM_TOP_LEVEL = frozenset({
    "_distutils_hack",
})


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
                for alias in node.names:
                    if alias.name and alias.name != "*":
                        names.add(alias.name.split(".", 1)[0])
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


def _is_hdd_trim_root(path):
    base = os.path.basename(os.path.abspath(path).rstrip(os.sep))
    low = base.lower()
    if low in _NON_TRIM_TOP_LEVEL:
        return False
    if low.endswith((".dist-info", ".egg-info", ".libs", ".so", ".pyd")):
        return False
    if os.path.isdir(path):
        return True
    return os.path.isfile(path) and base.endswith(".py")


def _site_root_for_path(path, site_roots):
    ap = os.path.abspath(path)
    best = ""
    for site_root in site_roots:
        sr = os.path.abspath(site_root)
        if ap == sr or ap.startswith(sr + os.sep):
            if len(sr) > len(best):
                best = sr
    return best


def _root_path_for_site_file(path, site_roots):
    site_root = _site_root_for_path(path, site_roots)
    if not site_root:
        return ""
    try:
        rel = os.path.relpath(os.path.abspath(path), site_root)
    except ValueError:
        return ""
    top = _record_path_top_level(rel)
    if not top:
        return ""
    candidate = os.path.join(site_root, top)
    if os.path.isdir(candidate) or os.path.isfile(candidate):
        return os.path.abspath(candidate)
    if top.endswith(".py"):
        module_candidate = os.path.join(site_root, top)
        if os.path.isfile(module_candidate):
            return os.path.abspath(module_candidate)
    return ""


def _library_root_for_import_name(import_name, site_roots):
    try:
        spec = importlib.util.find_spec(import_name)
    except (ImportError, AttributeError, ValueError):
        return ""
    if spec is None:
        return ""
    candidates = []
    origin = spec.origin or ""
    if origin and origin not in {"built-in", "frozen"}:
        candidates.append(origin)
    for loc in spec.submodule_search_locations or []:
        candidates.append(loc)
    for candidate in candidates:
        root = _root_path_for_site_file(candidate, site_roots)
        if root and _is_hdd_trim_root(root):
            return root
    return ""


def _collect_runtime_loaded_library_paths(lambda_script, site_roots):
    if not site_roots:
        return [], []
    timeout_s = int(os.environ.get("AUTO_TRIMMER_TRACE_TIMEOUT", "300") or "300")
    if timeout_s <= 0:
        timeout_s = 300
    script = r'''
import importlib.util
import json
import os
import sys

lambda_path = os.environ["AUTOTRIM_LAMBDA_PATH"]
module_name = "__autotrim_runtime_probe__"
spec = importlib.util.spec_from_file_location(module_name, lambda_path)
if spec is None or spec.loader is None:
    raise RuntimeError("failed to load lambda spec")
module = importlib.util.module_from_spec(spec)
sys.modules[module_name] = module
spec.loader.exec_module(module)
payload = {}
for name, mod in list(sys.modules.items()):
    path = getattr(mod, "__file__", None)
    if path:
        payload[name] = os.path.abspath(path)
print("__AUTOTRIMMER_RUNTIME_MODULES__=" + json.dumps(payload, sort_keys=True))
'''
    env = os.environ.copy()
    env["AUTOTRIM_LAMBDA_PATH"] = os.path.abspath(lambda_script)
    script_dir = os.path.dirname(os.path.abspath(lambda_script))
    try:
        proc = subprocess.run(
            [sys.executable, "-c", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_s,
            cwd=script_dir,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired:
        logger.warning("Runtime library probe timed out after %s seconds.", timeout_s)
        return [], []
    if proc.returncode != 0:
        snippet = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[:1000]
        logger.warning("Runtime library probe failed with exit=%s: %s", proc.returncode, snippet)
        return [], []

    marker = "__AUTOTRIMMER_RUNTIME_MODULES__="
    payload = None
    for line in (proc.stdout or "").splitlines():
        if line.startswith(marker):
            payload = line[len(marker):]
    if not payload:
        logger.warning("Runtime library probe did not emit module payload.")
        return [], []
    try:
        modules = json.loads(payload)
    except Exception as exc:
        logger.warning("Runtime library probe payload parse failed: %s", exc)
        return [], []

    roots = set()
    root_names = set()
    for path in modules.values():
        root = _root_path_for_site_file(path, site_roots)
        if not root:
            continue
        roots.add(os.path.abspath(root))
        root_names.add(os.path.basename(root))
    return sorted(roots), sorted(root_names)


def _distribution_import_names_from_records(dist):
    names = set()
    try:
        files = list(dist.files or [])
    except Exception:
        files = []
    for file in files:
        rel = str(file).replace("\\", "/")
        top = _record_path_top_level(rel)
        if not top:
            continue
        low = top.lower()
        if low.endswith((".dist-info", ".egg-info")):
            continue
        if low in {"bin", "scripts", "__pycache__"}:
            continue
        if top.endswith((".so", ".pyd", ".dll", ".dylib")):
            continue
        if top.endswith(".py"):
            top = top[:-3]
        if top and top.isidentifier():
            names.add(top)
    return names


def _record_import_to_distributions():
    mapping = {}
    for dist in importlib_metadata.distributions():
        dist_name = dist.metadata.get("Name")
        if not dist_name:
            continue
        for import_name in _distribution_import_names_from_records(dist):
            mapping.setdefault(import_name, set()).add(dist_name)
    return mapping


def _dist_names_for_imports(import_names):
    packages = importlib_metadata.packages_distributions()
    record_packages = None
    seed = set()
    for name in import_names:
        mapped = packages.get(name) or []
        if not mapped:
            if record_packages is None:
                record_packages = _record_import_to_distributions()
            mapped = sorted(record_packages.get(name) or [])
            if mapped:
                logger.info("Resolved import %s to distributions via RECORD fallback: %s", name, mapped)
        if mapped:
            seed.update(mapped)
            continue
        seed.add(name)
    return sorted(seed)


def _requirements_distribution_names(target_dir):
    req_file = os.path.join(target_dir, "requirements.txt")
    if not os.path.isfile(req_file):
        return []

    names = set()
    try:
        with open(req_file, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith((
                    "-r ",
                    "--requirement",
                    "-c ",
                    "--constraint",
                    "--index-url",
                    "--extra-index-url",
                    "--find-links",
                    "--trusted-host",
                    "--no-index",
                    "-f ",
                )):
                    continue
                name = _dist_name_from_requirement(line)
                if name:
                    names.add(name)
    except OSError as exc:
        logger.warning("Failed to read requirements.txt for library discovery: %s", exc)
        return []
    result = sorted(names)
    logger.info("Third-party distributions from requirements.txt: %s", result)
    return result


def _collect_library_paths_from_site_packages(target_dir):
    lambda_script = os.path.join(target_dir, "lambda.py")
    import_names = _top_level_imports_from_lambda(lambda_script)
    import_seed_dist_names = _dist_names_for_imports(import_names)
    requirements_seed_dist_names = _requirements_distribution_names(target_dir)
    copy_seed_dist_names = sorted(set(import_seed_dist_names) | set(requirements_seed_dist_names))
    dists = _expand_distribution_closure(copy_seed_dist_names)

    copy_paths = set()
    dist_info_paths = set()
    site_roots = set()
    for dist in dists:
        base, roots, dist_infos = _top_levels_for_distribution(dist)
        if base:
            site_roots.add(base)
        copy_paths.update(roots)
        copy_paths.update(dist_infos)
        dist_info_paths.update(dist_infos)

    direct_import_roots = {
        root
        for root in (_library_root_for_import_name(name, site_roots) for name in import_names)
        if root
    }
    runtime_loaded_roots, runtime_loaded_root_names = _collect_runtime_loaded_library_paths(
        lambda_script,
        sorted(site_roots),
    )
    runtime_loaded_roots = {os.path.abspath(root) for root in runtime_loaded_roots}
    copy_paths.update(runtime_loaded_roots)

    excluded_lower = {name.lower() for name in _SCOPE_EXCLUDED_TOP_LEVEL}
    scope_excluded_hits = set()
    non_trim_root_hits = set()
    trim_roots = set()
    for root in sorted(direct_import_roots | runtime_loaded_roots):
        if not _is_hdd_trim_root(root):
            non_trim_root_hits.add(os.path.abspath(root))
            continue
        if os.path.basename(root).lower() in excluded_lower:
            scope_excluded_hits.add(os.path.abspath(root))
            continue
        trim_roots.add(os.path.abspath(root))

    library_paths = sorted(trim_roots)
    allowlist_raw = (os.environ.get("AUTO_TRIMMER_LIBRARY_ALLOWLIST") or "").strip()
    library_allowlist = {
        item.strip().lower()
        for item in allowlist_raw.split(",")
        if item.strip()
    }
    if library_allowlist:
        before_allowlist = list(library_paths)
        library_paths = [
            path for path in library_paths
            if os.path.basename(path).lower() in library_allowlist
        ]
        logger.info(
            "Applied AUTO_TRIMMER_LIBRARY_ALLOWLIST=%s: trim roots before=%d after=%d selected=%s",
            sorted(library_allowlist),
            len(before_allowlist),
            len(library_paths),
            library_paths,
        )
    manifest = {
        "mode": "site-packages",
        "lambda_imports": import_names,
        "import_seed_distributions": import_seed_dist_names,
        "requirements_seed_distributions": requirements_seed_dist_names,
        "copy_seed_distributions": copy_seed_dist_names,
        "seed_distributions": copy_seed_dist_names,
        "distributions": sorted({dist.metadata.get("Name", "") for dist in dists if dist.metadata.get("Name")}),
        "site_roots": sorted(site_roots),
        "library_allowlist": sorted(library_allowlist),
        "scope_excluded_top_level": sorted(_SCOPE_EXCLUDED_TOP_LEVEL),
        "scope_excluded_hits": sorted(scope_excluded_hits),
        "non_trim_root_hits": sorted(non_trim_root_hits),
        "direct_import_library_paths": sorted(direct_import_roots),
        "runtime_loaded_library_paths": sorted(runtime_loaded_roots),
        "runtime_loaded_roots": runtime_loaded_root_names,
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
        logger.exception("Pipeline crashed.")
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
    # File log in target_dir (always written)
    log_path = os.path.join(target_dir, "auto_trimmer_steps.log")
    try:
        file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"Failed to attach file log handler ({e}); continuing with console-only.")

    # Prepare a runnable entry script for tracer/oracle (do NOT modify original lambda.py)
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

    stage_started = time.perf_counter()
    success, _artifacts = run_trim_passes(
        lambda_script=lambda_script,
        entry_script=entry_script,
        library_paths=library_paths,
        logger=logger,
    )
    _record_main_stage("TrimPipeline", stage_started)
    external_wait_seconds = 0.0
    try:
        external_wait_seconds = float((_artifacts or {}).get("oracle_stats", {}).get("external_wait_seconds", 0.0) or 0.0)
    except Exception:
        external_wait_seconds = 0.0
    if external_wait_seconds:
        top_elapsed = sum(elapsed for _name, elapsed in main_stage_timings)
        adjusted = max(0.0, top_elapsed - external_wait_seconds)
        logger.info("==== 外部服务等待时间汇总 ====")
        logger.info("Measured external service wait: %.3f 秒 (%.2f 分钟)", external_wait_seconds, external_wait_seconds / 60.0)
        logger.info("Adjusted top-level time: %.3f 秒 (%.2f 分钟)", adjusted, adjusted / 60.0)
    logger.info("==== 顶层阶段耗时汇总 ====")
    logger.info("%-28s %12s %12s", "Stage", "Seconds", "Minutes")
    logger.info("-" * 56)
    for stage_name, elapsed in main_stage_timings:
        logger.info("%-28s %12.3f %12.2f", stage_name, elapsed, elapsed / 60.0)
    if not success:
        logger.error("Pipeline failed.")
        raise SystemExit(1)
    logger.info("Auto-Trimmer completed successfully.")
    logger.info("Full log saved to: %s", log_path)

if __name__ == "__main__":
    main()
