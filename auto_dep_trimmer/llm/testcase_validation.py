import json
import logging
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

_VAL_LOG = logging.getLogger("AutoTrimmer")


def _write_data_json(target_dir: str, tests_obj: Dict[str, Any]) -> None:
    path = os.path.join(target_dir, "data.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tests_obj, f, ensure_ascii=False, indent=2)


def _load_data_json(target_dir: str) -> Optional[Dict[str, Any]]:
    path = os.path.join(target_dir, "data.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _merge_tests(existing: Optional[Dict[str, Any]], new_tests: List[Dict[str, Any]]) -> Dict[str, Any]:
    if existing is None:
        existing_tests: List[Dict[str, Any]] = []
    else:
        existing_tests = existing.get("tests", []) if isinstance(existing, dict) else []
        if not isinstance(existing_tests, list):
            existing_tests = []

    # Dedup by (event hash, context hash)
    def _fingerprint(t: Dict[str, Any]) -> str:
        ev = t.get("event", {})
        ctx = t.get("context", {})
        return json.dumps([ev, ctx], sort_keys=True, ensure_ascii=False)

    seen = {_fingerprint(t) for t in existing_tests if isinstance(t, dict)}
    merged = list(existing_tests)
    for t in new_tests:
        if not isinstance(t, dict):
            continue
        fp = _fingerprint(t)
        if fp in seen:
            continue
        seen.add(fp)
        merged.append(t)

    return {"tests": merged}


def _run_entry_script(
    entry_script_path: str,
    timeout_seconds: int,
) -> Tuple[int, str]:
    """Run oracle entry script; return (returncode, full stdout+stderr combined)."""
    script_dir = os.path.dirname(entry_script_path)
    proc = subprocess.run(
        [sys.executable, entry_script_path],
        cwd=script_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout_seconds,
        check=False,
    )
    stderr = proc.stderr.decode("utf-8", errors="replace")
    stdout = proc.stdout.decode("utf-8", errors="replace")
    full = (stdout + "\n" + stderr).strip()
    return proc.returncode, full


def _log_entry_case_timings(output: str) -> None:
    prefix = "[AUTO_TRIM][TIME] "
    for line in output.splitlines():
        s = line.strip()
        if s.startswith(prefix):
            _VAL_LOG.info("[LLM pre-validate] case timing: %s", s[len(prefix) :].strip())


def _short_run_msg(full: str, limit: int = 2000) -> str:
    if len(full) <= limit:
        return full or "(no output)"
    return full[: limit // 2] + "\n... [truncated] ...\n" + full[-(limit // 2) :]


def _warn_if_stress_like_tests(
    tests: List[Dict[str, Any]],
    contract: Optional[Dict[str, Any]],
    target_dir: str,
) -> None:
    """
    Lightweight safety guard: detect likely stress-scale fixtures used by tests
    and emit warnings (non-blocking).
    """
    if not contract or not tests:
        return
    path_fields = contract.get("path_fields") or []
    if not isinstance(path_fields, list):
        return
    path_keys = [pf.get("event_key") for pf in path_fields if isinstance(pf, dict) and isinstance(pf.get("event_key"), str)]
    if not path_keys:
        return
    max_file_mb = float((os.environ.get("AUTO_TRIMMER_FIXTURE_WARN_MAX_FILE_MB") or "64").strip() or "64")
    max_dir_mb = float((os.environ.get("AUTO_TRIMMER_FIXTURE_WARN_MAX_DIR_MB") or "256").strip() or "256")

    def _dir_size_bytes(root: str) -> int:
        total = 0
        for r, _d, files in os.walk(root):
            for fn in files:
                fp = os.path.join(r, fn)
                try:
                    total += os.path.getsize(fp)
                except OSError:
                    pass
        return total

    for t in tests:
        if not isinstance(t, dict):
            continue
        ev = t.get("event")
        if not isinstance(ev, dict):
            continue
        name = str(t.get("name", "<?>"))
        for k in path_keys:
            v = ev.get(k)
            if not isinstance(v, str):
                continue
            p = v if os.path.isabs(v) else os.path.join(target_dir, v)
            if not os.path.exists(p):
                continue
            try:
                if os.path.isfile(p):
                    mb = os.path.getsize(p) / (1024.0 * 1024.0)
                    if mb > max_file_mb:
                        _VAL_LOG.warning(
                            "[LLM validate] stress-like candidate detected: test=%s key=%s file=%s size=%.2fMB (>%.2fMB)",
                            name,
                            k,
                            p,
                            mb,
                            max_file_mb,
                        )
                elif os.path.isdir(p):
                    mb = _dir_size_bytes(p) / (1024.0 * 1024.0)
                    if mb > max_dir_mb:
                        _VAL_LOG.warning(
                            "[LLM validate] stress-like candidate detected: test=%s key=%s dir=%s total_size=%.2fMB (>%.2fMB)",
                            name,
                            k,
                            p,
                            mb,
                            max_dir_mb,
                        )
            except OSError:
                continue


def validate_candidate_tests(
    target_dir: str,
    entry_script_path: str,
    candidate_tests: List[Dict[str, Any]],
    timeout_seconds: int = 30,
    contract: Optional[Dict[str, Any]] = None,
    include_contract_negatives: bool = True,
) -> Tuple[bool, str]:
    """
    Pre-validate candidate tests by running the entry script.

    Without contract: merge existing data.json + candidates, single run, expect returncode 0.

    With contract: materialize fixtures, enforce path_fields, then:
      - positive tests (no expect_failure): merged batch run, expect 0
      - negative tests (expect_failure=true): each alone, expect 0
      - optional contract.negative_tests templates: each alone, expect 0 when expect_failure=true

    Backs up and restores data.json around validation.
    """
    target_dir = os.path.abspath(target_dir)
    entry_script_path = os.path.abspath(entry_script_path)
    if not os.path.isfile(entry_script_path):
        return False, f"Entry script not found: {entry_script_path}"

    existing = _load_data_json(target_dir)
    data_path = os.path.join(target_dir, "data.json")
    backup_path = None
    if os.path.isfile(data_path):
        fd, backup_tmp = tempfile.mkstemp(prefix="data_json_backup_", suffix=".json", dir=target_dir)
        os.close(fd)
        backup_path = backup_tmp
        with open(data_path, "r", encoding="utf-8") as f_in, open(backup_path, "w", encoding="utf-8") as f_out:
            f_out.write(f_in.read())

    def restore() -> None:
        if backup_path and os.path.isfile(backup_path):
            with open(backup_path, "r", encoding="utf-8") as f_in, open(data_path, "w", encoding="utf-8") as f_out:
                f_out.write(f_in.read())
            try:
                os.remove(backup_path)
            except OSError:
                pass

    try:
        if contract is None:
            merged_obj = _merge_tests(existing, candidate_tests)
            _write_data_json(target_dir, merged_obj)
            rc, full_out = _run_entry_script(entry_script_path, timeout_seconds)
            _log_entry_case_timings(full_out)
            if rc != 0:
                _VAL_LOG.error(
                    "[LLM pre-validate] merged batch failed (no contract) rc=%s\n%s",
                    rc,
                    full_out[-12000:] if full_out else "(empty output)",
                )
                return False, _short_run_msg(full_out) or f"entry returned {rc}"
            return True, "OK"

        from .contract_schema import validate_tests_path_fields
        from support.fixture_materializer import (
            build_negative_test_from_template,
            materialize_and_resolve_tests,
            materialize_fixtures,
        )

        # Idempotent fixture dirs
        materialize_fixtures(contract, target_dir)

        ok_pf, err_pf = validate_tests_path_fields(candidate_tests, contract)
        if not ok_pf:
            _VAL_LOG.error("[LLM pre-validate] path_fields / fixture keys check failed: %s", err_pf)
            return False, err_pf

        def _expect_failure(t: Dict[str, Any]) -> bool:
            if not isinstance(t, dict):
                return False
            if t.get("expect_failure"):
                return True
            ctx = t.get("context") or {}
            if isinstance(ctx, dict) and ctx.get("expect_failure"):
                return True
            return False

        positive = [t for t in candidate_tests if isinstance(t, dict) and not _expect_failure(t)]
        negative = [t for t in candidate_tests if isinstance(t, dict) and _expect_failure(t)]

        existing_tests = []
        if isinstance(existing, dict):
            existing_raw = existing.get("tests", [])
            if isinstance(existing_raw, list):
                existing_tests = [t for t in existing_raw if isinstance(t, dict)]

        # Existing data.json may still contain @fixture: placeholders. Resolve before execution.
        existing_resolved = (
            materialize_and_resolve_tests(existing_tests, contract, target_dir) if existing_tests else []
        )
        existing_positive_resolved = [t for t in existing_resolved if not _expect_failure(t)]
        pos_resolved = materialize_and_resolve_tests(positive, contract, target_dir) if positive else []
        _warn_if_stress_like_tests(pos_resolved, contract, target_dir)
        merged_obj = _merge_tests({"tests": existing_positive_resolved}, pos_resolved)
        _write_data_json(target_dir, merged_obj)
        rc, full_out = _run_entry_script(entry_script_path, timeout_seconds)
        _log_entry_case_timings(full_out)
        if rc != 0:
            _VAL_LOG.error(
                "[LLM pre-validate] positive batch failed rc=%s (existing+new positive tests)\n%s",
                rc,
                full_out[-12000:] if full_out else "(empty output)",
            )
            return False, f"positive batch failed (rc={rc}): {_short_run_msg(full_out)}"

        for i, t in enumerate(negative):
            one = materialize_and_resolve_tests([t], contract, target_dir)
            _write_data_json(target_dir, {"tests": one})
            rc_n, full_n = _run_entry_script(entry_script_path, timeout_seconds)
            _log_entry_case_timings(full_n)
            # With expect_failure=true, a correct run should exit 0 (failure is expected and swallowed by the entry script).
            # If exit non-zero, it usually means the handler succeeded unexpectedly.
            if rc_n != 0:
                _VAL_LOG.error(
                    "[LLM pre-validate] negative candidate[%s] name=%r expected handler failure but exit=%s\n%s",
                    i,
                    t.get("name"),
                    rc_n,
                    full_n[-12000:] if full_n else "(empty output)",
                )
                return (
                    False,
                    f"negative candidate[{i}] expected failure but got exit {rc_n}: {t.get('name')!r}. {_short_run_msg(full_n)}",
                )

        if include_contract_negatives:
            for j, nt in enumerate(contract.get("negative_tests") or []):
                if not isinstance(nt, dict):
                    continue
                if not nt.get("expect_failure", True):
                    continue
                try:
                    neg_test = build_negative_test_from_template(nt, contract, target_dir)
                except Exception as e:
                    _VAL_LOG.error(
                        "[LLM pre-validate] contract negative_tests[%s] id=%r materialize failed: %s",
                        j,
                        nt.get("id"),
                        e,
                        exc_info=True,
                    )
                    return False, f"contract negative_tests[{j}]: {e}"
                _write_data_json(target_dir, {"tests": [neg_test]})
                rc_n, full_cn = _run_entry_script(entry_script_path, timeout_seconds)
                _log_entry_case_timings(full_cn)
                if rc_n != 0:
                    _VAL_LOG.error(
                        "[LLM pre-validate] contract negative id=%r expected failure but exit=%s\n%s",
                        nt.get("id", j),
                        rc_n,
                        full_cn[-12000:] if full_cn else "(empty output)",
                    )
                    return (
                        False,
                        f"contract negative {nt.get('id', j)!r} expected failure but got exit {rc_n}: {_short_run_msg(full_cn)}",
                    )

        return True, "OK"
    except subprocess.TimeoutExpired as e:
        partial = ""
        try:
            if getattr(e, "stdout", None):
                partial += (e.stdout or b"").decode("utf-8", errors="replace")
            if getattr(e, "stderr", None):
                partial += "\n" + (e.stderr or b"").decode("utf-8", errors="replace")
        except Exception:
            partial = ""
        if partial.strip():
            _VAL_LOG.warning(
                "[LLM pre-validate] entry timed out after %ss; partial output (may include last case timings):\n%s",
                timeout_seconds,
                partial[-8000:],
            )
            _log_entry_case_timings(partial)
        else:
            _VAL_LOG.error(
                "[LLM pre-validate] entry script timed out after %ss (no captured output).",
                timeout_seconds,
            )
        return False, f"Entry script timed out after {timeout_seconds}s"
    finally:
        restore()
