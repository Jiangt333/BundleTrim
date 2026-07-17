#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import csv
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.library_filter import (
    collect_root_filter_metrics,
    load_manifest_lambda_imports,
    load_manifest_requirement_distributions,
    read_lambda_import_roots,
    _root_names_for_distributions,
)


DEFAULT_BENCHMARKS = [
    "chdb-olap",
    "dna-visualization",
    "epub-pdf",
    "ffmpeg",
    "huggingface",
    "igraph",
    "image-resize",
    "jsym",
    "lightgbm",
    "lxml",
    "markdown",
    "pandas",
    "qiskit-nature",
    "resnet",
    "scikit",
    "shapely-numpy",
    "skimage",
    "spacy",
    "tensorflow",
    "textblob",
    "wine",
]


FIELDNAMES = [
    "benchmark",
    "source_dir",
    "result_dir",
    "root",
    "root_name",
    "direct_import",
    "requirement_declared",
    "target_usage_nonempty",
    "target_usage",
    "support_only",
    "py_files",
    "native_files",
    "is_libs",
    "is_binary_file",
    "is_tooling",
    "max_module_risk",
    "max_module_risk_module",
    "dynamic_import_count",
    "star_reexport_count",
    "high_risk",
    "skip_trim",
    "decision_reasons",
    "hdd_attempts",
    "hdd_failed",
    "trim_time",
    "final_success",
]


def _load_json(path: Path) -> Dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _latest_result_dir(benchmark_root: Path, benchmark: str) -> Path | None:
    candidates = sorted(
        p for p in benchmark_root.glob(f"{benchmark}-trimmed-*") if p.is_dir()
    )
    with_manifest = [p for p in candidates if (p / "autotrim_library_manifest.json").is_file()]
    if with_manifest:
        return with_manifest[-1]
    return candidates[-1] if candidates else None


def _parse_usage_from_log(log_path: Path) -> Dict[str, set]:
    if not log_path.is_file():
        return {}
    usage_re = re.compile(r"Detected target package usage:\s*(\{.*\})")
    try:
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = usage_re.search(line)
            if not m:
                continue
            raw = m.group(1)
            parsed = ast.literal_eval(raw)
            return {str(k): set(v or []) for k, v in parsed.items()}
    except Exception:
        return {}
    return {}


def _parse_history_from_log(log_path: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "hdd_attempts": "N/A",
        "hdd_failed": "N/A",
        "trim_time": "N/A",
        "final_success": "N/A",
    }
    if not log_path.is_file():
        return out
    total_re = re.compile(r"TOTAL\s+(\d+)\s+\d+\s+(\d+)\s+")
    trim_re = re.compile(r"TrimPipelineTotal\s+([0-9.]+)")
    try:
        text = log_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return out
    for line in text.splitlines():
        m = total_re.search(line)
        if m:
            out["hdd_attempts"] = int(m.group(1))
            out["hdd_failed"] = int(m.group(2))
        m = trim_re.search(line)
        if m:
            out["trim_time"] = float(m.group(1))
    if "Auto-Trimmer completed successfully." in text:
        out["final_success"] = True
    elif "Pipeline failed" in text or "Trimming failed" in text:
        out["final_success"] = False
    return out


def _library_paths_from_manifest(result_dir: Path) -> List[str]:
    manifest = _load_json(result_dir / "autotrim_library_manifest.json")
    paths = []
    for raw in manifest.get("library_paths") or []:
        path = Path(str(raw))
        if path.exists():
            paths.append(str(path))
            continue
        base = path.name
        mapped = result_dir / "site-packages" / base
        if mapped.exists():
            paths.append(str(mapped))
            continue
        mapped = result_dir / base
        if mapped.exists():
            paths.append(str(mapped))
            continue
        paths.append(str(path))
    return paths


def collect_benchmark_rows(benchmark_root: Path, benchmark: str) -> List[Dict[str, Any]]:
    result_dir = _latest_result_dir(benchmark_root, benchmark)
    source_dir = benchmark_root / benchmark
    if result_dir is None:
        return [{
            "benchmark": benchmark,
            "source_dir": str(source_dir),
            "result_dir": "N/A",
            "root": "N/A",
            "root_name": "N/A",
            "direct_import": "N/A",
            "requirement_declared": "N/A",
            "target_usage_nonempty": "N/A",
            "target_usage": "N/A",
            "support_only": "N/A",
            "py_files": "N/A",
            "native_files": "N/A",
            "is_libs": "N/A",
            "is_binary_file": "N/A",
            "is_tooling": "N/A",
            "max_module_risk": "N/A",
            "max_module_risk_module": "N/A",
            "dynamic_import_count": "N/A",
            "star_reexport_count": "N/A",
            "high_risk": "N/A",
            "skip_trim": "N/A",
            "decision_reasons": "N/A",
            "hdd_attempts": "N/A",
            "hdd_failed": "N/A",
            "trim_time": "N/A",
            "final_success": "N/A",
        }]

    log_path = result_dir / "auto_trimmer_steps.log"
    library_paths = _library_paths_from_manifest(result_dir)
    target_usage = _parse_usage_from_log(log_path)
    lambda_script = source_dir / "lambda.py"
    lambda_roots = load_manifest_lambda_imports(str(result_dir))
    if not lambda_roots and lambda_script.is_file():
        lambda_roots = read_lambda_import_roots(str(lambda_script))
    requirement_roots = _root_names_for_distributions(
        load_manifest_requirement_distributions(str(result_dir))
    )
    history = _parse_history_from_log(log_path)

    rows = []
    for metric in collect_root_filter_metrics(
        library_paths,
        target_usage,
        lambda_roots,
        requirement_declared_roots=requirement_roots,
    ):
        row = {
            "benchmark": benchmark,
            "source_dir": str(source_dir),
            "result_dir": str(result_dir),
            "root": metric.root,
            "root_name": metric.root_name,
            "direct_import": metric.direct_import,
            "requirement_declared": metric.requirement_declared,
            "target_usage_nonempty": metric.target_usage_nonempty,
            "target_usage": ";".join(metric.target_usage),
            "support_only": metric.support_only,
            "py_files": metric.py_files,
            "native_files": metric.native_files,
            "is_libs": metric.is_libs,
            "is_binary_file": metric.is_binary_file,
            "is_tooling": metric.is_tooling,
            "max_module_risk": metric.max_module_risk,
            "max_module_risk_module": metric.max_module_risk_module,
            "dynamic_import_count": metric.dynamic_import_count,
            "star_reexport_count": metric.star_reexport_count,
            "high_risk": metric.high_risk,
            "skip_trim": metric.skip_trim,
            "decision_reasons": ";".join(metric.decision_reasons),
        }
        row.update(history)
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect support-only high-risk root calibration metrics.")
    parser.add_argument(
        "--benchmark-root",
        default="/home/jiangt/Agent-Slicer/auto_dep_trimmer_benchmark",
    )
    parser.add_argument("--output-csv", default="library_filter_calibration.csv")
    parser.add_argument("--output-json", default="library_filter_calibration.json")
    parser.add_argument("--benchmarks", nargs="*", default=DEFAULT_BENCHMARKS)
    args = parser.parse_args()

    benchmark_root = Path(args.benchmark_root).resolve()
    rows: List[Dict[str, Any]] = []
    for benchmark in args.benchmarks:
        rows.extend(collect_benchmark_rows(benchmark_root, benchmark))

    with open(args.output_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(rows)} rows to {args.output_csv} and {args.output_json}")


if __name__ == "__main__":
    main()
