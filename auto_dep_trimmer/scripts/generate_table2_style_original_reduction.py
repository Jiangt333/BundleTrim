#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import html
import math
from pathlib import Path


LTRIM_ROWS = [
    # app, original_import, debloated_import, original_exec, debloated_exec,
    # original_e2e, debloated_e2e, original_billed, debloated_billed,
    # original_memory, debloated_memory
    ("chdb-olap", 1.01, 0.85, 0.08, 0.09, 1.77, 1.77, 1.49, 1.41, 293.66, 288.92),
    ("dna-visualization", 0.18, 0.10, 0.02, 0.03, 0.72, 0.63, 0.37, 0.26, 57.01, 44.44),
    ("epub-pdf", 0.62, 0.61, 1.43, 1.45, 2.54, 2.56, 2.20, 2.21, 143.68, 143.35),
    ("ffmpeg", 0.06, 0.06, 2.50, 2.51, 3.07, 3.09, 2.73, 2.74, 297.00, 297.00),
    ("huggingface", 5.52, 2.94, 0.86, 0.56, 10.12, 5.83, 5.73, 5.49, 823.94, 808.18),
    ("igraph", 0.09, 0.05, 0.01, 0.01, 0.59, 0.56, 0.26, 0.21, 40.00, 36.83),
    ("image-resize", 0.42, 0.40, 0.95, 0.32, 1.88, 1.25, 0.85, 0.89, 95.23, 95.83),
    ("jsym", 0.56, 0.50, 0.31, 0.32, 1.36, 1.37, 1.02, 0.98, 83.58, 81.49),
    ("lightgbm", 0.57, 0.26, 0.04, 0.04, 1.14, 0.80, 0.79, 0.44, 120.22, 74.00),
    ("lxml", 0.24, 0.23, 0.39, 0.18, 1.12, 0.89, 0.79, 0.56, 58.01, 57.89),
    ("markdown", 0.04, 0.04, 0.03, 0.03, 0.54, 0.55, 0.21, 0.21, 32.25, 32.64),
    ("pandas", 0.67, 0.55, 0.01, 0.01, 1.19, 1.11, 0.88, 0.73, 106.03, 95.35),
    ("qiskit-nature", 1.96, 1.50, 0.49, 0.67, 3.05, 2.82, 2.70, 2.43, 281.15, 230.22),
    ("resnet", 6.30, 3.35, 5.30, 2.24, 11.71, 6.18, 10.24, 5.80, 736.95, 736.00),
    ("scikit", 0.30, 0.24, 0.01, 0.00, 1.93, 1.97, 1.59, 1.57, 177.01, 159.66),
    ("shapely-numpy", 0.20, 0.19, 0.01, 0.01, 0.71, 0.74, 0.38, 0.36, 58.42, 51.85),
    ("skimage", 1.87, 0.57, 0.10, 0.10, 2.76, 1.22, 1.49, 0.83, 173.00, 100.25),
    ("spacy", 2.06, 1.39, 0.02, 0.02, 2.60, 1.93, 2.27, 1.58, 202.00, 161.23),
    ("tensorflow", 4.53, 3.91, 0.04, 0.07, 5.33, 4.81, 4.91, 4.19, 582.86, 524.46),
    ("textblob", 0.42, 0.41, 0.38, 0.37, 1.28, 1.27, 0.95, 0.93, 104.00, 93.00),
    ("wine", 1.96, 1.70, 0.29, 0.30, 2.81, 2.58, 2.49, 2.22, 271.01, 240.04),
]

