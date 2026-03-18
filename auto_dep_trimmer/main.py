import argparse
import sys
import os
import shutil
import logging
from datetime import datetime
from utils.logger import setup_logger

logger = setup_logger()
MAX_TRIM_PASSES = 3

# Directory for timestamped detailed logs (all runs + Detailed HDD per-attempt).
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "log")

def _normalize_req_name(req_name):
    return req_name.lower().replace("-", "_")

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

    # Attach file handler for detailed step-by-step log in target_dir.
    log_path = os.path.join(target_dir, "auto_trimmer_steps.log")
    try:
        file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(file_handler)
        logger.info(f"Detailed log will be written to {log_path}")
    except Exception as e:
        logger.warning(f"Failed to attach file log handler ({e}); continuing with console-only logging.")

    # Timestamped detailed log under auto_dep_trimmer/log: test case name + timestamp (all stages + each Detailed HDD attempt).
    os.makedirs(LOG_DIR, exist_ok=True)
    case_name = os.path.basename(target_dir.rstrip(os.sep)) or "run"
    safe_case = "".join(c if c.isalnum() or c in "._-" else "_" for c in case_name)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    detailed_log_path = os.path.join(LOG_DIR, f"trim_{safe_case}_{ts}.log")
    try:
        detailed_handler = logging.FileHandler(detailed_log_path, mode="w", encoding="utf-8")
        detailed_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
        logger.addHandler(detailed_handler)
        logger.info(f"Timestamped detailed run log will also be written to {detailed_log_path}")
    except Exception as e:
        logger.warning(f"Failed to attach timestamped log handler ({e}).")
    target_script = os.path.join(target_dir, "lambda.py")
    
    if not os.path.exists(target_script):
        logger.error(f"Target script not found: {target_script}")
        return

    library_paths = _collect_library_paths(target_dir)
    logger.info(f"Detected {len(library_paths)} libraries to trim: {library_paths}")

    if not library_paths:
        logger.error("No library paths identified. Aborting.")
        return

    _backup_original_libraries(library_paths)

    prev_signature = None

    for pass_idx in range(1, MAX_TRIM_PASSES + 1):
        logger.info(f"=== Trim pass {pass_idx}/{MAX_TRIM_PASSES} ===")

        from core.tracer import Tracer
        tracer = Tracer(target_script, library_paths)
        covered_lines_map = tracer.run_trace()

        if not covered_lines_map:
            # 覆盖信息采集失败或为空：退化为“纯静态”模式，仅依赖 usage + symbol graph。
            # 后续会为所有库文件填充空的覆盖集合。
            logger.warning("No coverage data collected for the libraries; continuing with empty coverage (static-only trimming).")
            covered_lines_map = {}
        else:
            logger.info(f"Coverage collected for {len(covered_lines_map)} files.")

        from core.usage import analyze_target_usage
        target_usage = analyze_target_usage(target_script, library_paths)
        logger.info(f"Detected target package usage: {target_usage}")

        from core.symbol_graph import LibrarySymbolGraph
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)

        # 如果没有行级覆盖信息，则跳过包入口瘦身，以免仅凭 usage 破坏复杂包的导入语义。
        if any(covered_lines_map.values()):
            from core.package_slimmer import PackageEntrySlimmer
            PackageEntrySlimmer(library_paths, target_usage, pre_slim_graph).slim()
            logger.info("Package entry slimming completed.")
        else:
            logger.info("No per-line coverage available; skipping PackageEntrySlimmer (will rely on HDD only).")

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

        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)

        # 如果没有任何覆盖信息，则跳过 ASTRewriter，避免纯静态误删导入时依赖的实现逻辑。
        if any(covered_lines_map.values()):
            from core.rewriter import ASTRewriter
            rewriter = ASTRewriter(library_paths, covered_lines_map, symbol_graph)
            rewriter.rewrite()
            logger.info("Coverage-based rewriting completed.")
        else:
            logger.info("No per-line coverage available; skipping ASTRewriter (will rely on package slimming + HDD).")

        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }

        from core.hdd import HDDController
        hdd = HDDController(target_script, library_paths, protected_files=protected_files)
        success = hdd.prune(covered_lines_map)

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
