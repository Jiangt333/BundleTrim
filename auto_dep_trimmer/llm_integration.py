"""
LLM-driven outer loop: generate/expand data.json, run trim_pipeline each round, stop on bytes plateau.
Invoked from main.py when --with-llm is set.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from testcase_validation import validate_candidate_tests
from llm_test_generator import generate_initial_tests, generate_additional_tests
from trim_pipeline import run_trim_passes


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def total_py_bytes(target_dir: str, exclude_names: Optional[set] = None) -> int:
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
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
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
    except Exception:
        return "unknown"


def run_llm_trim_loop(
    target_dir: str,
    lambda_script: str,
    entry_script: str,
    library_paths: List[str],
    logger: logging.Logger,
    requirements_path: Optional[str] = None,
) -> None:
    """
    Environment (optional tuning):
      AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS (default 5) — stop after this many outer rounds without bytes shrink.
      AUTO_TRIMMER_LLM_IMPROVE_EPS (default 0.001) — min relative shrink vs round-start to count as improvement.
      AUTO_TRIMMER_LLM_MAX_NEW_TESTS (default 5) — cap new tests per LLM call.
      AUTO_TRIMMER_MAX_TRIM_PASSES (default 3) — inner Tracer→HDD passes per outer round.
      AUTO_TRIMMER_LLM_MAX_ROUNDS (default 50) — safety fuse on outer rounds.
    """
    no_improve_rounds = _env_int("AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS", 5)
    improve_eps = _env_float("AUTO_TRIMMER_LLM_IMPROVE_EPS", 0.001)
    max_new_tests = _env_int("AUTO_TRIMMER_LLM_MAX_NEW_TESTS", 5)
    max_trim_passes = _env_int("AUTO_TRIMMER_MAX_TRIM_PASSES", 3)
    max_rounds_fuse = _env_int("AUTO_TRIMMER_LLM_MAX_ROUNDS", 50)

    from llm_test_generator import DEFAULT_API_KEY

    if not (DEFAULT_API_KEY or "").strip():
        logger.error(
            "未设置 AUTO_TRIMMER_LLM_API_KEY，无法使用 --with-llm。请 export AUTO_TRIMMER_LLM_API_KEY=... "
            "或去掉 --with-llm 仅运行普通瘦身。"
        )
        raise SystemExit(1)

    data_path = os.path.join(target_dir, "data.json")
    if os.path.isfile(data_path):
        os.remove(data_path)
        logger.info("[LLM] Removed existing data.json (LLM starts from 0).")

    logger.info("[LLM] Generating initial tests from scratch...")
    initial_tests = generate_initial_tests(lambda_script, requirements_path, max_tests=max_new_tests)
    data_obj = {"tests": initial_tests}
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data_obj, f, ensure_ascii=False, indent=2)
    logger.info(f"[LLM] Wrote initial data.json tests={len(initial_tests)}")

    for t in initial_tests:
        name = t.get("name", "<?>")
        keys = _event_keys_from_test(t)
        fp = _fingerprint_event(t)
        logger.info(f"[LLM]   [INIT] name={name} event_keys={keys} fp={fp}")

    ok, msg = validate_candidate_tests(target_dir, entry_script, initial_tests)
    if not ok:
        logger.error("[LLM] Initial tests validation failed: %s", msg)
        raise SystemExit(1)

    excl = {os.path.basename(entry_script), "lambda.py", "lambda_autotrim_entry.py"}
    bytes_before = total_py_bytes(target_dir, exclude_names=excl)
    no_improve = 0
    best_bytes = bytes_before
    best_coverage_total_lines = 0

    logger.info(
        "[LLM] Loop config: no_improve_rounds=%d improve_eps=%g max_new_tests=%d max_trim_passes=%d max_rounds_fuse=%d",
        no_improve_rounds,
        improve_eps,
        max_new_tests,
        max_trim_passes,
        max_rounds_fuse,
    )
    logger.info("[LLM] baseline total_py_bytes=%d", bytes_before)

    for round_idx in range(1, max_rounds_fuse + 1):
        logger.info("\n[LLM] ===== Round %d (fuse max %d) =====", round_idx, max_rounds_fuse)

        success, artifacts = run_trim_passes(
            lambda_script=lambda_script,
            entry_script=entry_script,
            library_paths=library_paths,
            logger=logger,
            max_trim_passes=max_trim_passes,
        )
        if not success:
            logger.error("[LLM] Trim round failed; stop.")
            break

        bytes_after = total_py_bytes(target_dir, exclude_names=excl)
        round_ratio = (bytes_before - bytes_after) / bytes_before if bytes_before else 0.0
        logger.info(
            "[LLM] bytes_before=%d bytes_after=%d round_shrink_ratio=%.6f best_bytes=%d",
            bytes_before,
            bytes_after,
            round_ratio,
            best_bytes,
        )

        # Improvement = new historical low on total .py bytes; optional minimum relative shrink this round
        new_best = bytes_after < best_bytes
        meaningful = improve_eps <= 0 or round_ratio >= improve_eps
        if new_best and meaningful:
            best_bytes = bytes_after
            no_improve = 0
            logger.info("[LLM] New best total_py_bytes=%d (round_shrink_ratio=%.6f). Reset no_improve=0", best_bytes, round_ratio)
        else:
            no_improve += 1
            if not new_best:
                logger.info("[LLM] No new best (best_bytes=%d). no_improve=%d/%d", best_bytes, no_improve, no_improve_rounds)
            else:
                logger.info(
                    "[LLM] Below best but round_shrink_ratio=%.6f < improve_eps=%g; no_improve=%d/%d",
                    round_ratio,
                    improve_eps,
                    no_improve,
                    no_improve_rounds,
                )

        bytes_before = bytes_after

        if no_improve >= no_improve_rounds:
            logger.info("[LLM] Stop: no effective shrink vs best for %d consecutive rounds.", no_improve_rounds)
            break

        coverage_hint = artifacts.get("coverage_hint") or {}
        logger.info(
            "[LLM] coverage_hint: nonzero_files=%s total_lines_hint_files=%s",
            coverage_hint.get("num_nonzero_files"),
            coverage_hint.get("num_files_in_lib"),
        )

        prev_total_lines = _coverage_total_lines(artifacts.get("pass_covered") or {})
        logger.info("[LLM] tracer covered line-instances sum (all files)=%d", prev_total_lines)

        with open(data_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
        existing_tests = current_data.get("tests", [])
        if not isinstance(existing_tests, list):
            existing_tests = []

        best_coverage_total_lines = max(best_coverage_total_lines, prev_total_lines)

        logger.info("[LLM] Generating additional tests...")
        new_tests = generate_additional_tests(
            lambda_path=lambda_script,
            existing_tests=existing_tests,
            requirements_path=requirements_path,
            coverage_hint=coverage_hint,
            previous_total_lines=prev_total_lines,
            previous_nonzero_files=coverage_hint.get("num_nonzero_files", 0),
            best_total_lines=best_coverage_total_lines,
            max_new_tests=max_new_tests,
        )
        if not new_tests:
            logger.info("[LLM] LLM produced no valid new tests this round.")
            continue

        logger.info("[LLM] Candidate additional tests: %d", len(new_tests))
        for t in new_tests:
            name = t.get("name", "<?>")
            keys = _event_keys_from_test(t)
            fp = _fingerprint_event(t)
            logger.info(f"[LLM]   [CAND] name={name} event_keys={keys} fp={fp}")

        ok, msg = validate_candidate_tests(target_dir, entry_script, new_tests)
        if not ok:
            logger.warning("[LLM] Candidate validation failed: %s — skipping these tests.", msg)
            continue

        current_data["tests"] = existing_tests + new_tests
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(current_data, f, ensure_ascii=False, indent=2)
        logger.info(
            "[LLM] Accepted new tests=%d total_tests=%d",
            len(new_tests),
            len(current_data["tests"]),
        )

    logger.info("[LLM] Outer loop finished. Final best total_py_bytes=%d", best_bytes)
