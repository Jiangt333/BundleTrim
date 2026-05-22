"""
Shared Tracer → HDD trimming pipeline (multi inner passes).
Imported by main.py and llm_integration.py. Uses lazy import of main's backup helpers
to avoid circular import at module load time.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Tuple

from analysis.library_branch_hints import collect_library_branch_hints
from analysis.library_branch_report import log_branch_coverage_report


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
    for fpath, lines in covered_lines_map.items():
        ap = os.path.abspath(fpath)
        if not any(ap.startswith(lp) for lp in lib_abs):
            continue
        covered_files.append((ap, len(lines) if lines else 0))
    covered_files.sort(key=lambda x: x[1])
    return {
        "num_files_in_lib": len(covered_files),
        "num_nonzero_files": sum(1 for _, n in covered_files if n > 0),
        "lowest_files": [{"file": f, "covered_lines": n} for f, n in covered_files[:max_items]],
    }


def run_entry_script_oracle(entry_script: str) -> Tuple[bool, Dict[str, Any]]:
    """Run the auto-trim entry script as oracle (shared by PackageEntrySlimmer and ASTRewriter)."""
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
    Run Tracer → Usage → SymbolGraph → PackageSlimmer → ASTRewriter → HDD →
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
    from core.rewriter import ASTRewriter
    from core.hdd import HDDController
    from core.dead_code_elim import run_function_dead_code_elimination

    _cleanup_original_backups(library_paths)
    _backup_original_libraries(library_paths)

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

    for pass_idx in range(1, max_trim_passes + 1):
        logger.info(f"=== Trim pass {pass_idx}/{max_trim_passes} ===")

        logger.info("==== Tracer ====")
        logger.info("[Tracer] 阶段开始")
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

        logger.info("==== Usage ====")
        logger.info("[Usage] 阶段开始")
        target_usage = analyze_target_usage(lambda_script, library_paths)
        last_target_usage = target_usage
        logger.info(f"Detected target package usage: {target_usage}")
        logger.info("[Usage] 阶段结束")

        logger.info("==== SymbolGraph(pre) ====")
        logger.info("[SymbolGraph(pre)] 阶段开始")
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(pre)] 阶段结束")

        logger.info("==== PackageEntrySlimmer ====")
        logger.info("[PackageEntrySlimmer] 阶段开始")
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

        logger.info("==== 补全 covered_lines_map ====")
        logger.info("[补全 covered_lines_map] 阶段开始")
        for lp in library_paths:
            if os.path.isdir(lp):
                for root, _dirs, files in os.walk(lp):
                    for file in files:
                        if file.endswith(".py"):
                            fullpath = os.path.join(root, file)
                            if fullpath not in covered_lines_map:
                                covered_lines_map[fullpath] = set()
            elif os.path.isfile(lp) and lp.endswith(".py"):
                if lp not in covered_lines_map:
                    covered_lines_map[lp] = set()
        logger.info("[补全 covered_lines_map] 阶段结束")

        logger.info("==== SymbolGraph(完整) ====")
        logger.info("[SymbolGraph(完整)] 阶段开始")
        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        logger.info("[SymbolGraph(完整)] 阶段结束")

        logger.info("==== ASTRewriter ====")
        logger.info("[ASTRewriter] 阶段开始")
        _skip_ast = os.environ.get("AUTO_TRIMMER_SKIP_ASTREWRITER", "").strip().lower() in (
            "1", "true", "yes", "on",
        )
        if _skip_ast:
            logger.info("[ASTRewriter] Skipped (AUTO_TRIMMER_SKIP_ASTREWRITER=1)")
        elif any(covered_lines_map.values()):
            def _ast_rewriter_oracle_test() -> tuple[bool, dict]:
                return run_entry_script_oracle(entry_script)

            ASTRewriter(
                library_paths,
                covered_lines_map,
                symbol_graph,
                validate_callback=_ast_rewriter_oracle_test,
            ).rewrite()
            logger.info("Coverage-based rewriting completed.")
        else:
            logger.info("No per-line coverage available; skipping ASTRewriter (will rely on package slimming + HDD).")
        logger.info("[ASTRewriter] 阶段结束")

        logger.info("==== HDD ====")
        logger.info("[HDD] 阶段开始")
        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }
        hdd = HDDController(entry_script, library_paths, protected_files=protected_files,
                           symbol_graph=symbol_graph)
        try:
            success = hdd.prune(covered_lines_map)
        finally:
            hdd.cleanup()
        st = hdd.get_oracle_stats()
        last_hdd_error = hdd.get_last_oracle_error()
        fail_meta = hdd.get_last_failure_metadata()
        stmt_type_stats = hdd.get_stmt_type_stats()
        logger.info(hdd.dump_stmt_type_report())
        # Write structured stats to JSON in target directory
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

        if success:
            logger.info("==== DCE (function-local) ====")
            run_function_dead_code_elimination(library_paths, logger)

            # DCE 修改了 .py 文件，需要重新运行 oracle 以生成有效的 .pyc
            logger.info("==== Final Oracle (post-DCE, regenerate .pyc) ====")
            final_ok, final_detail = run_entry_script_oracle(entry_script)
            if not final_ok:
                logger.warning(
                    "[Final Oracle] DCE may have broken correctness: %s",
                    final_detail.get("reason_snippet", "")[:500],
                )
            else:
                logger.info("[Final Oracle] correctness verified, .pyc regenerated")

        if not success:
            _restore_original_libraries(library_paths)
            _cleanup_original_backups(library_paths)
            logger.error("Trimming failed or broke the script. Check logs.")
            return False, {
                "pass_idx": pass_idx,
                "pass_covered": last_covered,
                "branch_summary": last_branch_summary,
                "coverage_hint": _compute_coverage_hint(last_covered, library_paths),
                "oracle_stats": dict(oracle_stats_total),
                "failure_reason": last_hdd_error,
                "failure_class": str(fail_meta.get("failure_class") or ""),
                "failed_case_name": str(fail_meta.get("failed_case_name") or ""),
                "failed_exception_type": str(fail_meta.get("failed_exception_type") or ""),
                "failed_trace_file_line": str(fail_meta.get("failed_trace_file_line") or ""),
                "block_decision": "rollback",
            }

        _cleanup_original_backups(library_paths)
        _backup_original_libraries(library_paths)

        signature = tuple(
            sorted((path, tuple(sorted(lines))) for path, lines in covered_lines_map.items() if lines)
        )
        if signature == prev_signature:
            logger.info("Reached a fixed point; stopping iterative trimming.")
            break
        prev_signature = signature
        last_hint = _compute_coverage_hint(covered_lines_map, library_paths)

    _cleanup_original_backups(library_paths)
    return True, {
        "last_target_usage": last_target_usage,
        "coverage_hint": last_hint,
        "branch_summary": last_branch_summary,
        "pass_covered": last_covered,
        "oracle_stats": dict(oracle_stats_total),
    }