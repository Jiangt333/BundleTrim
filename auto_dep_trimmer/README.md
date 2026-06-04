# auto_dep_trimmer

Hybrid tracer + static analysis + HDD pruning for slimming vendored AWS Lambda dependencies.

## Quick Start

```bash
cd /home/jiangt/Agent-Slicer/auto_dep_trimmer
python main.py --target-dir /path/to/lambda_project
```

The target directory must contain `lambda.py`. If `requirements.txt` exists, missing dependencies are installed into the target directory before trimming.

## Strategy

The default strategy is adaptive:

- `AUTO_TRIMMER_STRATEGY=auto`: run risk analysis first, choose aggressive or conservative mode, and fall back to conservative mode if aggressive trimming breaks the global oracle.
- `AUTO_TRIMMER_STRATEGY=aggressive`: no static gatekeeper; allows import, assignment, top-level function, class, and class-body method DD.
- `AUTO_TRIMMER_STRATEGY=conservative`: uses the static gatekeeper, disables ClassDef and class-body method DD, and still allows guarded import/assignment/top-level function DD.

Risk-related knobs:

```bash
export AUTO_TRIMMER_RISK_MODE=auto
export AUTO_TRIMMER_RISK_GLOBAL_THRESHOLD=300
```

Each run writes logs and profiles under the target directory, including `auto_trimmer_steps.log`, `risk_profile.json`, and `trim_strategy_profile.json`.

## Docker Deploy

```bash
python scripts/docker_deploy.py /path/to/lambda_project --sudo --no-cache
```

After deployment, the script runs a cold-start benchmark by default. Use `--skip-coldstart-bench` to skip it.