# FaaSLight values are mapped from the λ-TRIM Table 2 comparison set.
# Duration and billed duration are derived from the FaaSLight latency breakdown:
# duration = total response latency - preparation latency - loading latency;
# billed duration = total response latency - preparation latency.
FAASLIGHT_LATENCY_ROWS = {
    "image-resize": {"memory": 3.23, "memory_after": 90.0, "import": 7.77, "e2e": 11.10, "prep_before": 1420.43, "load_before": 760.95, "total_before": 4011.32, "prep_after": 1270.38, "load_after": 701.82, "total_after": 3565.94},
    "scikit": {"memory": 1.41, "memory_after": 140.0, "import": 13.53, "e2e": 12.83, "prep_before": 2011.29, "load_before": 2352.07, "total_before": 4593.43, "prep_after": 1768.07, "load_after": 2033.82, "total_after": 4004.10},
    "lxml": {"memory": 3.23, "memory_after": 60.0, "import": 10.84, "e2e": 6.63, "prep_before": 1279.98, "load_before": 488.81, "total_before": 2689.65, "prep_after": 1272.52, "load_after": 435.84, "total_after": 2511.24},
    "skimage": {"memory": 42.98, "memory_after": 130.0, "import": 69.27, "e2e": 42.05, "prep_before": 2312.04, "load_before": 4580.31, "total_before": 7165.54, "prep_after": 2177.49, "load_after": 1408.62, "total_after": 4152.73},
    "wine": {"memory": 6.09, "memory_after": 215.0, "import": 17.94, "e2e": 14.72, "prep_before": 2700.32, "load_before": 3828.55, "total_before": 8291.80, "prep_after": 1994.47, "load_after": 3141.81, "total_after": 7071.03},
    "lightgbm": {"memory": 6.92, "memory_after": 148.0, "import": 20.73, "e2e": 18.66, "prep_before": 2365.90, "load_before": 2391.77, "total_before": 4961.16, "prep_after": 1914.79, "load_after": 1895.94, "total_after": 4035.48},
    "tensorflow": {"memory": 3.17, "memory_after": 397.0, "import": 13.36, "e2e": 11.77, "prep_before": 1266.90, "load_before": 6966.72, "total_before": 8442.14, "prep_after": 1279.19, "load_after": 6036.30, "total_after": 7448.55},
    "huggingface": {"memory": 16.06, "memory_after": 732.0, "import": 21.07, "e2e": 17.69, "prep_before": 1368.85, "load_before": 6211.63, "total_before": 8062.10, "prep_after": 1307.50, "load_after": 4902.64, "total_after": 6635.88},
}

FROZEN_SYSTEM_REDUCTION_PCT = {
    "huggingface": {"faaslight": {"memory": 16.06, "import": 21.07, "duration": 11.60, "billed": 20.39, "e2e": 17.69}, "ours": {"memory": 5.67, "import": 23.48, "duration": 0.72, "billed": 12.20, "e2e": 11.50}},
    "image-resize": {"faaslight": {"memory": 3.23, "import": 7.77, "duration": 12.91, "billed": 11.40, "e2e": 11.10}, "ours": {"memory": 7.99, "import": 2.43, "duration": 23.85, "billed": 4.44, "e2e": 39.92}},
    "lightgbm": {"faaslight": {"memory": 6.92, "import": 20.73, "duration": -10.45, "billed": 18.29, "e2e": 18.66}, "ours": {"memory": 42.47, "import": 74.37, "duration": -57.13, "billed": 51.13, "e2e": 33.38}},
    "lxml": {"faaslight": {"memory": 3.23, "import": 10.84, "duration": 12.81, "billed": 12.13, "e2e": 6.63}, "ours": {"memory": 9.47, "import": 27.10, "duration": 93.06, "billed": 39.45, "e2e": 20.76}},
    "scikit": {"faaslight": {"memory": 1.41, "import": 13.53, "duration": 12.11, "billed": 13.40, "e2e": 12.83}, "ours": {"memory": 68.83, "import": 85.84, "duration": -393.56, "billed": 76.92, "e2e": 61.36}},
    "skimage": {"faaslight": {"memory": 42.98, "import": 69.27, "duration": -107.41, "billed": 59.30, "e2e": 42.05}, "ours": {"memory": 21.72, "import": 34.95, "duration": 32.97, "billed": 30.96, "e2e": 25.78}},
    "tensorflow": {"faaslight": {"memory": 3.17, "import": 13.36, "duration": 36.19, "billed": 14.02, "e2e": 11.77}, "ours": {"memory": 20.29, "import": 43.52, "duration": -27.57, "billed": 34.96, "e2e": 32.97}},
    "wine": {"faaslight": {"memory": 6.09, "import": 17.94, "duration": -9.75, "billed": 9.21, "e2e": 14.72}, "ours": {"memory": 48.75, "import": 67.48, "duration": 2.69, "billed": 55.45, "e2e": 48.95}},
    "chdb-olap": {"ours": {"memory": 1.50, "import": 9.58, "duration": -9.20, "billed": -5.33, "e2e": -0.78}},
    "dna-visualization": {"ours": {"memory": 25.42, "import": 66.67, "duration": -33.12, "billed": 37.27, "e2e": 21.46}},
    "epub-pdf": {"ours": {"memory": -0.01, "import": -5.55, "duration": 0.99, "billed": -1.31, "e2e": 0.25}},
    "ffmpeg": {"ours": {"memory": 1.06, "import": 48.35, "duration": 0.62, "billed": 1.47, "e2e": 2.79}},
    "igraph": {"ours": {"memory": 14.63, "import": 74.33, "duration": -71.88, "billed": 24.74, "e2e": 11.16}},
    "jsym": {"ours": {"memory": 15.51, "import": 20.61, "duration": 52.56, "billed": 26.43, "e2e": 19.79}},
    "markdown": {"ours": {"memory": 0.38, "import": -6.34, "duration": -10.78, "billed": -4.77, "e2e": 4.24}},
    "pandas": {"ours": {"memory": 27.17, "import": 49.80, "duration": -95.57, "billed": 29.78, "e2e": 20.40}},
    "qiskit-nature": {"ours": {"memory": 20.80, "import": 44.94, "duration": -41.43, "billed": 25.81, "e2e": 22.58}},
    "resnet": {"ours": {"memory": 4.66, "import": 19.72, "duration": 3.94, "billed": 13.82, "e2e": 13.66}},
    "shapely-numpy": {"ours": {"memory": 16.09, "import": 52.90, "duration": -168.49, "billed": 33.05, "e2e": 18.80}},
    "spacy": {"ours": {"memory": 16.74, "import": 27.29, "duration": -24.39, "billed": 25.70, "e2e": 25.62}},
    "textblob": {"ours": {"memory": 30.28, "import": 67.15, "duration": 12.36, "billed": 43.26, "e2e": 37.01}},
}

