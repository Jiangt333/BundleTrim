"""
Format branch coverage for logs and LLM prompts (library-focused; Tracer source=library_paths).
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional


def build_branch_coverage_hint(branch_summary: Optional[Dict[str, Any]], max_files: int = 12) -> Dict[str, Any]:
    """
    Compact dict for generate_additional_tests prompt (avoid huge JSON).
    """
    if not branch_summary or not isinstance(branch_summary, dict):
        return {
            "branch_trace_enabled": False,
            "library_files_with_missing_branches": 0,
            "total_missing_branch_arcs": 0,
            "samples": [],
        }
    files = branch_summary.get("files") or {}
    totals = branch_summary.get("totals") or {}
    samples: List[str] = []
    n = 0
    for fpath in sorted(files.keys()):
        if n >= max_files:
            break
        info = files[fpath]
        if not isinstance(info, dict):
            continue
        miss = int(info.get("n_missing_branches") or 0)
        if miss <= 0:
            continue
        short = os.path.basename(fpath)
        arcs = info.get("missing_arcs_sample") or []
        arc_s = ", ".join(f"{a}->{b}" for a, b in arcs[:5])
        samples.append(f"{short}: missing_branches={miss} sample_arcs=[{arc_s}]")
        n += 1
    return {
        "branch_trace_enabled": bool(branch_summary.get("enabled")),
        "library_files_with_missing_branches": int(totals.get("files_with_missing_branches") or 0),
        "total_missing_branch_arcs": int(totals.get("missing_arcs") or 0),
        "samples": samples,
    }


def log_branch_coverage_report(
    logger,
    library_branch_hints: List[Dict[str, Any]],
    branch_summary: Optional[Dict[str, Any]],
) -> None:
    """Emit [Branch coverage] lines after Tracer (suite-level, library only)."""
    if branch_summary is None:
        logger.info(
            "[Branch coverage] no branch_summary (tracer did not return parsed __AUTOTRIMMER_COVERAGE__ payload)."
        )
        return
    if not isinstance(branch_summary, dict):
        logger.info("[Branch coverage] branch_summary is not a dict; skipping report.")
        return
    if "enabled" not in branch_summary:
        logger.info(
            "[Branch coverage] branch_summary missing 'enabled' key (empty or malformed payload) — "
            "cannot report branch gaps; check tracer subprocess output / JSON parse."
        )
        return
    if not branch_summary.get("enabled"):
        logger.info(
            "[Branch coverage] branch_summary reports enabled=false (unexpected; tracer should always use branch coverage)."
        )
        return

    totals = branch_summary.get("totals") or {}
    logger.info(
        "[Branch coverage] library: files_measured=%s files_with_missing_branches=%s total_missing_branch_arcs=%s",
        totals.get("files_measured"),
        totals.get("files_with_missing_branches"),
        totals.get("missing_arcs"),
    )
    files = branch_summary.get("files") or {}
    for fpath, info in list(files.items())[:20]:
        if not isinstance(info, dict):
            continue
        mb = int(info.get("n_missing_branches") or 0)
        if mb <= 0:
            continue
        rel = os.path.basename(fpath)
        sample = info.get("missing_arcs_sample") or []
        logger.info(
            "[Branch coverage]   file=%s missing_branches=%s sample=%s",
            rel,
            mb,
            sample[:8],
        )

    # Cross static hints with missing branch lines (same file)
    if library_branch_hints:
        missing_lines_by_file: Dict[str, List[int]] = {}
        for fpath, info in files.items():
            if isinstance(info, dict) and info.get("missing_branch_lines"):
                missing_lines_by_file[os.path.abspath(fpath)] = list(info["missing_branch_lines"])

        uncovered_hints = 0
        for h in library_branch_hints:
            if h.get("scope") != "library":
                continue
            fp = h.get("file")
            line = int(h.get("line") or 0)
            if not fp or line <= 0:
                continue
            ap = os.path.abspath(str(fp))
            mls = missing_lines_by_file.get(ap)
            if mls and line in mls:
                uncovered_hints += 1
                logger.info(
                    "[Branch coverage]   static hint still partially uncovered: %s:%s kind=%s snippet=%s",
                    os.path.basename(str(fp)),
                    line,
                    h.get("kind"),
                    (str(h.get("snippet") or ""))[:80],
                )
        if uncovered_hints == 0 and missing_lines_by_file:
            logger.info(
                "[Branch coverage] static library branch hints: %d entries (none matched missing branch lines exactly)",
                len(library_branch_hints),
            )
