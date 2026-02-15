import argparse
import sys
import os
from utils.logger import setup_logger

logger = setup_logger()

def main():
    parser = argparse.ArgumentParser(description="Hybrid HDD Auto-Trimmer")
    parser.add_argument("--target-script", required=True, help="Path to the target lambda script (e.g., lambda.py)")
    parser.add_argument("--library-path", required=True, help="Path to the library to trim (e.g., /path/to/numpy)")
    parser.add_argument("--output-dir", required=True, help="Directory to save the trimmed library")
    
    args = parser.parse_args()
    
    logger.info(f"Starting Auto-Trimmer for {args.library_path}")
    logger.info(f"Target Script: {args.target_script}")

    # 1. Dynamic Tracing
    from core.tracer import Tracer
    tracer = Tracer(args.target_script, args.library_path)
    covered_lines_map = tracer.run_trace()
    
    if not covered_lines_map:
        logger.error("No coverage data collected for the library! Trimming aborted.")
        return

    logger.info(f"Coverage collected for {len(covered_lines_map)} files.")

    # Augment coverage map to include ALL files in library (even if not covered)
    # This ensures Rewriter checks every file. Uncovered files get empty coverage -> aggressive trimming.
    import os
    for root, dirs, files in os.walk(args.library_path):
        for file in files:
             if file.endswith(".py"):
                 fullpath = os.path.join(root, file)
                 if fullpath not in covered_lines_map:
                     covered_lines_map[fullpath] = set()

    # 2. Coverage-based Rewriting (Phase 1 Slimming)
    from core.rewriter import ASTRewriter
    rewriter = ASTRewriter(args.library_path, covered_lines_map)
    rewriter.rewrite()
    logger.info("Coverage-based rewriting completed.")
    
    # 3. HDD Pruning (Phase 2 Slimming: Dependency Pruning)
    # This phase removes executed lines that are actually unused by the target logic
    # (e.g., successful imports that are never used).
    from core.hdd import HDDController
    hdd = HDDController(args.target_script, args.library_path)
    # Process ALL files to ensure deep cleaning (including those emptied by rewriter)
    hdd.prune(None)
    # verify final state
    if hdd._test():
        logger.info("HDD Pruning completed successfully.")
        hdd.cleanup()
    else:
        logger.error("Final verification after HDD failed! Restoring backup.")
        hdd._restore()
        
    logger.info("Trimming completed.")

if __name__ == "__main__":
    main()
