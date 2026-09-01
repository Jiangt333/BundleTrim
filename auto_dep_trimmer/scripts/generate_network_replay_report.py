#!/usr/bin/env python3
from __future__ import annotations

import csv
import html
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT_ROOT = ROOT / "my_paper_results"
OUT = RESULT_ROOT / "network_replay_coldstart_20260825"
SUMMARY_CSV = RESULT_ROOT / "debloated_pure_summary.csv"
LATEST_TABLE = RESULT_ROOT / "coldstart_all_metrics_20260824" / "table2_style_all_metrics_latest" / "table2_style_reduction_vs_original.csv"

APPS = ["huggingface", "image-resize", "lxml", "skimage", "dna-visualization", "igraph", "markdown", "spacy"]
REPLAY_RAW = {
    "lxml": RESULT_ROOT / "lxml_replay_coldstart" / "lxml_replay_coldstart_raw.csv",
    "skimage": OUT / "skimage" / "skimage-trimmed-20260814-030244-replay-20260825-151001_20260825_152706.csv",
    "image-resize": OUT / "image-resize" / "image-resize-trimmed-20260729-211405-replay-20260825-165833_20260825_171501.csv",
}
EXTERNAL_IO = {
    "huggingface": "none in handler; local model inference",
    "image-resize": "S3 GetObject: s3://serverless-torch-xl/happyFace.jpg",
    "lxml": "HTTP GET https://github.com/spyrospav",
    "skimage": "HTTP GET raw.githubusercontent.com hopper.png",
    "dna-visualization": "none in handler; local files gene1/gene2",
    "igraph": "none in handler; CPU graph operation",
    "markdown": "none in handler; embedded base64 markdown",
    "spacy": "none in handler; local en_core_web_sm model",
}

LTRIM = {
    # original/debloated values, seconds except memory MB.
    "dna-visualization": {"orig_import": 0.18, "ltrim_import": 0.10, "orig_duration": 0.02, "ltrim_duration": 0.03, "orig_e2e": 0.72, "ltrim_e2e": 0.63, "orig_billed": 0.37, "ltrim_billed": 0.26, "orig_memory": 57.01, "ltrim_memory": 44.44},
    "huggingface": {"orig_import": 3.17, "ltrim_import": 2.94, "orig_duration": 0.52, "ltrim_duration": 0.56, "orig_e2e": 6.07, "ltrim_e2e": 5.83, "orig_billed": 5.73, "ltrim_billed": 5.49, "orig_memory": 823.94, "ltrim_memory": 808.18},
    "igraph": {"orig_import": 0.09, "ltrim_import": 0.05, "orig_duration": 0.01, "ltrim_duration": 0.01, "orig_e2e": 0.59, "ltrim_e2e": 0.56, "orig_billed": 0.26, "ltrim_billed": 0.21, "orig_memory": 40.00, "ltrim_memory": 36.83},
    "image-resize": {"orig_import": 0.38, "ltrim_import": 0.40, "orig_duration": 0.31, "ltrim_duration": 0.32, "orig_e2e": 1.20, "ltrim_e2e": 1.25, "orig_billed": 0.85, "ltrim_billed": 0.89, "orig_memory": 95.23, "ltrim_memory": 95.83},
    "lxml": {"orig_import": 0.25, "ltrim_import": 0.23, "orig_duration": 0.39, "ltrim_duration": 0.18, "orig_e2e": 1.12, "ltrim_e2e": 0.89, "orig_billed": 0.79, "ltrim_billed": 0.56, "orig_memory": 58.01, "ltrim_memory": 57.89},
    "markdown": {"orig_import": 0.04, "ltrim_import": 0.04, "orig_duration": 0.03, "ltrim_duration": 0.03, "orig_e2e": 0.55, "ltrim_e2e": 0.55, "orig_billed": 0.21, "ltrim_billed": 0.21, "orig_memory": 32.25, "ltrim_memory": 32.64},
    "skimage": {"orig_import": 0.97, "ltrim_import": 0.57, "orig_duration": 0.34, "ltrim_duration": 0.10, "orig_e2e": 1.84, "ltrim_e2e": 1.22, "orig_billed": 1.49, "ltrim_billed": 0.83, "orig_memory": 173.00, "ltrim_memory": 100.25},
    "spacy": {"orig_import": 2.07, "ltrim_import": 1.39, "orig_duration": 0.02, "ltrim_duration": 0.02, "orig_e2e": 2.63, "ltrim_e2e": 1.93, "orig_billed": 2.27, "ltrim_billed": 1.58, "orig_memory": 202.00, "ltrim_memory": 161.23},
}

