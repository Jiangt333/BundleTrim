#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import process_coldstart_paper_results


FUNCTION_NAMES = [
    "chdb-olap-trimmed-20260820-142419",
    "dna-visualization-no-libfilter-20260723-232549",
    "epub-pdf-trimmed-20260729-113455",
    "ffmpeg-no-libfilter-20260724-010242",
    "huggingface-trimmed-20260729-125016",
    "igraph-no-libfilter-20260724-092115",
    "image-resize-trimmed-20260729-211405",
    "jsym-no-libfilter-20260724-101329",
    "lightgbm-no-libfilter-20260724-105526",
    "lxml-no-libfilter-20260724-114332",
    "markdown-no-libfilter-20260724-120048",
    "pandas-no-libfilter-20260724-121341",
    "qiskit-nature-trimmed-20260729-215107",
    "resnet-no-libfilter-fix-20260726-161019",
    "scikit-trimmed-20260729-231751",
    "shapely-numpy-no-libfilter-20260724-205404",
    "skimage-trimmed-20260814-030244",
    "spacy-no-libfilter-20260724-214433",
    "tensorflow-trimmed-20260810-113101",
    "textblob-trimmed-20260730-014927",
    "wine-no-libfilter-fix-20260725-095908-noproxy2",
]


def app_name_from_function(function_name: str) -> str:
    for marker in ("-no-libfilter-fix-", "-no-libfilter-", "-trimmed-", "-baseline-"):
        if marker in function_name:
            return function_name.split(marker, 1)[0]
    return function_name


def latest_file(directory: Path, pattern: str, before: set[Path]) -> Path | None:
    candidates = [path for path in directory.glob(pattern) if path not in before]
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def count_rows(path: Path | None) -> int:
    if path is None or not path.exists():
        return 0
    with path.open("r", encoding="utf-8", newline="") as f:
        return sum(1 for _ in csv.DictReader(f))


def write_manifest(path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "app",
        "function_name",
        "status",
        "returncode",
        "raw_samples",
        "raw_csv",
        "log_path",
        "error",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_one(function_name: str, args, repo_root: Path, logs_dir: Path, raw_dir: Path) -> dict[str, str]:
    app = app_name_from_function(function_name)
    print(f"\n[RUN] {app}: {function_name}", flush=True)
    before_logs = set(logs_dir.glob(f"{function_name}_*.log"))
    before_csvs = set(logs_dir.glob(f"{function_name}_*.csv"))
    cmd = [
        sys.executable,
        str(repo_root / "scripts" / "docker_coldstart_bench.py"),
        function_name,
        "-n",
        str(args.iterations),
        "--region",
        args.region,
        "--output-dir",
        str(logs_dir),
    ]
    driver_log = logs_dir / f"{app}_driver.log"
    completed = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True)
    driver_log.write_text(
        "COMMAND: " + " ".join(cmd) + "\n\n"
        + "STDOUT:\n" + completed.stdout + "\n\n"
        + "STDERR:\n" + completed.stderr,
        encoding="utf-8",
    )
    log_path = latest_file(logs_dir, f"{function_name}_*.log", before_logs)
    generated_csv = latest_file(logs_dir, f"{function_name}_*.csv", before_csvs)
    raw_csv = raw_dir / f"{app}-debloat.csv"
    status = "success" if completed.returncode == 0 and generated_csv is not None else "failed"
    error = ""
    if generated_csv is not None:
        shutil.copy2(generated_csv, raw_csv)
    else:
        error = "benchmark did not produce raw csv"
    if completed.returncode != 0:
        error = (error + "; " if error else "") + f"benchmark returncode {completed.returncode}"

    return {
        "app": app,
        "function_name": function_name,
        "status": status,
        "returncode": str(completed.returncode),
        "raw_samples": str(count_rows(raw_csv if raw_csv.exists() else None)),
        "raw_csv": str(raw_csv) if raw_csv.exists() else "",
        "log_path": str(log_path) if log_path else "",
        "error": error,
    }


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[1]
    default_results_root = repo_root / "my_paper_results"
    default_date = datetime.now().strftime("%Y%m%d")
    parser = argparse.ArgumentParser(description="Run all cold-start benchmarks with full metric CSV output.")
    parser.add_argument("--results-root", type=Path, default=default_results_root)
    parser.add_argument("--date-suffix", default=default_date)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--z-threshold", type=float, default=3.0)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args(argv)

    out_root = args.results_root / f"coldstart_all_metrics_{args.date_suffix}"
    logs_dir = out_root / "logs"
    raw_dir = out_root / "raw"
    pure_dir = out_root / "pure"
    logs_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    pure_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows: list[dict[str, str]] = []

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as executor:
        futures = {
            executor.submit(run_one, function_name, args, repo_root, logs_dir, raw_dir): function_name
            for function_name in FUNCTION_NAMES
        }
        for future in as_completed(futures):
            row = future.result()
            manifest_rows.append(row)
            manifest_rows.sort(key=lambda r: FUNCTION_NAMES.index(r["function_name"]))
            print(
                f"[DONE] {row['app']}: {row['status']} "
                f"samples={row['raw_samples']} returncode={row['returncode']}",
                flush=True,
            )
            write_manifest(out_root / "run_manifest.csv", manifest_rows)

    process_coldstart_paper_results.main(
        [
            "--root",
            str(out_root),
            "--input-dir",
            "raw",
            "--output-dir",
            "pure",
            "--summary",
            "coldstart_all_metrics_summary.csv",
            "--z-threshold",
            str(args.z_threshold),
        ]
    )
    write_manifest(out_root / "run_manifest.csv", manifest_rows)
    return 0 if all(row["status"] == "success" for row in manifest_rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