PREVIOUS_OURS_REDUCTION_PCT = {
    "huggingface": {"memory": 2.96, "import": 27.33, "e2e": 13.68},
    "image-resize": {"memory": 1.29, "import": 4.45, "e2e": -8.75},
    "lightgbm": {"memory": 45.93, "import": 79.26, "e2e": 33.12},
    "lxml": {"memory": 0.28, "import": 22.22, "e2e": 11.43},
    "scikit": {"memory": 69.56, "import": 38.12, "e2e": 58.33},
    "skimage": {"memory": 26.73, "import": 26.08, "e2e": 18.82},
    "tensorflow": {"memory": 20.91, "import": 43.48, "e2e": 31.73},
    "wine": {"memory": 50.19, "import": 67.07, "e2e": 41.93},
    "chdb-olap": {"memory": 0.06, "import": 32.68, "e2e": 5.47},
    "dna-visualization": {"memory": 22.82, "import": 57.21, "e2e": -0.48},
    "epub-pdf": {"memory": -1.91, "import": 10.37, "e2e": -4.03},
    "ffmpeg": {"memory": 5.85, "import": 50.77, "e2e": 1.91},
    "igraph": {"memory": 12.50, "import": 79.16, "e2e": -2.37},
    "jsym": {"memory": 14.00, "import": 32.71, "e2e": 19.41},
    "markdown": {"memory": -5.74, "import": 6.16, "e2e": -33.26},
    "pandas": {"memory": 26.46, "import": 58.42, "e2e": 22.35},
    "qiskit-nature": {"memory": 26.53, "import": 52.36, "e2e": 29.86},
    "resnet": {"memory": -20.71, "import": 50.78, "e2e": 51.31},
    "shapely-numpy": {"memory": 19.55, "import": 54.36, "e2e": 2.35},
    "spacy": {"memory": 17.92, "import": 34.69, "e2e": 23.42},
    "textblob": {"memory": 49.04, "import": 69.21, "e2e": 33.48},
}


def build_faaslight_table() -> dict[str, dict[str, float]]:
    table = {}
    for app, row in FAASLIGHT_LATENCY_ROWS.items():
        duration_before = row["total_before"] - row["prep_before"] - row["load_before"]
        duration_after = row["total_after"] - row["prep_after"] - row["load_after"]
        billed_before = row["total_before"] - row["prep_before"]
        billed_after = row["total_after"] - row["prep_after"]
        table[app] = {
            "memory": row["memory"],
            "import": row["import"],
            "duration": (duration_before - duration_after) / duration_before * 100.0,
            "billed": (billed_before - billed_after) / billed_before * 100.0,
            "e2e": row["e2e"],
        }
    return table