FAASLIGHT = {
    # Reductions from the current Table2-style comparison table.
    "huggingface": {"memory": 16.06, "import": 21.07, "duration": 11.60, "billed": 20.39, "e2e": 17.69},
    "image-resize": {"memory": 3.23, "import": 7.77, "duration": 12.91, "billed": 11.40, "e2e": 11.10},
    "lxml": {"memory": 3.23, "import": 10.84, "duration": 12.81, "billed": 12.13, "e2e": 6.63},
    "skimage": {"memory": 42.98, "import": 69.27, "duration": -107.41, "billed": 59.30, "e2e": 42.05},
}

PREVIOUS_BILLED_REDUCTION = {
    # From the latest all-metric table supplied for Ours before replay.
    "huggingface": 14.65,
    "image-resize": 1.68,
    "lxml": 27.08,
    "skimage": 29.45,
    "dna-visualization": 34.91,
    "igraph": 33.90,
    "markdown": -2.26,
    "spacy": 30.99,
}

PREVIOUS_REDUCTION = {
    # Authoritative Ours-before values from the user's latest pasted table.
    "huggingface": {"memory": 2.96, "import": 27.33, "duration": -4.17, "billed": 14.65, "e2e": 13.68},
    "image-resize": {"memory": 1.29, "import": 4.45, "duration": 2.97, "billed": 1.68, "e2e": -7.19},
    "lxml": {"memory": 0.28, "import": 22.22, "duration": 39.97, "billed": 27.08, "e2e": 11.43},
    "skimage": {"memory": 26.74, "import": 26.08, "duration": 61.12, "billed": 29.45, "e2e": 18.82},
    "dna-visualization": {"memory": 22.82, "import": 58.12, "duration": -17.90, "billed": 34.91, "e2e": 5.49},
    "igraph": {"memory": 12.50, "import": 79.16, "duration": 44.81, "billed": 33.90, "e2e": -2.37},
    "markdown": {"memory": -5.58, "import": 6.16, "duration": 9.30, "billed": -2.26, "e2e": -30.86},
    "spacy": {"memory": 17.98, "import": 34.69, "duration": 14.80, "billed": 30.99, "e2e": 23.55},
}

METRICS = [
    ("memory", "Memory", "memory", "memory_mb"),
    ("import", "Import Time", "import", "app_import_ms"),
    ("duration", "Duration", "duration", "duration_ms"),
    ("billed", "Billed Duration", "billed", "billed_duration_ms"),
    ("e2e", "E2E Latency", "e2e", "e2e_ms"),
]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def mean(vals: list[float]) -> float:
    return sum(vals) / len(vals)


def stats_from_raw(path: Path) -> dict[str, float | int | str]:
    rows = read_rows(path)
    out: dict[str, float | int | str] = {"samples": len(rows)}
    for _key, _title, _base, raw_col in METRICS:
        vals = [float(r[raw_col]) for r in rows if r.get(raw_col)]
        out[raw_col] = mean(vals) if vals else math.nan
    hits = [float(r["http_replay_hits"]) for r in rows if r.get("http_replay_hits")]
    out["replay_hits"] = int(sum(hits)) if hits else 0
    out["function_name"] = rows[0].get("function_name", "") if rows else ""
    return out


