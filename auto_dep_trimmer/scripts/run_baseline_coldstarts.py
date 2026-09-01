#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
import sys
import time
from pathlib import Path


APPS = [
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


def _row_count(path: Path) -> int:
    with path.open("r", encoding="utf-8", newline="") as f:
        return sum(1 for _ in csv.DictReader(f))


def _latest_csv(result_dir: Path) -> Path:
    candidates = sorted(result_dir.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise FileNotFoundError(f"no cold-start raw CSV found under {result_dir}")
    return candidates[0]


def _docker_cmd(args: list[str], sudo: bool) -> list[str]:
    if sudo:
        return ["sudo", *args]
    return args


def cleanup_local_baseline_images(app: str, sudo: bool) -> None:
    repo = f"{app}-baseline".lower()
    list_cmd = _docker_cmd(
        ["docker", "images", repo, "--format", "{{.Repository}}:{{.Tag}}"],
        sudo,
    )
    result = subprocess.run(list_cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        print(f"[BASELINE][WARN] failed to list local Docker images for {repo}: {result.stderr.strip()}")
        return
    tags = [line.strip() for line in result.stdout.splitlines() if line.strip() and not line.endswith(":<none>")]
    if not tags:
        return
    rm_cmd = _docker_cmd(["docker", "rmi", "-f", *tags], sudo)
    rm_result = subprocess.run(rm_cmd, check=False, text=True, capture_output=True)
    if rm_result.returncode == 0:
        print(f"[BASELINE] removed local baseline image tags for {app}: {', '.join(tags)}")
    else:
        print(f"[BASELINE][WARN] failed to remove local Docker images for {app}: {rm_result.stderr.strip()}")


def deploy_and_collect(app: str, args, repo_root: Path, benchmark_root: Path, paper_root: Path) -> dict[str, str]:
    deploy_script = repo_root / "auto_dep_trimmer" / "scripts" / "docker_deploy.py"
    app_dir = benchmark_root / app
    result_dir = benchmark_root / f"{app}-baseline-{args.batch_id}"
    raw_dir = paper_root / "baseline"
    raw_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(deploy_script),
        app,
        "--skip-trim",
        "--suffix",
        "baseline",
        "--coldstart-iterations",
        str(args.iterations),
        "--output-dir",
        str(result_dir),
        "--coldstart-output-dir",
        str(result_dir),
        "--skip-local-copy",
        "--region",
        args.region,
    ]
    if args.no_cache:
        cmd.append("--no-cache")
    if args.sudo:
        cmd.append("--sudo")
    if args.http_replay_profile:
        cmd.extend(["--http-replay-profile", args.http_replay_profile])

    print(f"\n==== BASELINE {app} ====")
    print(" ".join(cmd), flush=True)
    try:
        subprocess.run(cmd, check=True)
    finally:
        cleanup_local_baseline_images(app, args.sudo)

    src_csv = _latest_csv(result_dir)
    rows = _row_count(src_csv)
    if rows != args.iterations:
        raise RuntimeError(f"{app}: expected {args.iterations} raw samples in {src_csv}, got {rows}")
    dst_csv = raw_dir / f"{app}.csv"
    shutil.copy2(src_csv, dst_csv)
    print(f"[BASELINE] copied raw CSV: {src_csv} -> {dst_csv}")
    return {
        "app": app,
        "result_dir": str(result_dir),
        "source_csv": str(src_csv),
        "raw_csv": str(dst_csv),
        "raw_samples": str(rows),
    }


def write_manifest(rows: list[dict[str, str]], path: Path) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_postprocess(repo_root: Path, paper_root: Path) -> None:
    script = repo_root / "auto_dep_trimmer" / "scripts" / "process_coldstart_paper_results.py"
    raw_cmd = [
        sys.executable,
        str(script),
        "--root",
        str(paper_root),
        "--input-dir",
        "baseline",
        "--input-pattern",
        "*.csv",
        "--input-suffix",
        ".csv",
        "--output-dir",
        "baseline-pure",
        "--output-suffix=-pure",
        "--summary",
        "baseline_summary.csv",
        "--no-filter",
        "--no-output",
    ]
    pure_cmd = [
        sys.executable,
        str(script),
        "--root",
        str(paper_root),
        "--input-dir",
        "baseline",
        "--input-pattern",
        "*.csv",
        "--input-suffix",
        ".csv",
        "--output-dir",
        "baseline-pure",
        "--output-suffix=-pure",
        "--summary",
        "baseline_pure_summary.csv",
    ]
    subprocess.run(raw_cmd, check=True)
    subprocess.run(pure_cmd, check=True)


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    benchmark_root = repo_root / "auto_dep_trimmer_benchmark"
    paper_root = repo_root / "auto_dep_trimmer" / "my_paper_results"

    parser = argparse.ArgumentParser(description="Deploy original benchmark apps and collect baseline cold-start CSVs.")
    parser.add_argument("--apps", nargs="*", default=APPS)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--batch-id", default=time.strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--sudo", action="store_true")
    parser.add_argument("--http-replay-profile", default=None)
    args = parser.parse_args(argv)

    rows = []
    for app in args.apps:
        rows.append(deploy_and_collect(app, args, repo_root, benchmark_root, paper_root))
        write_manifest(rows, paper_root / "baseline_manifest.csv")

    run_postprocess(repo_root, paper_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
