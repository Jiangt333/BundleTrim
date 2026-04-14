# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agent-Slicer (package name `auto_dep_trimmer`) is a research tool for **debloating Python dependencies in AWS Lambda functions**. It reduces cold-start latency and deployment size by combining dynamic tracing (coverage), static analysis (AST), Hierarchical Delta Debugging (HDD), and optional LLM-driven test generation. It is benchmarked against lambda-TRIM and FaaSLight.

The companion directory `/home/jiangt/lambda-trim-artifact` is the ASPLOS'25 artifact for lambda-TRIM, used as a baseline for comparison.

## Commands

```bash
# Run the trimmer on a lambda project
cd auto_dep_trimmer
python main.py --target-dir /path/to/lambda_project

# With LLM-generated tests
python main.py --target-dir /path/to/lambda_project --with-llm

# With two-phase contract flow (human-in-the-loop)
python main.py --target-dir /path/to/lambda_project --with-llm-contract

# Run tests
pytest   # pytest.ini sets pythonpath=. and testpaths=tests

# Deploy via Docker image (trim inside Docker, copy trimmed code back to local)
python scripts/docker_deploy.py pandas_20260410_aws
python scripts/docker_deploy.py pandas_20260410_aws --skip-trim  # baseline
python scripts/docker_deploy.py pandas_20260410_aws --with-llm   # LLM-assisted

# Deploy via zip (legacy, 250MB limit)
bash deploy.sh /path/to/trimmed_dir function_name

# Measure cold-start (Docker-deployed functions)
python scripts/docker_coldstart_bench.py pandas_20260410_aws -n 100
python scripts/docker_coldstart_bench.py pandas_20260410_aws --warm  # warm starts

# Measure cold-start (zip-deployed functions, legacy)
python scripts/force_cold_start_and_invoke.py <function_name> <data.json>

# Run benchmarks
python scripts/benchmark_runner.py
```

## Architecture

The source lives in `auto_dep_trimmer/`. The pipeline runs in stages, each using an **oracle** (re-running the lambda handler against `data.json` test cases) to validate that trimming does not break correctness.

### Core Pipeline (single pass)

1. **Tracer** (`core/tracer.py`) — Spawns a subprocess with `coverage.Coverage()`, runs the lambda handler with test inputs from `data.json`, produces `covered_lines_map`.
2. **Usage** (`core/usage.py`) — Parses `lambda.py` AST to extract which library symbols the handler actually uses.
3. **SymbolGraph** (`core/symbol_graph.py`) — Builds cross-module dependency graph, computes live symbols from usage + coverage.
4. **PackageEntrySlimmer** (`core/package_slimmer.py`) — Rewrites each library's root `__init__.py` to keep only used attributes.
5. **ASTRewriter** (`core/rewriter.py`) — Per-file AST rewriting: removes uncovered top-level statements, shrinks `__all__`, removes unused imports.
6. **HDDController** (`core/hdd.py`) — Hierarchical Delta Debugging: fast-path replaces uncovered files with `pass`, detailed path does def-use analysis + bundle pruning.
7. **DCE** (`core/dead_code_elim.py`) — Conservative function-local dead code elimination (unreachable code, constant branches).

### LLM Outer Loop (`llm/`)

When `--with-llm` is active, the pipeline runs inside `llm/llm_integration.py::run_llm_trim_loop`:

- Round 1 generates initial test cases from lambda.py via LLM
- Subsequent rounds feed coverage gaps + missing branches to LLM for additional tests
- Stops after N rounds without improvement (configurable)

The `--with-llm-contract` flag adds a two-phase flow: Stage 1 generates `autotrim_test_contract.json` for human review, Stage 2 generates concrete tests from the approved contract.

### Other Key Modules

- `pipeline/trim.py` — Orchestrates a full Tracer→HDD→DCE pass (`run_trim_passes`)
- `analysis/` — Static analysis helpers: AST summaries for LLM prompts, dynamic invocation site extraction, branch coverage, reachable code extraction
- `support/library_backup.py` — Snapshot/restore library dirs (`.origbak` mechanism for rollback)
- `utils/lambda_main.py` — Generates the oracle harness `lambda_autotrim_entry.py`

### Backup/Rollback

- `.origbak` — Full library snapshot at pipeline start; used for rollback on failure
- `.bak` — HDD-level snapshot (`.py` files only), created and cleaned up per HDD run

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `AUTO_TRIMMER_LLM_API_KEY` | (empty) | LLM API key |
| `AUTO_TRIMMER_LLM_BASE_URL` | `https://api.openai.com/v1` | LLM endpoint |
| `AUTO_TRIMMER_LLM_MODEL` | `gpt-4o-mini` | Model name |
| `AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS` | `5` | Stop after N rounds without shrinkage |
| `AUTO_TRIMMER_LLM_IMPROVE_EPS` | `0.001` | Min relative shrink to count as improvement |
| `AUTO_TRIMMER_LLM_MAX_NEW_TESTS` | `5` | Max new tests per LLM round |
| `AUTO_TRIMMER_MAX_TRIM_PASSES` | `1` | Inner pipeline iterations per outer round |
| `AUTO_TRIMMER_LLM_MAX_ROUNDS` | `1` | Safety cap on outer LLM rounds |
| `AUTO_TRIMMER_TRACE_TIMEOUT` | `300` | Trace subprocess timeout (seconds) |

## Key Conventions

- Documentation is in Chinese (`auto_dep_trimmer/docs/`)
- LLM config uses an OpenAI-compatible API (currently DeepSeek), stored in `.env` (gitignored)
- The only pip dependency is `coverage>=6.3`; everything else is Python stdlib
- Benchmark data lives in `auto_dep_trimmer_benchmark/` (gitignored)
- Target lambda projects must contain `lambda.py` and `data.json` (test inputs)
