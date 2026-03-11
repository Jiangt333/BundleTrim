import argparse
import sys
import os
from utils.logger import setup_logger

logger = setup_logger()
MAX_TRIM_PASSES = 3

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

def main():
    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and installed dependencies")
    
    args = parser.parse_args()
    target_dir = os.path.abspath(args.target_dir)
    target_script = os.path.join(target_dir, "lambda.py")
    
    if not os.path.exists(target_script):
        logger.error(f"Target script not found: {target_script}")
        return

    library_paths = _collect_library_paths(target_dir)
    logger.info(f"Detected {len(library_paths)} libraries to trim: {library_paths}")

    if not library_paths:
        logger.error("No library paths identified. Aborting.")
        return

    prev_signature = None

    for pass_idx in range(1, MAX_TRIM_PASSES + 1):
        logger.info(f"=== Trim pass {pass_idx}/{MAX_TRIM_PASSES} ===")

        from core.tracer import Tracer
        tracer = Tracer(target_script, library_paths)
        covered_lines_map = tracer.run_trace()

        if not covered_lines_map:
            logger.error("No coverage data collected for the libraries! Trimming aborted.")
            return

        logger.info(f"Coverage collected for {len(covered_lines_map)} files.")

        from core.usage import analyze_target_usage
        target_usage = analyze_target_usage(target_script, library_paths)
        logger.info(f"Detected target package usage: {target_usage}")

        from core.symbol_graph import LibrarySymbolGraph
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)

        from core.package_slimmer import PackageEntrySlimmer
        PackageEntrySlimmer(library_paths, target_usage, pre_slim_graph).slim()
        logger.info("Package entry slimming completed.")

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

        from core.rewriter import ASTRewriter
        rewriter = ASTRewriter(library_paths, covered_lines_map, symbol_graph)
        rewriter.rewrite()
        logger.info("Coverage-based rewriting completed.")

        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }

        from core.hdd import HDDController
        hdd = HDDController(target_script, library_paths, protected_files=protected_files)
        success = hdd.prune(covered_lines_map)

        if not success:
            logger.error("Trimming failed or broke the script. Check logs.")
            return

        hdd.cleanup()

        signature = tuple(sorted((path, tuple(sorted(lines))) for path, lines in covered_lines_map.items() if lines))
        if signature == prev_signature:
            logger.info("Reached a fixed point; stopping iterative trimming.")
            break
        prev_signature = signature

    logger.info("Auto-Trimmer completed successfully.")

if __name__ == "__main__":
    main()
