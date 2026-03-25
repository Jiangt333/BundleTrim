# Library branch hints and branch coverage

This document describes optional features that help the LLM target **branches inside vendored libraries** and report **branch-level** coverage during tracing.

## Command-line switches (main.py)

These features are now primarily controlled by CLI flags and are **enabled by default**.

| Flag | Default | Meaning |
|------|---------|---------|
| `--lib-branch-hints` / `--no-lib-branch-hints` | enabled | Enable/disable static library branch-hints injection into LLM prompts. |
| `--trace-branch-coverage` / `--no-trace-branch-coverage` | enabled | Enable/disable tracer branch coverage (`coverage branch=True`) for library files. |
| `--lib-branch-max-call-targets N` | `24` | Max distinct static library call targets analyzed for branch hints. |
| `--lib-branch-max-hints-total N` | `120` | Max total library branch hints before truncation (`AUTO_TRIMMER_LLM_BRANCH_HINT_LIMIT` still applies when rendering prompts). |

## Environment variables (compatibility / non-main entry points)

| Variable | Meaning |
|----------|---------|
| `AUTO_TRIMMER_LIB_BRANCH_HINTS` | Same semantic as `--lib-branch-hints`; still respected by lower-level modules. |
| `AUTO_TRIMMER_TRACE_BRANCH_COVERAGE` | Same semantic as `--trace-branch-coverage`; still respected by `core/tracer.py`. |
| `AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS` | Same semantic as `--lib-branch-max-call-targets`. |
| `AUTO_TRIMMER_LIB_BRANCH_MAX_HINTS_TOTAL` | Same semantic as `--lib-branch-max-hints-total`. |
| `AUTO_TRIMMER_LLM_BRANCH_HINT_LIMIT` | Caps how many handler + library hints are serialized into each LLM request. |

## Limitations

- Static hints only follow **simple** call shapes: `from pkg import f` then `f(...)`, or `pkg.sub(...)` when `pkg` is bound to a vendored root. `getattr`, `* import`, and dynamic calls are skipped.
- Tracer **branch** data is collected only for files under **`library_paths`** (same as line coverage). The **lambda handler file is not** part of that measurement set, so “business branch” verification in logs is **library-focused** in the MVP.
- Large dependencies: consider `--no-lib-branch-hints` or `--no-trace-branch-coverage` when you need lower overhead.

## Logs

After each Tracer run inside a trim pass, look for:

- `[Branch coverage] trace branch coverage disabled ...` when `--no-trace-branch-coverage` is used (or env is off).
- `[Branch coverage] library: files_measured=... files_with_missing_branches=... total_missing_branch_arcs=...`
- Per-file lines with `missing_branches` and a short `missing_arcs` sample.
- Optional cross-check lines when static library hints align with `missing_branch_lines` from coverage.

## LLM prompts

- **Initial / contract / additional** test generation prompts include a **Library AST branch hints** JSON block when `--lib-branch-hints` is enabled (default).
- **Additional** generation also receives **`branch_coverage_hint`**: a compact summary from the **previous** round’s trim (missing branch arcs sample per file), when branch tracing was enabled.

## Python / coverage

Branch arcs require a recent **coverage.py** (e.g. **6.3+**; tested with 7.x). Install via `pip install 'coverage>=6.3'` if needed.