def red(original: float, optimized: float) -> float | None:
    if original == 0:
        return None
    return (original - optimized) / original * 100.0


def fmt_pct(v: float | None) -> str:
    return "" if v is None or math.isnan(v) else f"{v:.2f}%"


def fmt_num(v: float | int | str | None) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, int):
        return str(v)
    if math.isnan(v):
        return ""
    return f"{v:.3f}"


def previous_ours() -> dict[str, dict[str, float]]:
    out = {}
    for app in APPS:
        base = LTRIM[app]
        prev = PREVIOUS_REDUCTION[app]
        out[app] = {
            "memory_mb": float(base["orig_memory"]) * (1.0 - prev["memory"] / 100.0),
            "app_import_ms": float(base["orig_import"]) * (1.0 - prev["import"] / 100.0) * 1000.0,
            "duration_ms": float(base["orig_duration"]) * (1.0 - prev["duration"] / 100.0) * 1000.0,
            "billed_duration_ms": float(base["orig_billed"]) * (1.0 - prev["billed"] / 100.0) * 1000.0,
            "e2e_ms": float(base["orig_e2e"]) * (1.0 - prev["e2e"] / 100.0) * 1000.0,
            "samples": 0,
        }
    return out


def value_seconds(app: str, raw_col: str, source: dict[str, float]) -> float:
    if raw_col == "memory_mb":
        return source[raw_col]
    return source[raw_col] / 1000.0


def build_tables() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    prev = previous_ours()
    replay = {app: stats_from_raw(path) for app, path in REPLAY_RAW.items()}

    reduction_rows = []
    means_rows = []
    for app in APPS:
        base = LTRIM[app]
        rr = replay.get(app)
        means = {
            "Application": app,
            "External I/O": EXTERNAL_IO[app],
            "Replay Profile": "yes" if rr else "N/A",
            "Replay Samples": fmt_num(rr.get("samples") if rr else None),
            "Replay Hits": fmt_num(rr.get("replay_hits") if rr else None),
        }
        redrow = {"Application": app, "External I/O": EXTERNAL_IO[app]}
        for key, title, base_key, raw_col in METRICS:
            original = float(base[f"orig_{base_key}"])
            ltrim_value = float(base[f"ltrim_{base_key}"])
            prev_value = value_seconds(app, raw_col, prev[app])
            replay_value = value_seconds(app, raw_col, rr) if rr else None

            means[f"{title} L-TRIM"] = fmt_num(ltrim_value)
            means[f"{title} Ours Before"] = fmt_num(prev_value)
            means[f"{title} Ours Replay"] = fmt_num(replay_value)
            if replay_value is not None:
                means[f"{title} Replay Delta vs Before"] = fmt_pct(red(prev_value, replay_value))
            else:
                means[f"{title} Replay Delta vs Before"] = ""

            redrow[f"{title} FaaSLight"] = fmt_pct(FAASLIGHT.get(app, {}).get(key))
            redrow[f"{title} L-TRIM"] = fmt_pct(red(original, ltrim_value))
            redrow[f"{title} Ours Before"] = fmt_pct(PREVIOUS_REDUCTION[app][key])
            redrow[f"{title} Ours Replay"] = fmt_pct(red(original, replay_value)) if replay_value is not None else ""
        means_rows.append(means)
        reduction_rows.append(redrow)
    return reduction_rows, means_rows


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fields = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def md_table(rows: list[dict[str, str]]) -> str:
    fields = list(rows[0])
    lines = ["| " + " | ".join(fields) + " |", "|" + "|".join("---" for _ in fields) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row.get(f, "") for f in fields) + " |")
    return "\n".join(lines)


def numeric_pct(text: str) -> float | None:
    if not text:
        return None
    return float(text.rstrip("%"))


