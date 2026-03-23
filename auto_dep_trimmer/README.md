# auto_dep_trimmer

Hybrid tracer + static analysis + HDD pruning for slimming vendored Lambda dependencies.

## Quick start (trim only)

```bash
cd /path/to/auto_dep_trimmer
python main.py --target-dir /path/to/lambda_project
```

Target directory must contain `lambda.py` and (usually) `requirements.txt` with dependencies installed under the same directory (`pip install -r requirements.txt -t .` is run automatically when packages are missing).

## LLM-generated tests + multi-round trimming

Uses an OpenAI-compatible HTTP API to create `data.json` from scratch and expand it each round. Tracer and HDD oracle run through `lambda_autotrim_entry.py` (generated next to `lambda.py`).

### One-time configuration (pick one)

**A. Local `.env` file (recommended)** — create `auto_dep_trimmer/.env` next to `main.py` (see `.env.example`). Keys are applied only if not already set in your shell. No need to `export` every new terminal.

**B. Shell profile** — add to `~/.bashrc` or `~/.profile`:

```bash
export AUTO_TRIMMER_LLM_API_KEY="your-key"
export AUTO_TRIMMER_LLM_BASE_URL="https://api.example.com/v1"
export AUTO_TRIMMER_LLM_MODEL="gpt-4o-mini"
```

Then `source ~/.bashrc` once per machine.

**C. Ad-hoc** — export in the terminal before running.

```bash
python main.py --target-dir /path/to/lambda_project --with-llm
```

Each run logs **`==== 总执行时间: … ====`** at the end (wall clock).

Logs (including LLM rounds) go to:

- `auto_dep_trimmer/log/trim_<caseName>_<timestamp>.log`
- `<target-dir>/auto_trimmer_steps.log`

### Optional tuning (environment variables)

| Variable | Default | Meaning |
|----------|---------|---------|
| `AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS` | `5` | Stop after this many outer rounds without a new best total `.py` byte count |
| `AUTO_TRIMMER_LLM_IMPROVE_EPS` | `0.001` | Minimum **relative** shrink from round start to count as improvement (0 = any shrink) |
| `AUTO_TRIMMER_LLM_MAX_NEW_TESTS` | `5` | Max new tests requested from the LLM per round |
| `AUTO_TRIMMER_MAX_TRIM_PASSES` | `3` | Inner Tracer→HDD iterations per outer round |
| `AUTO_TRIMMER_LLM_MAX_ROUNDS` | `50` | Safety cap on outer rounds |
| `AUTO_TRIMMER_LLM_HTTP_RETRIES` | `3` | LLM HTTP retries on network/TLS errors and retryable HTTP status (429, 5xx, etc.); max 10 |
| `AUTO_TRIMMER_LLM_HTTP_TIMEOUT` | `120` | Per-request timeout in seconds |

### Where to edit prompts

Edit the string templates in `llm_test_generator.py` (`INITIAL_PROMPT_TEMPLATE`, `ADDITIONAL_PROMPT_TEMPLATE`, etc.).

## Two-phase test contract + auto fixtures (optional)

Stage 1 produces a machine-checkable **test contract** grounded with a small AST summary (event keys, branch hints, IO hints). Stage 2 generates `data.json` only from an **approved** contract; paths use `@fixture:id` placeholders that are materialized under `.autotrim_fixtures/` in the target directory.

### Recommended: one command + terminal confirm

```bash
python main.py --target-dir /path/to/lambda_project --with-llm-contract
```

1. Writes **`autotrim_test_contract.json`** (draft).
2. Prints the **absolute path**; you edit **only this file** (branches, fixtures, `path_fields`, `negative_tests`, `extra_keys_allowed`, `required_keys`, …), then save.
3. Terminal: answer **`yes`** / **`no`**. On **yes**, the tool re-reads the draft, refreshes `static_grounding` from AST, validates, writes **`autotrim_test_contract.approved.json`**, then runs the same LLM trim loop as `--with-llm --use-test-contract`. On **no**, it exits without stage 2 (exit code 0).

`--with-llm` and `--with-llm-contract` are **mutually exclusive**.

Non-interactive (e.g. CI): set **`AUTO_TRIMMER_CONTRACT_ASSUME_YES=1`** (stdin not a TTY); stage 1 still runs, then the draft on disk is validated and approved without prompting.

### Split commands (scripting / advanced)

1. **Draft only** — writes `autotrim_test_contract.json` and exits:

   ```bash
   python main.py --target-dir /path/to/lambda_project --generate-contract
   ```

2. **Run with an existing approved file** (no interactive step):

   ```bash
   python main.py --target-dir /path/to/lambda_project --with-llm --use-test-contract
   ```

Without `--use-test-contract`, `--with-llm` matches the original single-phase flow (no contract file).

| File (under `--target-dir`) | Role |
|----------------------------|------|
| `autotrim_test_contract.json` | Draft; **single edit source** for `--with-llm-contract` |
| `autotrim_test_contract.approved.json` | Written on **yes** after validation; read by `--use-test-contract` |

| Variable | Default | Meaning |
|----------|---------|---------|
| `AUTO_TRIMMER_LLM_MODEL_CONTRACT` | same as `AUTO_TRIMMER_LLM_MODEL` | Model for contract generation (stage 1) |
| `AUTO_TRIMMER_CONTRACT_ASSUME_YES` | unset | Set to `1` / `yes` to skip the yes/no prompt when stdin is not a TTY |

Full walkthrough (Chinese, note-friendly): **`docs/LLM_TEST_CONTRACT_FULL_GUIDE.md`**.

## Legacy script

`python llm_test_orchestrator.py --target-dir ...` is equivalent to `main.py --with-llm` (it injects `--with-llm` for you).
