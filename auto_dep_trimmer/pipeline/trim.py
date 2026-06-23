"""
Shared Tracer → HDD trimming pipeline (multi inner passes).
Imported by main.py. Uses lazy import of main's backup helpers
to avoid circular import at module load time.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import time
from typing import Any, Dict, List, Tuple

from analysis.library_branch_hints import collect_library_branch_hints
from analysis.library_branch_report import log_branch_coverage_report
from core.risk_analyzer import analyze_risk
from core.static_gate import build_static_gate


STRATEGY_ENV = "AUTO_TRIMMER_STRATEGY"
VALID_STRATEGIES = {"auto", "aggressive", "conservative"}


class _StageTimings:
    """Collect ordered wall-clock timings and emit one final comparison table."""

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger
        self.started = time.perf_counter()
        self.records: List[Dict[str, Any]] = []

    def start(self, name: str) -> Tuple[str, float]:
        return name, time.perf_counter()

    def stop(self, token: Tuple[str, float]) -> float:
        name, started = token
        elapsed = time.perf_counter() - started
        self.records.append({"stage": name, "elapsed_sec": elapsed})
        self.logger.info("[STAGE-TIME] %s: %.3f 秒 (%.2f 分钟)", name, elapsed, elapsed / 60.0)
        return elapsed

    def elapsed(self) -> float:
        return time.perf_counter() - self.started

    def log_summary(self) -> None:
        pipeline_elapsed = self.elapsed()
        self.logger.info("==== 各阶段耗时汇总 ====")
        self.logger.info("%-52s %12s %12s %9s", "Stage", "Seconds", "Minutes", "Pipeline%")
        self.logger.info("-" * 90)
        for record in self.records:
            elapsed = float(record["elapsed_sec"])
            percent = elapsed / pipeline_elapsed * 100.0 if pipeline_elapsed else 0.0
            self.logger.info(
                "%-52s %12.3f %12.2f %8.2f%%",
                record["stage"], elapsed, elapsed / 60.0, percent,
            )
        self.logger.info("-" * 90)
        self.logger.info(
            "%-52s %12.3f %12.2f %8.2f%%",
            "TrimPipelineTotal", pipeline_elapsed, pipeline_elapsed / 60.0, 100.0,
        )

    def to_jsonable(self) -> Dict[str, Any]:
        return {
            "pipeline_total_sec": self.elapsed(),
            "stages": [dict(record) for record in self.records],
        }


def _normalize_strategy(value: str | None) -> str:
    strategy = (value or "auto").strip().lower()
    return strategy if strategy in VALID_STRATEGIES else "auto"


def _log_tracer_coverage_detail(
    log: logging.Logger, covered_lines_map: Dict[str, Any], label: str = "[Tracer]"
) -> None:
    if not covered_lines_map:
        log.info("%s 覆盖明细: (无库内文件条目)", label)
        return
    n_nonzero = sum(1 for lines in covered_lines_map.values() if lines)
    log.info("%s 覆盖明细: 共 %d 个路径，其中 %d 个有覆盖行", label, len(covered_lines_map), n_nonzero)
    for path in sorted(covered_lines_map.keys()):
        lines = covered_lines_map[path]
        n = len(lines) if lines else 0
        log.debug("%s   文件=%s  覆盖行数=%d", label, path, n)
        if not lines:
            continue
        sorted_lines = sorted(lines)
        if n <= 30:
            log.debug("%s     行号: %s", label, sorted_lines)
        else:
            log.debug("%s     行号(前20): %s ... (共 %d 行)", label, sorted_lines[:20], n)


def _compute_coverage_hint(
    covered_lines_map: Dict[str, set], library_paths: List[str], max_items: int = 30
) -> Dict[str, Any]:
    lib_abs = [os.path.abspath(p) for p in library_paths]
    covered_files = []
    for fpath, lines in sorted(covered_lines_map.items()):
        ap = os.path.abspath(fpath)
        if not any(ap.startswith(lp) for lp in lib_abs):
            continue
        covered_files.append((ap, len(lines) if lines else 0))
    covered_files.sort(key=lambda x: (x[1], x[0]))
    return {
        "num_files_in_lib": len(covered_files),
        "num_nonzero_files": sum(1 for _, n in covered_files if n > 0),
        "lowest_files": [{"file": f, "covered_lines": n} for f, n in covered_files[:max_items]],
    }


def run_entry_script_oracle(entry_script: str) -> Tuple[bool, Dict[str, Any]]:
    """Run the auto-trim entry script as oracle (shared by PackageEntrySlimmer and PreSlimRewriter)."""
    timeout_s = int(
        (os.environ.get("AUTO_TRIMMER_AST_REWRITER_ORACLE_TIMEOUT_SECONDS") or "180").strip()
        or "180"
    )
    if timeout_s <= 0:
        timeout_s = 180
    try:
        ret = subprocess.run(
            [sys.executable, entry_script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_s,
            cwd=os.path.dirname(entry_script),
        )
        out = (ret.stdout or b"").decode("utf-8", errors="replace")
        err = (ret.stderr or b"").decode("utf-8", errors="replace")
        snippet = (out + "\n" + err).strip()
        m_exc = re.search(r"\n([A-Za-z_][A-Za-z0-9_\.]*Error):", "\n" + snippet)
        exc = m_exc.group(1) if m_exc else "unknown"
        m_frame = re.search(r'File "([^"]+)", line (\d+)', snippet)
        frame = f"{m_frame.group(1)}:{m_frame.group(2)}" if m_frame else ""
        detail = {
            "exception_type": exc,
            "traceback_first_frame": frame,
            "reason_snippet": snippet[:2000],
        }
        return (ret.returncode == 0, detail)
    except subprocess.TimeoutExpired:
        return (
            False,
            {
                "exception_type": "TimeoutExpired",
                "traceback_first_frame": "",
                "reason_snippet": "oracle timeout",
            },
        )


def run_trim_passes(
    lambda_script: str,
    entry_script: str,
    library_paths: List[str],
    logger: logging.Logger,
    max_trim_passes: int = 1,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Run Tracer → Usage → SymbolGraph → PackageSlimmer → PreSlimRewriter → HDD →
    function-local dead code elimination (DCE) for up to max_trim_passes inner iterations
    (stops early on fixed point or HDD failure).

    Returns (success, artifacts) where artifacts includes pass_covered, coverage_hint, last_target_usage.
    """
    from support.library_backup import (
        backup_original_libraries as _backup_original_libraries,
        cleanup_original_backups as _cleanup_original_backups,
        restore_original_libraries as _restore_original_libraries,
    )
    from core.tracer import Tracer
    from core.usage import analyze_target_usage
    from core.symbol_graph import LibrarySymbolGraph
    from core.package_slimmer import PackageEntrySlimmer
    from core.rewriter import PreSlimRewriter
    from core.hdd import HDDController
    from core.dead_code_elim import run_function_dead_code_elimination

    stage_timings = _StageTimings(logger)
    stage_timer = stage_timings.start("InitialLibraryBackup")
    _cleanup_original_backups(library_paths)
    _backup_original_libraries(library_paths)
    stage_timings.stop(stage_timer)

    prev_signature = None
    last_covered: Dict[str, Any] = {}
    last_target_usage: Dict[str, Any] = {}
    last_hint: Dict[str, Any] = {}
    last_branch_summary: Dict[str, Any] = {}
    oracle_stats_total: Dict[str, int] = {
        "attempts": 0,
        "pass_strict": 0,
        "fail_nonzero": 0,
        "timeouts": 0,
        "nonblocking_failures": 0,
    }
    strategy_profiles: List[Dict[str, Any]] = []
    requested_strategy = _normalize_strategy(os.environ.get(STRATEGY_ENV))

    for pass_idx in range(1, max_trim_passes + 1):
        logger.info(f"=== Trim pass {pass_idx}/{max_trim_passes} ===")

        logger.info("==== Tracer ====")
        logger.info("[Tracer] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.Tracer")
        tracer = Tracer(entry_script, library_paths)
        covered_lines_map = tracer.run_trace() or {}
        last_branch_summary = getattr(tracer, "branch_summary", None) or {}
        lib_hints = collect_library_branch_hints(lambda_script, library_paths)
        log_branch_coverage_report(logger, lib_hints, last_branch_summary)
        _log_tracer_coverage_detail(logger, covered_lines_map)
        last_covered = covered_lines_map
        if not covered_lines_map:
            logger.warning(
                "No coverage data collected for the libraries; continuing with empty coverage (static-only trimming)."
            )
            covered_lines_map = {}
        else:
            logger.info(f"Coverage collected for {len(covered_lines_map)} files.")
        logger.info("[Tracer] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== Usage ====")
        logger.info("[Usage] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.Usage")
        target_usage = analyze_target_usage(lambda_script, library_paths)
        last_target_usage = target_usage
        logger.info(f"Detected target package usage: {target_usage}")
        logger.info("[Usage] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== SymbolGraph(pre) ====")
        logger.info("[SymbolGraph(pre)] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.SymbolGraph(pre)")
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(pre)] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== PackageEntrySlimmer ====")
        logger.info("[PackageEntrySlimmer] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.PackageEntrySlimmer")
        if False and any(covered_lines_map.values()):  # DISABLED: let HDD handle __init__.py slimming

            def _package_slimmer_oracle() -> tuple[bool, dict]:
                return run_entry_script_oracle(entry_script)

            PackageEntrySlimmer(
                library_paths,
                target_usage,
                pre_slim_graph,
                validate_callback=_package_slimmer_oracle,
                logger=logger,
                covered_lines_map=covered_lines_map,
            ).slim()
            logger.info("Package entry slimming completed.")
        else:
            logger.info("PackageEntrySlimmer DISABLED — will rely on HDD only.")
        logger.info("[PackageEntrySlimmer] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== 补全 covered_lines_map ====")
        logger.info("[补全 covered_lines_map] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.CompleteCoverageMap")
        for lp in library_paths:
            if os.path.isdir(lp):
                for root, dirs, files in os.walk(lp):
                    dirs.sort()
                    for file in sorted(files):
                        if file.endswith(".py"):
                            fullpath = os.path.join(root, file)
                            if fullpath not in covered_lines_map:
                                covered_lines_map[fullpath] = set()
            elif os.path.isfile(lp) and lp.endswith(".py"):
                if lp not in covered_lines_map:
                    covered_lines_map[lp] = set()
        logger.info("[补全 covered_lines_map] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== SymbolGraph(完整) ====")
        logger.info("[SymbolGraph(完整)] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.SymbolGraph(full)")
        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(完整)] 阶段结束")
        stage_timings.stop(stage_timer)

        logger.info("==== RiskAnalyzer ====")
        logger.info("[RiskAnalyzer] 阶段开始")
        stage_timer = stage_timings.start(f"pass{pass_idx}.RiskAnalyzer")
        risk_profile = analyze_risk(library_paths, entry_script, symbol_graph, logger)
        try:
            risk_path = os.path.join(os.path.dirname(entry_script), "risk_profile.json")
            with open(risk_path, "w", encoding="utf-8") as f:
                json.dump(risk_profile.to_jsonable(), f, ensure_ascii=False, indent=2)
            logger.info("[RiskAnalyzer] profile written to %s", risk_path)
        except Exception as e:
            logger.warning("[RiskAnalyzer] failed to write profile: %s", e)
        logger.info("[RiskAnalyzer] 阶段结束")
        stage_timings.stop(stage_timer)

        strategy_profile: Dict[str, Any] = {
            "pass_idx": pass_idx,
            "requested_strategy": requested_strategy,
            "initial_strategy": "",
            "fallback": False,
            "fallback_reason": "",
            "attempts": [],
            "final_strategy": "",
        }

        def _write_strategy_profile() -> None:
            try:
                strategy_path = os.path.join(os.path.dirname(entry_script), "trim_strategy_profile.json")
                passes = list(strategy_profiles)
                if not any(item is strategy_profile for item in passes):
                    passes.append(strategy_profile)
                with open(strategy_path, "w", encoding="utf-8") as f:
                    json.dump({"passes": passes}, f, ensure_ascii=False, indent=2)
                logger.info("[Strategy] profile written to %s", strategy_path)
            except Exception as e:
                logger.warning("[Strategy] failed to write profile: %s", e)

        if requested_strategy == "conservative":
            initial_strategy = "conservative"
        elif requested_strategy == "aggressive":
            initial_strategy = "aggressive"
        else:
            initial_strategy = "aggressive" if getattr(risk_profile, "allow_aggressive", False) else "conservative"
        strategy_profile["initial_strategy"] = initial_strategy
        logger.info(
            "[Strategy] requested=%s initial=%s risk_allow_aggressive=%s",
            requested_strategy,
            initial_strategy,
            getattr(risk_profile, "allow_aggressive", None),
        )

        def _run_strategy_attempt(strategy: str, attempt_idx: int) -> Tuple[bool, Dict[str, Any]]:
            logger.info("==== Strategy Attempt %d: %s ====", attempt_idx, strategy)
            attempt_meta: Dict[str, Any] = {
                "attempt_idx": attempt_idx,
                "strategy": strategy,
                "success": False,
                "oracle_stats": {},
                "failure_reason": "",
                "failure_class": "",
                "failed_case_name": "",
                "failed_exception_type": "",
                "failed_trace_file_line": "",
            }
            timing_prefix = f"pass{pass_idx}.attempt{attempt_idx}.{strategy}"

            logger.info("==== SymbolGraph(%s) ====", strategy)
            stage_timer = stage_timings.start(f"{timing_prefix}.SymbolGraph")
            attempt_symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
            stage_timings.stop(stage_timer)

            logger.info("==== StaticGate(%s) ====", strategy)
            stage_timer = stage_timings.start(f"{timing_prefix}.StaticGate")
            attempt_static_gate = build_static_gate(
                library_paths,
                attempt_symbol_graph,
                risk_profile,
                logger,
                strategy=strategy,
            )
            try:
                gate_path = os.path.join(os.path.dirname(entry_script), "static_gate_profile.json")
                with open(gate_path, "w", encoding="utf-8") as f:
                    json.dump(attempt_static_gate.to_jsonable(), f, ensure_ascii=False, indent=2)
                logger.info("[StaticGate] profile written to %s", gate_path)
            except Exception as e:
                logger.warning("[StaticGate] failed to write profile: %s", e)
            stage_timings.stop(stage_timer)

            logger.info("==== PreSlimRewriter(%s) ====", strategy)
            logger.info("[PreSlimRewriter] 阶段开始")
            stage_timer = stage_timings.start(f"{timing_prefix}.PreSlimRewriter")
            _skip_preslim = os.environ.get("AUTO_TRIMMER_SKIP_PRESLIM", "").strip().lower() in (
                "1", "true", "yes", "on",
            ) or os.environ.get("AUTO_TRIMMER_SKIP_ASTREWRITER", "").strip().lower() in (
                "1", "true", "yes", "on",
            )
            pre_slim_stats = {}
            if _skip_preslim:
                logger.info("[PreSlimRewriter] Skipped (AUTO_TRIMMER_SKIP_PRESLIM=1)")
            elif any(covered_lines_map.values()) or attempt_symbol_graph.live_symbols:
                def _preslim_oracle_test() -> tuple[bool, dict]:
                    return run_entry_script_oracle(entry_script)

                pre_slim_stats = PreSlimRewriter(
                    library_paths,
                    covered_lines_map,
                    attempt_symbol_graph,
                    validate_callback=_preslim_oracle_test,
                    static_gate=attempt_static_gate,
                ).rewrite()
                if pre_slim_stats.get("files_accepted", 0) > 0:
                    logger.info("[PreSlimRewriter] Rebuilding SymbolGraph after accepted pre-slim changes")
                    attempt_symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
                    attempt_static_gate = build_static_gate(
                        library_paths,
                        attempt_symbol_graph,
                        risk_profile,
                        logger,
                        strategy=strategy,
                    )
                logger.info("Dependency-neutral pre-slimming completed.")
            else:
                logger.info("No coverage/live-symbol information available; skipping PreSlimRewriter.")
            logger.info("[PreSlimRewriter] 阶段结束")
            stage_timings.stop(stage_timer)
            attempt_meta["pre_slim_stats"] = pre_slim_stats

            logger.info("==== HDD(%s) ====", strategy)
            logger.info("[HDD] 阶段开始")
            stage_timer = stage_timings.start(f"{timing_prefix}.HDD")
            protected_files = {
                info.filepath
                for info in attempt_symbol_graph.module_infos.values()
                if attempt_symbol_graph.live_symbols.get(info.module_name)
            }
            hdd = HDDController(
                entry_script,
                library_paths,
                protected_files=protected_files,
                symbol_graph=attempt_symbol_graph,
                risk_profile=risk_profile,
                static_gate=attempt_static_gate,
                strategy=strategy,
            )
            try:
                success = hdd.prune(covered_lines_map)
            finally:
                hdd.cleanup()
            st = hdd.get_oracle_stats()
            last_hdd_error = hdd.get_last_oracle_error()
            fail_meta = hdd.get_last_failure_metadata()
            stmt_type_stats = hdd.get_stmt_type_stats()
            logger.info(hdd.dump_stmt_type_report())
            try:
                import json as _json
                stmt_stats_path = os.path.join(os.path.dirname(entry_script), "hdd_stmt_type_stats.json")
                with open(stmt_stats_path, "w", encoding="utf-8") as _f:
                    _json.dump(stmt_type_stats, _f, indent=2, ensure_ascii=False)
                logger.info(f"[HDD] Statement-type stats written to {stmt_stats_path}")
            except Exception as _e:
                logger.warning(f"[HDD] Failed to write stmt_type_stats.json: {_e}")
            for k in oracle_stats_total:
                oracle_stats_total[k] += int(st.get(k, 0))
            logger.info("[HDD] 阶段结束")
            stage_timings.stop(stage_timer)

            attempt_meta.update({
                "success": bool(success),
                "oracle_stats": dict(st),
                "failure_reason": last_hdd_error,
                "failure_class": str(fail_meta.get("failure_class") or ""),
                "failed_case_name": str(fail_meta.get("failed_case_name") or ""),
                "failed_exception_type": str(fail_meta.get("failed_exception_type") or ""),
                "failed_trace_file_line": str(fail_meta.get("failed_trace_file_line") or ""),
                "checkpoint_validation_failed": bool(getattr(hdd, "_checkpoint_validation_failed", False)),
            })
            return bool(success), attempt_meta

        attempt_order = [initial_strategy]
        if initial_strategy == "aggressive":
            attempt_order.append("conservative")

        success = False
        final_attempt_meta: Dict[str, Any] = {}
        for attempt_idx, strategy in enumerate(attempt_order, start=1):
            if attempt_idx > 1:
                logger.warning(
                    "[Strategy] Falling back from aggressive to conservative; restoring original libraries before retry."
                )
                stage_timer = stage_timings.start(f"pass{pass_idx}.attempt{attempt_idx}.RestoreOriginal")
                _restore_original_libraries(library_paths)
                stage_timings.stop(stage_timer)
                strategy_profile["fallback"] = True
                if not strategy_profile["fallback_reason"]:
                    strategy_profile["fallback_reason"] = final_attempt_meta.get("failure_reason", "aggressive_failed")
            ok, attempt_meta = _run_strategy_attempt(strategy, attempt_idx)
            strategy_profile["attempts"].append(attempt_meta)
            final_attempt_meta = attempt_meta
            _write_strategy_profile()
            if ok:
                success = True
                strategy_profile["final_strategy"] = strategy
                break
            if strategy == "aggressive" and "conservative" in attempt_order[attempt_idx:]:
                logger.warning("[Strategy] Aggressive attempt failed; conservative fallback will run.")
                continue
            break

        if success:
            logger.info("==== DCE (function-local) ====")
            stage_timer = stage_timings.start(f"pass{pass_idx}.DCE")
            run_function_dead_code_elimination(library_paths, logger)
            stage_timings.stop(stage_timer)

            logger.info("==== Final Oracle (post-DCE, regenerate .pyc) ====")
            stage_timer = stage_timings.start(f"pass{pass_idx}.FinalOracle")
            final_ok, final_detail = run_entry_script_oracle(entry_script)
            if not final_ok:
                logger.warning(
                    "[Final Oracle] DCE may have broken correctness: %s",
                    final_detail.get("reason_snippet", "")[:500],
                )
            else:
                logger.info("[Final Oracle] correctness verified, .pyc regenerated")
            stage_timings.stop(stage_timer)

        if not success:
            _restore_original_libraries(library_paths)
            _cleanup_original_backups(library_paths)
            strategy_profiles.append(strategy_profile)
            _write_strategy_profile()
            logger.error("Trimming failed or broke the script. Check logs.")
            stage_timings.log_summary()
            return False, {
                "pass_idx": pass_idx,
                "pass_covered": last_covered,
                "branch_summary": last_branch_summary,
                "coverage_hint": _compute_coverage_hint(last_covered, library_paths),
                "oracle_stats": dict(oracle_stats_total),
                "failure_reason": final_attempt_meta.get("failure_reason", ""),
                "failure_class": str(final_attempt_meta.get("failure_class") or ""),
                "failed_case_name": str(final_attempt_meta.get("failed_case_name") or ""),
                "failed_exception_type": str(final_attempt_meta.get("failed_exception_type") or ""),
                "failed_trace_file_line": str(final_attempt_meta.get("failed_trace_file_line") or ""),
                "block_decision": "rollback",
                "trim_strategy_profile": strategy_profile,
                "stage_timings": stage_timings.to_jsonable(),
            }

        strategy_profiles.append(strategy_profile)
        _write_strategy_profile()

        stage_timer = stage_timings.start(f"pass{pass_idx}.RefreshLibraryBackup")
        _cleanup_original_backups(library_paths)
        _backup_original_libraries(library_paths)
        stage_timings.stop(stage_timer)

        signature = tuple(
            sorted((path, tuple(sorted(lines))) for path, lines in covered_lines_map.items() if lines)
        )
        if signature == prev_signature:
            logger.info("Reached a fixed point; stopping iterative trimming.")
            break
        prev_signature = signature
        last_hint = _compute_coverage_hint(covered_lines_map, library_paths)

    stage_timer = stage_timings.start("FinalBackupCleanup")
    _cleanup_original_backups(library_paths)
    stage_timings.stop(stage_timer)
    stage_timings.log_summary()
    return True, {
        "last_target_usage": last_target_usage,
        "coverage_hint": last_hint,
        "branch_summary": last_branch_summary,
        "pass_covered": last_covered,
        "oracle_stats": dict(oracle_stats_total),
        "trim_strategy_profiles": strategy_profiles,
        "stage_timings": stage_timings.to_jsonable(),
    }