def svg_for_metric(rows: list[dict[str, str]], title: str, field_prefix: str, path: Path) -> None:
    series = ["FaaSLight", "L-TRIM", "Ours Before", "Ours Replay"]
    colors = ["#4c78a8", "#f58518", "#54a24b", "#e45756"]
    apps = [r["Application"] for r in rows]
    vals = [[numeric_pct(r.get(f"{field_prefix} {s}", "")) for s in series] for r in rows]
    present = [v for row in vals for v in row if v is not None]
    lo = min(-35.0, min(present) - 8)
    hi = max(85.0, max(present) + 8)
    width = 1320
    height = 120 + len(apps) * 46
    left = 190
    right = 40
    plot_w = width - left - right
    zero_x = left + (0 - lo) / (hi - lo) * plot_w

    def x(v: float) -> float:
        return left + (v - lo) / (hi - lo) * plot_w

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{left}" y="34" font-family="Arial" font-size="22" font-weight="700">{html.escape(title)} reduction vs original (%)</text>',
        f'<line x1="{zero_x:.1f}" y1="64" x2="{zero_x:.1f}" y2="{height-35}" stroke="#333" stroke-width="1"/>',
    ]
    for tick in range(int(math.ceil(lo / 20) * 20), int(hi) + 1, 20):
        tx = x(tick)
        parts.append(f'<line x1="{tx:.1f}" y1="58" x2="{tx:.1f}" y2="{height-35}" stroke="#e6e6e6" stroke-width="1"/>')
        parts.append(f'<text x="{tx:.1f}" y="{height-12}" font-family="Arial" font-size="12" text-anchor="middle" fill="#555">{tick}</text>')
    for i, (name, color) in enumerate(zip(series, colors)):
        lx = left + i * 150
        parts.append(f'<rect x="{lx}" y="45" width="13" height="13" fill="{color}"/>')
        parts.append(f'<text x="{lx+19}" y="56" font-family="Arial" font-size="13" fill="#333">{html.escape(name)}</text>')
    for row_i, app in enumerate(apps):
        y0 = 84 + row_i * 46
        parts.append(f'<text x="12" y="{y0+21}" font-family="Arial" font-size="13" fill="#222">{html.escape(app)}</text>')
        parts.append(f'<line x1="{left}" y1="{y0+37}" x2="{width-right}" y2="{y0+37}" stroke="#f0f0f0"/>')
        for s_i, v in enumerate(vals[row_i]):
            if v is None:
                continue
            y = y0 + s_i * 9
            x0 = zero_x if v >= 0 else x(v)
            w = abs(x(v) - zero_x)
            parts.append(f'<rect x="{x0:.1f}" y="{y}" width="{w:.1f}" height="7" fill="{colors[s_i]}"/>')
            label_x = x(v) + (4 if v >= 0 else -4)
            anchor = "start" if v >= 0 else "end"
            parts.append(f'<text x="{label_x:.1f}" y="{y+7}" font-family="Arial" font-size="10" text-anchor="{anchor}" fill="#333">{v:.1f}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    reductions, means = build_tables()
    write_csv(OUT / "network_replay_table2_style_reduction.csv", reductions)
    write_csv(OUT / "network_replay_metric_means.csv", means)

    report = [
        "# Network Replay Cold-start Analysis",
        "",
        "## Replay Validity",
        "",
        "lxml, skimage, and image-resize each have 100% replay hits in valid cold-start samples. The other five target apps have no handler-stage external network/S3 request in their current lambda.py, so replay is not applicable.",
        "",
        "## Reduction Table",
        "",
        md_table(reductions),
        "",
        "## Mean Metrics",
        "",
        md_table(means),
        "",
    ]
    (OUT / "network_replay_analysis.md").write_text("\n".join(report), encoding="utf-8")
    for field_prefix in ["Memory", "Import Time", "Duration", "Billed Duration", "E2E Latency"]:
        svg_for_metric(reductions, field_prefix, field_prefix, OUT / f"{field_prefix.lower().replace(' ', '_')}_replay_reduction.svg")


if __name__ == "__main__":
    main()
