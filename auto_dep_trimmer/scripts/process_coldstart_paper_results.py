#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


METRICS = [
    ("init_ms", "Init"),
    ("duration_ms", "Handler"),
    ("billed_duration_ms", "Billed Duration"),
    ("e2e_ms", "E2E"),
    ("memory_mb", "Memory"),
    ("app_init_ms", "App Init"),
    ("app_handler_ms", "App Handler"),
    ("app_import_ms", "App Import"),
]


def _float_or_none(value: str | None) -> float | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    return float(value)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _std_population(values: list[float]) -> float:
    if not values:
        return 0.0
    mean = _mean(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))


def _std_sample(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = _mean(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1))


def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * percent / 100.0
    lower = math.floor(pos)
    upper = math.ceil(pos)
    if lower == upper:
        return ordered[int(pos)]
    weight = pos - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _stats(values: list[float]) -> dict[str, float]:
    if not values:
        return {"mean": 0.0, "p50": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0, "std": 0.0}
    return {
        "mean": _mean(values),
        "p50": _percentile(values, 50),
        "p90": _percentile(values, 90),
        "p95": _percentile(values, 95),
        "p99": _percentile(values, 99),
        "std": _std_sample(values),
    }


def filter_by_e2e_zscore(rows: list[dict[str, str]], z_threshold: float) -> list[dict[str, str]]:
    e2e_values = [_float_or_none(row.get("e2e_ms")) for row in rows]
    valid_e2e = [value for value in e2e_values if value is not None]
    if not valid_e2e:
        return list(rows)
    mean = _mean(valid_e2e)
    std = _std_population(valid_e2e)
    if std == 0.0:
        return list(rows)

    kept: list[dict[str, str]] = []
    for row, e2e in zip(rows, e2e_values):
        if e2e is None:
            continue
        if abs((e2e - mean) / std) < z_threshold:
            kept.append(row)
    return kept


def infer_app_name(path: Path, input_suffix: str) -> str:
    name = path.name
    if input_suffix and name.endswith(input_suffix):
        return name[: -len(input_suffix)]
    if name.endswith(".csv"):
        return name[:-4]
    return path.stem


def process_file(
    src: Path,
    dst_dir: Path,
    z_threshold: float,
    input_suffix: str,
    output_suffix: str,
    filter_outliers: bool,
    write_output: bool,
) -> dict[str, str]:
    app = infer_app_name(src, input_suffix)
    with src.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    kept = filter_by_e2e_zscore(rows, z_threshold) if filter_outliers else list(rows)
    dst = dst_dir / f"{app}{output_suffix}.csv"
    if write_output:
        with dst.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(kept)

    summary: dict[str, str] = {
        "app": app,
        "source_csv": str(src),
        "output_csv": str(dst) if write_output else "",
        "raw_samples": str(len(rows)),
        "kept_samples": str(len(kept)),
        "removed_samples": str(len(rows) - len(kept)),
        "z_threshold": f"{z_threshold:g}" if filter_outliers else "",
    }

    for column, label in METRICS:
        values = [_float_or_none(row.get(column)) for row in kept]
        metric_values = [value for value in values if value is not None]
        stat = _stats(metric_values)
        prefix = label.lower().replace(" ", "_")
        summary[f"{prefix}_mean"] = f"{stat['mean']:.3f}"
        summary[f"{prefix}_p50"] = f"{stat['p50']:.3f}"
        summary[f"{prefix}_p90"] = f"{stat['p90']:.3f}"
        summary[f"{prefix}_p95"] = f"{stat['p95']:.3f}"
        summary[f"{prefix}_p99"] = f"{stat['p99']:.3f}"
        summary[f"{prefix}_std"] = f"{stat['std']:.3f}"
    return summary


def write_summary(rows: list[dict[str, str]], path: Path) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_markdown(rows: list[dict[str, str]]) -> None:
    fields = [
        "app",
        "raw_samples",
        "kept_samples",
        "removed_samples",
    ]
    for _, label in METRICS:
        prefix = label.lower().replace(" ", "_")
        fields.extend(
            [
                f"{prefix}_mean",
                f"{prefix}_p50",
                f"{prefix}_p90",
                f"{prefix}_p95",
                f"{prefix}_p99",
                f"{prefix}_std",
            ]
        )
    print("| " + " | ".join(fields) + " |")
    print("|" + "|".join(["---"] * len(fields)) + "|")
    for row in rows:
        print("| " + " | ".join(row.get(field, "") for field in fields) + " |")


def main(argv: list[str] | None = None) -> int:
    default_root = Path(__file__).resolve().parents[1] / "my_paper_results"
    parser = argparse.ArgumentParser(
        description="Filter cold-start CSVs with the lambda-TRIM Fig.8 E2E z-score rule."
    )
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument("--input-dir", default="debloated")
    parser.add_argument("--input-pattern", default="*-debloat.csv")
    parser.add_argument("--input-suffix", default="-debloat.csv")
    parser.add_argument("--output-dir", default="debloated-pure")
    parser.add_argument("--output-suffix", default="-debloat-pure")
    parser.add_argument("--summary", default="debloated_pure_summary.csv")
    parser.add_argument("--z-threshold", type=float, default=3.0)
    parser.add_argument("--no-filter", action="store_true", help="Summarize all rows without E2E z-score filtering")
    parser.add_argument("--no-output", action="store_true", help="Only write the summary CSV, not per-app filtered CSVs")
    args = parser.parse_args(argv)

    src_dir = args.root / args.input_dir
    dst_dir = args.root / args.output_dir
    dst_dir.mkdir(parents=True, exist_ok=True)

    summaries = [
        process_file(
            path,
            dst_dir,
            args.z_threshold,
            args.input_suffix,
            args.output_suffix,
            not args.no_filter,
            not args.no_output,
        )
        for path in sorted(src_dir.glob(args.input_pattern))
    ]
    write_summary(summaries, args.root / args.summary)
    print_markdown(summaries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