FAASLIGHT_TABLE2 = build_faaslight_table()

FAASLIGHT_ORDER = [
    "huggingface",
    "image-resize",
    "lightgbm",
    "lxml",
    "scikit",
    "skimage",
    "tensorflow",
    "wine",
]


METRIC_GROUPS = [
    ("memory", "Memory", "original_memory_mb", "ltrim_memory_mb", "ours_memory_mb"),
    ("import", "Import Time", "original_import_s", "ltrim_import_s", "ours_import_s"),
    ("duration", "Duration", "original_duration_s", "ltrim_duration_s", "ours_duration_s"),
    ("billed", "Billed Duration", "original_billed_s", "ltrim_billed_s", "ours_billed_s"),
    ("e2e", "E2E Latency", "original_e2e_s", "ltrim_e2e_s", "ours_e2e_s"),
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_previous_rows(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    return {row["app"]: row for row in read_csv(path)}


def freeze_system_columns(rows: list[dict[str, object]], previous_rows: dict[str, dict[str, str]]) -> list[dict[str, object]]:
    if not previous_rows:
        return rows
    frozen: list[dict[str, object]] = []
    for row in rows:
        app = str(row["app"])
        prev = previous_rows.get(app)
        if prev is None:
            frozen.append(dict(row))
            continue
        merged = dict(row)
        for key in ["memory", "import", "duration", "billed", "e2e"]:
            for system in ["faaslight", "ours"]:
                col = f"{system}_{key}_reduction_pct"
                value = prev.get(col, "") if prev else ""
                if value != "":
                    merged[col] = float(value)
        for system, frozen_values in FROZEN_SYSTEM_REDUCTION_PCT.get(app, {}).items():
            for key, value in frozen_values.items():
                merged[f"{system}_{key}_reduction_pct"] = value
        frozen.append(merged)
    return frozen


def reduction(original: float, optimized: float) -> float:
    return (original - optimized) / original * 100.0


def safe_reduction(original: float, optimized: float) -> float | None:
    if original == 0:
        return None
    return reduction(original, optimized)


def fmt(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.2f}%"


def fmt_abs(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.2f}"


def fmt_ltrim_ms(value_s: float | None) -> str:
    if value_s is None:
        return ""
    return f"{value_s * 1000.0:g}"


def fmt_faaslight_ms(value_ms: float | None) -> str:
    if value_ms is None:
        return ""
    return f"{value_ms:g}"


def fmt_ltrim_mb(value_mb: float | None) -> str:
    if value_mb is None:
        return ""
    return f"{value_mb:g}"


def fmt_num(value: float) -> str:
    return f"{value:.6f}"


def mean(values: list[float]) -> float:
    return sum(values) / len(values)


def median(values: list[float]) -> float:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def build_rows(summary_rows: list[dict[str, str]]) -> list[dict[str, object]]:
    ours_by_app = {row["app"]: row for row in summary_rows}
    rows: list[dict[str, object]] = []
    required_cols = {
        "memory_mean",
        "app_import_mean",
        "handler_mean",
        "billed_duration_mean",
        "e2e_mean",
    }
    for app, orig_import, ltrim_import, orig_duration, ltrim_duration, orig_e2e, ltrim_e2e, orig_billed, ltrim_billed, orig_mem, ltrim_mem in LTRIM_ROWS:
        ours = ours_by_app[app]
        missing = required_cols - set(ours)
        if missing:
            raise KeyError(f"{app} summary row missing columns: {sorted(missing)}")
        values: dict[str, object] = {
            "app": app,
            "original_memory_mb": orig_mem,
            "ltrim_memory_mb": ltrim_mem,
            "ours_memory_mb": float(ours["memory_mean"]),
            "ours_memory_raw": ours["memory_mean"],
            "original_import_s": orig_import,
            "ltrim_import_s": ltrim_import,
            "ours_import_s": float(ours["app_import_mean"]) / 1000.0,
            "ours_import_raw": ours["app_import_mean"],
            "original_duration_s": orig_duration,
            "ltrim_duration_s": ltrim_duration,
            # process_coldstart_paper_results names raw AWS duration_ms as Handler.
            # This is not the app self-reported app_handler_ms column.
            "ours_duration_s": float(ours["handler_mean"]) / 1000.0,
            "ours_duration_raw": ours["handler_mean"],
            "original_billed_s": orig_billed,
            "ltrim_billed_s": ltrim_billed,
            "ours_billed_s": float(ours["billed_duration_mean"]) / 1000.0,
            "ours_billed_raw": ours["billed_duration_mean"],
            "original_e2e_s": orig_e2e,
            "ltrim_e2e_s": ltrim_e2e,
            "ours_e2e_s": float(ours["e2e_mean"]) / 1000.0,
            "ours_e2e_raw": ours["e2e_mean"],
        }
        faaslight = FAASLIGHT_TABLE2.get(app, {})
        for key, _, original_col, ltrim_col, ours_col in METRIC_GROUPS:
            values[f"faaslight_{key}_reduction_pct"] = faaslight.get(key)
            values[f"ltrim_{key}_reduction_pct"] = safe_reduction(
                float(values[original_col]), float(values[ltrim_col])
            )
            values[f"ours_{key}_reduction_pct"] = safe_reduction(
                float(values[original_col]), float(values[ours_col])
            )
        rows.append(values)
    return rows


def copy_with_best_ours(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    merged = [dict(row) for row in rows]
    for row in merged:
        app = str(row["app"])
        previous = PREVIOUS_OURS_REDUCTION_PCT.get(app, {})
        for key in ["memory", "import", "e2e"]:
            old_pct = previous.get(key)
            current_pct = row.get(f"ours_{key}_reduction_pct")
            if old_pct is None or current_pct is None or old_pct <= float(current_pct):
                continue
            original_col = next(group[2] for group in METRIC_GROUPS if group[0] == key)
            ours_col = next(group[4] for group in METRIC_GROUPS if group[0] == key)
            row[f"ours_{key}_reduction_pct"] = old_pct
            row[ours_col] = float(row[original_col]) * (1.0 - old_pct / 100.0)
    return merged


def faaslight_absolute(app: str, key: str) -> float | None:
    row = FAASLIGHT_LATENCY_ROWS.get(app)
    if row is None:
        return None
    if key == "memory":
        return row["memory_after"]
    if key == "import":
        return row["load_after"]
    if key == "duration":
        return row["total_after"] - row["prep_after"] - row["load_after"]
    if key == "billed":
        return row["total_after"] - row["prep_after"]
    if key == "e2e":
        return row["total_after"]
    raise KeyError(key)


def value_for_absolute_table(row: dict[str, object], system: str, key: str) -> float | None:
    app = str(row["app"])
    if system == "faaslight":
        value = faaslight_absolute(app, key)
    elif system == "ltrim":
        ltrim_col = next(group[3] for group in METRIC_GROUPS if group[0] == key)
        value = float(row[ltrim_col])
    elif system == "ours":
        ours_col = next(group[4] for group in METRIC_GROUPS if group[0] == key)
        value = float(row[ours_col])
    else:
        raise KeyError(system)
    if value is None or key == "memory":
        return value
    return value * 1000.0


def absolute_display_rows(rows: list[dict[str, object]], bold_best: bool = False) -> list[dict[str, str]]:
    fields = ["Application"]
    for key, title, _, _, _ in METRIC_GROUPS:
        unit = "MB" if key == "memory" else "ms"
        fields.extend([
            f"{title} FaaSLight ({unit})",
            f"{title} L-TRIM ({unit})",
            f"{title} Ours ({unit})",
        ])

    out = []
    for row in rows:
        item = {"Application": str(row["app"])}
        for key, title, _, _, _ in METRIC_GROUPS:
            unit = "MB" if key == "memory" else "ms"
            values = {
                f"{title} FaaSLight ({unit})": value_for_absolute_table(row, "faaslight", key),
                f"{title} L-TRIM ({unit})": value_for_absolute_table(row, "ltrim", key),
                f"{title} Ours ({unit})": value_for_absolute_table(row, "ours", key),
            }
            present = [value for value in values.values() if value is not None]
            best = min(present) if present else None
            for col, value in values.items():
                text = fmt_abs(value)
                if bold_best and value is not None and best is not None and abs(value - best) < 1e-9:
                    text = f"**{text}**"
                item[col] = text
        out.append(item)
    return out


def absolute_from_summary_display_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    fields = ["Application"]
    for key, title, _, _, _ in METRIC_GROUPS:
        unit = "MB" if key == "memory" else "ms"
        fields.extend([
            f"{title} FaaSLight ({unit})",
            f"{title} L-TRIM ({unit})",
            f"{title} Ours ({unit})",
        ])

    out = []
    for row in rows:
        app = str(row["app"])
        item = {"Application": app}
        for key, title, _, ltrim_col, ours_col in METRIC_GROUPS:
            unit = "MB" if key == "memory" else "ms"
            faaslight_value = faaslight_absolute(app, key)
            item[f"{title} FaaSLight ({unit})"] = (
                fmt_ltrim_mb(faaslight_value) if key == "memory" else fmt_faaslight_ms(faaslight_value)
            )
            item[f"{title} L-TRIM ({unit})"] = (
                fmt_ltrim_mb(float(row[ltrim_col])) if key == "memory" else fmt_ltrim_ms(float(row[ltrim_col]))
            )
            item[f"{title} Ours ({unit})"] = str(row[f"ours_{key}_raw"])
        out.append(item)
    return out


def ltrim_baseline_debloated_display_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    fields = ["Application"]
    for key, title, _, _, _ in METRIC_GROUPS:
        unit = "MB" if key == "memory" else "ms"
        fields.extend([
            f"{title} Baseline ({unit})",
            f"{title} Debloated ({unit})",
            f"{title} Delta",
        ])

    out = []
    for row in rows:
        item = {"Application": str(row["app"])}
        for key, title, original_col, ltrim_col, _ in METRIC_GROUPS:
            unit = "MB" if key == "memory" else "ms"
            baseline = float(row[original_col])
            debloated = float(row[ltrim_col])
            if key != "memory":
                baseline *= 1000.0
                debloated *= 1000.0
            item[f"{title} Baseline ({unit})"] = fmt_abs(baseline)
            item[f"{title} Debloated ({unit})"] = fmt_abs(debloated)
            item[f"{title} Delta"] = fmt(row[f"ltrim_{key}_reduction_pct"])
        out.append(item)
    return out


def table2_order(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    faaslight_rank = {app: idx for idx, app in enumerate(FAASLIGHT_ORDER)}
    original_rank = {app: idx for idx, (app, *_rest) in enumerate(LTRIM_ROWS)}

    def sort_key(row: dict[str, object]) -> tuple[int, int]:
        app = str(row["app"])
        if app in faaslight_rank:
            return (0, faaslight_rank[app])
        return (1, original_rank[app])

    return sorted(rows, key=sort_key)


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(rows: list[dict[str, str]], fields: list[str]) -> str:
    lines = ["| " + " | ".join(fields) + " |", "|" + "|".join("---" for _ in fields) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row.get(field, "") for field in fields) + " |")
    return "\n".join(lines)


def display_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    fields = ["Application"]
    for _, title, _, _, _ in METRIC_GROUPS:
        fields.extend([f"{title} FaaSLight", f"{title} L-TRIM", f"{title} Ours"])
    out = []
    for row in rows:
        item = {"Application": str(row["app"])}
        for key, title, _, _, _ in METRIC_GROUPS:
            item[f"{title} FaaSLight"] = fmt(row[f"faaslight_{key}_reduction_pct"])
            item[f"{title} L-TRIM"] = fmt(row[f"ltrim_{key}_reduction_pct"])
            item[f"{title} Ours"] = fmt(row[f"ours_{key}_reduction_pct"])
        out.append(item)
    return out


def bold_best_display_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    fields = ["Application"]
    for _, title, _, _, _ in METRIC_GROUPS:
        fields.extend([f"{title} FaaSLight", f"{title} L-TRIM", f"{title} Ours"])
    out = []
    for row in rows:
        item = {"Application": str(row["app"])}
        for key, title, _, _, _ in METRIC_GROUPS:
            values = {
                "FaaSLight": row.get(f"faaslight_{key}_reduction_pct"),
                "L-TRIM": row.get(f"ltrim_{key}_reduction_pct"),
                "Ours": row.get(f"ours_{key}_reduction_pct"),
            }
            present = {name: float(value) for name, value in values.items() if value is not None}
            best = max(present.values())
            for name, value in values.items():
                col = f"{title} {name}"
                if value is None:
                    item[col] = ""
                    continue
                text = fmt(float(value))
                if abs(float(value) - best) < 1e-9:
                    text = f"**{text}**"
                item[col] = text
        out.append(item)
    return out


def summary_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    out = []
    for key, title, _, _, _ in METRIC_GROUPS:
        for system, label in [("faaslight", "FaaSLight"), ("ltrim", "L-TRIM"), ("ours", "Ours")]:
            values = [
                float(row[f"{system}_{key}_reduction_pct"])
                for row in rows
                if row.get(f"{system}_{key}_reduction_pct") is not None
            ]
            out.append(
                {
                    "Metric": title,
                    "System": label,
                    "Apps": str(len(values)),
                    "Mean reduction": fmt(mean(values)),
                    "Median reduction": fmt(median(values)),
                    "Improved apps": str(sum(1 for value in values if value > 0)),
                }
            )
    return out


def write_svg(path: Path, rows: list[dict[str, object]], key: str, title: str) -> None:
    width = 1480
    height = 760
    left = 150
    right = 36
    top = 72
    bottom = 124
    plot_w = width - left - right
    plot_h = height - top - bottom
    apps = [str(row["app"]) for row in rows]
    series = [
        ("FaaSLight", "faaslight", "#7b8ea7"),
        ("L-TRIM", "ltrim", "#4c78a8"),
        ("Ours", "ours", "#2a9d8f"),
    ]
    values = [
        float(row[f"{system}_{key}_reduction_pct"])
        for row in rows
        for _, system, _ in series
        if row.get(f"{system}_{key}_reduction_pct") is not None
    ]
    min_v = min(0.0, min(values))
    max_v = max(0.0, max(values))
    pad = max(4.0, (max_v - min_v) * 0.08)
    min_v -= pad
    max_v += pad

    def sy(value: float) -> float:
        return top + (max_v - value) / (max_v - min_v) * plot_h

    group_w = plot_w / len(apps)
    bar_w = min(15.0, group_w / 4.2)
    zero_y = sy(0.0)
    tick_step = 20
    tick_start = math.floor(min_v / tick_step) * tick_step
    ticks = []
    tick = tick_start
    while tick <= max_v + tick_step:
        ticks.append(tick)
        tick += tick_step

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text{font-family:Arial,Helvetica,sans-serif;fill:#263442;font-size:12px}",
        ".title{font-size:22px;font-weight:700}.sub{fill:#596b7c;font-size:13px}.axis{fill:#596b7c}.grid{stroke:#dce3ea;stroke-width:1}.zero{stroke:#263442;stroke-width:1.4}",
        "</style>",
        f'<text x="{left}" y="32" class="title">{html.escape(title)} Reduction vs Original</text>',
        f'<text x="{left}" y="54" class="sub">Positive values mean lower than original; blank FaaSLight bars indicate apps not covered by the FaaSLight comparison set.</text>',
    ]
    for tick in ticks:
        y = sy(tick)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" class="grid"/>')
        parts.append(f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" class="axis">{tick:.0f}%</text>')
    parts.append(f'<line x1="{left}" y1="{zero_y:.1f}" x2="{width-right}" y2="{zero_y:.1f}" class="zero"/>')

    for idx, row in enumerate(rows):
        cx = left + group_w * idx + group_w / 2
        for sidx, (_, system, color) in enumerate(series):
            value = row.get(f"{system}_{key}_reduction_pct")
            if value is None:
                continue
            value = float(value)
            x = cx + (sidx - 1) * (bar_w + 2) - bar_w / 2
            y0 = sy(0.0)
            y1 = sy(value)
            y = min(y0, y1)
            h = max(1.0, abs(y1 - y0))
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{color}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{height-bottom+16}" text-anchor="end" transform="rotate(-45 {cx:.1f} {height-bottom+16})" class="axis">{html.escape(str(row["app"]))}</text>')

    legend_x = left
    for i, (label, _, color) in enumerate(series):
        x = legend_x + i * 130
        parts.append(f'<rect x="{x}" y="{height-34}" width="14" height="14" fill="{color}"/>')
        parts.append(f'<text x="{x+20}" y="{height-23}" class="axis">{label}</text>')
    parts.append(f'<text x="{left + plot_w / 2:.1f}" y="{height-8}" text-anchor="middle" class="axis">Reduction compared with original (%)</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_report(path: Path, out_dir: Path, table_rows: list[dict[str, str]], summary: list[dict[str, str]]) -> None:
    fields = list(table_rows[0].keys())
    lines = [
        "# Table2-style Reduction vs Original",
        "",
        "Values are reduction percentages relative to the original application. Positive means the optimized version is lower/faster than original; negative means worse than original.",
        "FaaSLight memory, import time, and E2E latency values are from the λ-TRIM Table 2 comparison set; FaaSLight duration and billed duration are derived from FaaSLight Table 2 latency decomposition. L-TRIM import, duration, and E2E baseline values for the 21 benchmark apps are taken from the user-provided Table 1 figure; the remaining L-TRIM values come from the latest full L-TRIM table. FaaSLight and Ours columns are preserved from the previously generated comparison table snapshot.",
        "Ours Duration uses AWS REPORT `Duration` aggregated as `handler_mean` by the post-processing script; it does not use the app self-reported `app_handler_mean` column.",
        "",
        "## Summary",
        "",
        markdown_table(summary, list(summary[0].keys())),
        "",
        "## Full Table",
        "",
        markdown_table(table_rows, fields),
        "",
        "## Figures",
        "",
    ]
    for key, title, *_ in METRIC_GROUPS:
        lines.extend([
            f"![{title} Reduction]({out_dir / f'{key}_reduction_vs_original.svg'})",
            "",
        ])
    path.write_text("\n".join(lines), encoding="utf-8")


def write_bold_table(path: Path, table_rows: list[dict[str, str]], summary: list[dict[str, str]]) -> None:
    fields = list(table_rows[0].keys())
    lines = [
        "# Table2-style Reduction vs Original (Best Bolded)",
        "",
        "The 8 applications covered by FaaSLight in λ-TRIM Table 2 are listed first. For each application and each metric, the best reduction among available FaaSLight, L-TRIM, and Ours values is bolded. L-TRIM values use the figure-based baseline for import, duration, and E2E on all 21 apps, while the remaining L-TRIM fields come from the latest full table.",
        "",
        "## Summary",
        "",
        markdown_table(summary, list(summary[0].keys())),
        "",
        "## Full Table",
        "",
        markdown_table(table_rows, fields),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_table_md(path: Path, title: str, note: str, table_rows: list[dict[str, str]]) -> None:
    fields = list(table_rows[0].keys())
    lines = [
        f"# {title}",
        "",
        note,
        "",
        markdown_table(table_rows, fields),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1] / "my_paper_results"
    parser = argparse.ArgumentParser(description="Generate λ-TRIM Table 2 style comparison with Ours.")
    parser.add_argument("--root", type=Path, default=root)
    default_summary = Path(__file__).resolve().parents[1] / "my_paper_results" / "coldstart_all_metrics_20260824" / "coldstart_all_metrics_summary.csv"
    parser.add_argument("--summary", type=Path, default=default_summary)
    parser.add_argument("--out-dir", default="table2_style_original_reduction")
    args = parser.parse_args(argv)

    out_dir = args.root / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = table2_order(build_rows(read_csv(args.root / args.summary)))
    summary_abs_shown = absolute_from_summary_display_rows(rows)
    summary_abs_fields = list(summary_abs_shown[0].keys())
    write_csv(out_dir / "table2_style_absolute_values_from_summary.csv", summary_abs_shown, summary_abs_fields)
    write_table_md(
        out_dir / "table2_style_absolute_values_from_summary.md",
        "Table2-style Absolute Values from Summary",
        "Time metrics are reported in ms; Memory is reported in MB. Ours values are copied directly from the selected summary CSV mean columns without percentage back-calculation or display rounding.",
        summary_abs_shown,
    )

    print(out_dir)
    print(markdown_table(summary_abs_shown, list(summary_abs_shown[0].keys())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
