# P99 comparison tables

This directory contains P99 comparison tables for the 21 applications, in the requested order.

## Files

- `p99_ours_vs_baseline_wide.csv/.md`: Ours baseline versus Ours debloated.
- `p99_ours_vs_ltrim_wide.csv/.md`: λ-TRIM baseline/debloated versus Ours baseline/debloated.
- `p99_ours_vs_faaslight_wide.csv/.md`: FaaSLight comparison layout plus Ours values.

## Data sources and units

- Ours: `/home/jiangt/Agent-Slicer/auto_dep_trimmer/my_paper_results/coldstart_all_metrics_20260824/coldstart_all_metrics_summary.csv`.
- Ours baseline: `/home/jiangt/Agent-Slicer/auto_dep_trimmer/my_paper_results/baseline/baseline_pure_summary.csv`.
- λ-TRIM raw data: `/home/jiangt/lambda-trim-artifact/experiments/debloat/paper_results`.
- Memory is reported in MB. Import Time, Handler Duration, Billed Duration, and E2E Latency are reported in ms.
- λ-TRIM Import Time and E2E Latency are multiplied by 1000 to convert seconds to milliseconds.

## Filtering and formulas

λ-TRIM baseline and debloated samples reproduce the Fig.8 rule: compute the population z-score on `e2e_latency` and keep only samples with `abs(z) < 3`. P99 is then computed on the kept samples using linear percentile interpolation.

For each method, P99 improvement is:

`(Baseline P99 - Debloated P99) / Baseline P99 * 100%`

The λ-TRIM comparison additionally reports:

`(λ-TRIM Debloated P99 - Ours Debloated P99) / λ-TRIM Debloated P99 * 100%`

Positive values mean that the Ours P99 is lower.

## FaaSLight limitation

FaaSLight P99 fields are `N/A`. The paper reports aggregate means from repeated measurements, but does not provide per-run raw samples. Therefore, its P99 cannot be scientifically reconstructed, and published means are not substituted for P99.

## Sample counts after filtering

| Application | λ-TRIM baseline raw | λ-TRIM baseline kept | λ-TRIM debloated raw | λ-TRIM debloated kept | Ours kept |
|---|---:|---:|---:|---:|---:|
| huggingface | 100 | 99 | 100 | 96 | 100 |
| image-resize | 88 | 86 | 100 | 98 | 97 |
| lightgbm | 82 | 81 | 87 | 86 | 98 |
| lxml | 88 | 87 | 82 | 80 | 98 |
| scikit | 85 | 84 | 100 | 99 | 99 |
| skimage | 100 | 98 | 100 | 99 | 99 |
| tensorflow | 85 | 84 | 82 | 81 | 99 |
| wine | 81 | 80 | 82 | 81 | 98 |
| chdb-olap | 82 | 80 | 100 | 98 | 99 |
| dna-visualization | 84 | 83 | 86 | 85 | 99 |
| epub-pdf | 86 | 85 | 83 | 82 | 99 |
| ffmpeg | 87 | 85 | 81 | 79 | 99 |
| igraph | 84 | 82 | 85 | 84 | 99 |
| jsym | 100 | 99 | 100 | 98 | 98 |
| markdown | 73 | 72 | 89 | 87 | 99 |
| pandas | 100 | 97 | 100 | 98 | 99 |
| qiskit-nature | 90 | 89 | 100 | 99 | 98 |
| resnet | 20 | 19 | 100 | 99 | 99 |
| shapely-numpy | 86 | 85 | 100 | 99 | 98 |
| spacy | 80 | 79 | 87 | 86 | 99 |
| textblob | 89 | 88 | 89 | 88 | 99 |
