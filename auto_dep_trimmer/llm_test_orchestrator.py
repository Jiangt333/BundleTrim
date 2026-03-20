import argparse
import contextlib
import json
import logging
import os
import shutil
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from utils.logger import setup_logger
from utils.lambda_main import prepare_entry_script

from core.tracer import Tracer
from core.hdd import HDDController
from core.package_slimmer import PackageEntrySlimmer
from core.rewriter import ASTRewriter
from core.symbol_graph import LibrarySymbolGraph
from core.usage import analyze_target_usage

from testcase_validation import validate_candidate_tests
from llm_test_generator import generate_initial_tests, generate_additional_tests


def _total_py_bytes(target_dir: str, exclude_names: Optional[set] = None) -> int:
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
        # Skip common non-code dirs
        if rel_root.startswith("log") or rel_root.startswith("tmp") or rel_root.startswith("__pycache__"):
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            if fn in exclude_names:
                continue
            path = os.path.join(root, fn)
            try:
                total += os.path.getsize(path)
            except OSError:
                pass
    return total


def _stage_banner(logger: logging.Logger, title: str) -> None:
    logger.info("=" * 10 + f" {title} " + "=" * 10)


def _ensure_single_file_handler(logger: logging.Logger, file_path: str) -> None:
    file_path = os.path.abspath(file_path)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    for h in list(logger.handlers):
        if isinstance(h, logging.FileHandler) and getattr(h, "baseFilename", None) == file_path:
            return
    fh = logging.FileHandler(file_path, mode="w", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
    logger.addHandler(fh)


def _compute_coverage_hint(covered_lines_map: Dict[str, set], library_paths: List[str], max_items: int = 30) -> Dict[str, Any]:
    lib_abs = [os.path.abspath(p) for p in library_paths]
    covered_files = []
    for fpath, lines in covered_lines_map.items():
        ap = os.path.abspath(fpath)
        if not any(ap.startswith(lp) for lp in lib_abs):
            continue
        covered_files.append((ap, len(lines) if lines else 0))
    covered_files.sort(key=lambda x: x[1])  # lowest coverage first
    hint = {
        "num_files_in_lib": len(covered_files),
        "num_nonzero_files": sum(1 for _, n in covered_files if n > 0),
        "lowest_files": [{"file": f, "covered_lines": n} for f, n in covered_files[:max_items]],
    }
    return hint


def _coverage_total_lines(covered_lines_map: Dict[str, set]) -> int:
    total = 0
    for _, lines in (covered_lines_map or {}).items():
        if not lines:
            continue
        total += len(lines)
    return total


def _event_keys_from_test(t: Dict[str, Any]) -> List[str]:
    event = t.get("event", {})
    if not isinstance(event, dict):
        return []
    return sorted([str(k) for k in event.keys()])


def _fingerprint_event(t: Dict[str, Any]) -> str:
    event = t.get("event", {})
    ctx = t.get("context", {})
    try:
        raw = json.dumps({"event": event, "context": ctx}, sort_keys=True, ensure_ascii=False)
        import hashlib

        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
    except Exception:
        return "unknown"


def run_trim_one_passes(
    target_dir: str,
    lambda_script: str,
    entry_script: str,
    library_paths: List[str],
    logger: logging.Logger,
    max_trim_passes: int = 3,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Run the same pipeline as main.py (Tracer -> Usage -> SymbolGraph -> PackageSlimmer -> Rewriter -> HDD),
    across iterative passes. Returns (success, last_pass_artifacts).
    """
    from main import _backup_original_libraries, _cleanup_original_backups, _restore_original_libraries, _original_backup_path

    # If main already created backups, ensure we don't keep stale artifacts
    _cleanup_original_backups(library_paths)

    _backup_original_libraries(library_paths)

    prev_signature = None
    last_covered = {}
    last_target_usage = {}
    last_hint = {}

    for pass_idx in range(1, max_trim_passes + 1):
        logger.info(f"=== Trim pass {pass_idx}/{max_trim_passes} ===")

        _stage_banner(logger, "Tracer")
        tracer = Tracer(entry_script, library_paths)
        covered_lines_map = tracer.run_trace() or {}
        last_covered = covered_lines_map
        if not covered_lines_map:
            logger.warning("No coverage data collected; continuing with empty coverage.")

        _stage_banner(logger, "Usage")
        target_usage = analyze_target_usage(lambda_script, library_paths)
        last_target_usage = target_usage

        _stage_banner(logger, "SymbolGraph(pre)")
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)

        _stage_banner(logger, "PackageEntrySlimmer")
        if any(covered_lines_map.values()):
            PackageEntrySlimmer(library_paths, target_usage, pre_slim_graph).slim()

        # Fill missing covered_lines_map entries with empty sets
        for lp in library_paths:
            if os.path.isdir(lp):
                for root, _, files in os.walk(lp):
                    for file in files:
                        if file.endswith(".py"):
                            fullpath = os.path.join(root, file)
                            if fullpath not in covered_lines_map:
                                covered_lines_map[fullpath] = set()
            elif os.path.isfile(lp) and lp.endswith(".py"):
                if lp not in covered_lines_map:
                    covered_lines_map[lp] = set()

        _stage_banner(logger, "SymbolGraph(完整)")
        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)

        _stage_banner(logger, "ASTRewriter")
        if any(covered_lines_map.values()):
            ASTRewriter(library_paths, covered_lines_map, symbol_graph).rewrite()

        _stage_banner(logger, "HDD")
        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }
        hdd = HDDController(entry_script, library_paths, protected_files=protected_files)
        success = hdd.prune(covered_lines_map)
        if not success:
            _restore_original_libraries(library_paths)
            _cleanup_original_backups(library_paths)
            logger.error("Trim failed in HDD. Restored and aborting pass.")
            return False, {"pass_idx": pass_idx}
        hdd.cleanup()

        # Refresh backups: delete .origbak and resnapshot current state
        _cleanup_original_backups(library_paths)
        # Backups are needed for next pass/failure rollback
        _backup_original_libraries(library_paths)

        # Fixed point detection
        signature = tuple(
            sorted((path, tuple(sorted(lines))) for path, lines in covered_lines_map.items() if lines)
        )
        if signature == prev_signature:
            logger.info("Reached a fixed point; stopping iterative trimming.")
            break
        prev_signature = signature

        # Coverage hint for next round LLM guidance
        last_hint = _compute_coverage_hint(covered_lines_map, library_paths)

    _cleanup_original_backups(library_paths)
    return True, {"last_target_usage": last_target_usage, "coverage_hint": last_hint, "pass_covered": last_covered}


def main():
    parser = argparse.ArgumentParser(description="LLM-driven multi-round auto dep trimming (wrapper).")
    parser.add_argument("--target-dir", required=True, help="Target directory (contains lambda.py, deps, and data.json).")
    parser.add_argument("--max-rounds", type=int, default=5)
    parser.add_argument("--no-improve-rounds", type=int, default=3)
    parser.add_argument("--max-new-tests-per-round", type=int, default=5)
    parser.add_argument("--improve-eps", type=float, default=0.0)
    parser.add_argument("--max-trim-passes", type=int, default=3)
    parser.add_argument("--requirements-path", default=None, help="Optional path to requirements.txt for prompt context.")
    args = parser.parse_args()

    target_dir = os.path.abspath(args.target_dir)
    lambda_script = os.path.join(target_dir, "lambda.py")
    if not os.path.isfile(lambda_script):
        raise FileNotFoundError(f"lambda.py not found: {lambda_script}")
    requirements_path = args.requirements_path
    if requirements_path is None:
        rp = os.path.join(target_dir, "requirements.txt")
        requirements_path = rp if os.path.isfile(rp) else None

    # Logging: same naming scheme as main.py timestamp log
    logger = setup_logger()
    case_name = os.path.basename(target_dir.rstrip(os.sep)) or "run"
    safe_case = "".join(c if c.isalnum() or c in "._-" else "_" for c in case_name)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log"))
    os.makedirs(log_dir, exist_ok=True)
    detailed_log_path = os.path.abspath(os.path.join(log_dir, f"trim_{safe_case}_{ts}.log"))
    _ensure_single_file_handler(logger, detailed_log_path)
    logger.info(f"[LLM] Start wrapper. target_dir={target_dir} detailed_log_path={detailed_log_path}")

    # Ensure entry script exists
    entry_script = prepare_entry_script(lambda_script, handler_name="handler", test_file="data.json")
    logger.info(f"[LLM] Prepared entry_script={entry_script}")

    # LLM initial tests from 0 (overwrite data.json)
    data_path = os.path.join(target_dir, "data.json")
    if os.path.isfile(data_path):
        os.remove(data_path)
        logger.info("[LLM] Removed existing data.json (LLM starts from 0).")

    logger.info("[LLM] Generating initial tests from scratch...")
    initial_tests = generate_initial_tests(lambda_script, requirements_path, max_tests=args.max_new_tests_per_round)
    data_obj = {"tests": initial_tests}
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data_obj, f, ensure_ascii=False, indent=2)
    logger.info(f"[LLM] Wrote initial data.json tests={len(initial_tests)}")

    logger.info("[LLM] Initial tests detail:")
    for t in initial_tests:
        name = t.get("name", "<?>")
        keys = _event_keys_from_test(t)
        fp = _fingerprint_event(t)
        logger.info(f"[LLM]   [INIT] name={name} event_keys={keys} fp={fp}")

    # Validate initial tests
    ok, msg = validate_candidate_tests(target_dir, entry_script, initial_tests)
    if not ok:
        raise RuntimeError(f"Initial tests validation failed: {msg}")

    # library_paths from main logic
    from main import _collect_library_paths, _ensure_requirements_installed

    _ensure_requirements_installed(target_dir)
    library_paths = _collect_library_paths(target_dir)
    if not library_paths:
        raise RuntimeError("No library_paths found; aborting.")
    logger.info(f"[LLM] library_paths count={len(library_paths)}")

    # bytes metric baseline
    bytes_before = _total_py_bytes(
        target_dir,
        exclude_names={os.path.basename(entry_script), "lambda.py", "lambda_autotrim_entry.py"},
    )
    no_improve = 0
    best_bytes = bytes_before
    # coverage_total_lines baseline (used only to guide LLM prompts)
    best_coverage_total_lines = 0

    for round_idx in range(1, args.max_rounds + 1):
        logger.info(f"\n[LLM] ===== Round {round_idx}/{args.max_rounds} =====")

        success, artifacts = run_trim_one_passes(
            target_dir=target_dir,
            lambda_script=lambda_script,
            entry_script=entry_script,
            library_paths=library_paths,
            logger=logger,
            max_trim_passes=args.max_trim_passes,
        )
        if not success:
            logger.error("[LLM] Trim round failed; stop.")
            break

        bytes_after = _total_py_bytes(
            target_dir,
            exclude_names={os.path.basename(entry_script), "lambda.py", "lambda_autotrim_entry.py"},
        )
        ratio = (bytes_before - bytes_after) / bytes_before if bytes_before else 0.0
        logger.info(f"[LLM] bytes_before={bytes_before} bytes_after={bytes_after} shrink_ratio={ratio:.6f}")

        improved = (bytes_after < best_bytes - 0) and (ratio > args.improve_eps)
        if improved:
            best_bytes = bytes_after
            no_improve = 0
            logger.info("[LLM] Improvement detected. Reset no_improve=0")
        else:
            no_improve += 1
            logger.info(f"[LLM] No improvement. no_improve={no_improve}/{args.no_improve_rounds}")

        bytes_before = bytes_after

        if no_improve >= args.no_improve_rounds:
            logger.info("[LLM] Stop condition reached (no improvement for consecutive rounds).")
            break

        # Generate next tests using coverage hint from last pass
        coverage_hint = artifacts.get("coverage_hint") or {}
        logger.info(f"[LLM] coverage_hint snapshot: nonzero_files={coverage_hint.get('num_nonzero_files')}")

        prev_total_lines = _coverage_total_lines(artifacts.get("pass_covered") or {})

        with open(data_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
        existing_tests = current_data.get("tests", [])
        if not isinstance(existing_tests, list):
            existing_tests = []

        logger.info("[LLM] Generating additional tests...")
        best_coverage_total_lines = max(best_coverage_total_lines, prev_total_lines)
        new_tests = generate_additional_tests(
            lambda_path=lambda_script,
            existing_tests=existing_tests,
            requirements_path=requirements_path,
            coverage_hint=coverage_hint,
            previous_total_lines=prev_total_lines,
            previous_nonzero_files=coverage_hint.get("num_nonzero_files", 0),
            best_total_lines=best_coverage_total_lines,
            max_new_tests=args.max_new_tests_per_round,
        )
        if not new_tests:
            logger.info("[LLM] LLM produced no valid new tests; continue to next round (still counts no_improve).")
            continue

        logger.info(f"[LLM] Candidate additional tests produced: {len(new_tests)}")
        for t in new_tests:
            name = t.get("name", "<?>")
            keys = _event_keys_from_test(t)
            fp = _fingerprint_event(t)
            logger.info(f"[LLM]   [CAND] name={name} event_keys={keys} fp={fp}")

        # Validate before accepting
        ok, msg = validate_candidate_tests(target_dir, entry_script, new_tests)
        if not ok:
            logger.warning(f"[LLM] Candidate tests validation failed: {msg}. Skip these tests this round.")
            continue

        # Accept: append to tests
        current_data["tests"] = existing_tests + new_tests
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(current_data, f, ensure_ascii=False, indent=2)
        logger.info(f"[LLM] Accepted new tests count={len(new_tests)} total_tests={len(current_data['tests'])}")

    logger.info("[LLM] Wrapper finished.")


if __name__ == "__main__":
    main()

