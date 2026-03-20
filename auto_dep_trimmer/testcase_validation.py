import json
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple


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


def validate_candidate_tests(
    target_dir: str,
    entry_script_path: str,
    candidate_tests: List[Dict[str, Any]],
    timeout_seconds: int = 30,
) -> Tuple[bool, str]:
    """
    Pre-validate candidate tests by running the existing entry script once
    with a merged data.json (existing + candidate).

    Returns: (ok, message)
    """
    target_dir = os.path.abspath(target_dir)
    entry_script_path = os.path.abspath(entry_script_path)
    if not os.path.isfile(entry_script_path):
        return False, f"Entry script not found: {entry_script_path}"

    existing = _load_data_json(target_dir)
    merged_obj = _merge_tests(existing, candidate_tests)

    # Backup original data.json so validation failure doesn't poison later rounds.
    data_path = os.path.join(target_dir, "data.json")
    backup_path = None
    if os.path.isfile(data_path):
        fd, backup_tmp = tempfile.mkstemp(prefix="data_json_backup_", suffix=".json", dir=target_dir)
        os.close(fd)
        backup_path = backup_tmp
        with open(data_path, "r", encoding="utf-8") as f_in, open(backup_path, "w", encoding="utf-8") as f_out:
            f_out.write(f_in.read())

    try:
        _write_data_json(target_dir, merged_obj)
        script_dir = os.path.dirname(entry_script_path)
        proc = subprocess.run(
            [sys.executable, entry_script_path],
            cwd=script_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_seconds,
            check=False,
        )
        if proc.returncode != 0:
            stderr = proc.stderr.decode("utf-8", errors="replace")
            stdout = proc.stdout.decode("utf-8", errors="replace")
            msg = (stderr + "\n" + stdout).strip()[:500]
            return False, msg
        return True, "OK"
    except subprocess.TimeoutExpired:
        return False, f"Entry script timed out after {timeout_seconds}s"
    finally:
        # Restore original data.json
        if backup_path and os.path.isfile(backup_path):
            with open(backup_path, "r", encoding="utf-8") as f_in, open(data_path, "w", encoding="utf-8") as f_out:
                f_out.write(f_in.read())
            try:
                os.remove(backup_path)
            except OSError:
                pass

