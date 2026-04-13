"""
Create .autotrim_fixtures under target_dir and resolve @fixture:id placeholders in tests.
"""

from __future__ import annotations

import base64
import logging
import os
import re
import uuid
from typing import Any, Dict, List, Mapping

from llm.contract_schema import merge_fixture_defs

FIXTURE_REF_RE = re.compile(r"^@fixture:([a-zA-Z0-9_]+)$")
_FX_LOG = logging.getLogger("AutoTrimmer")


def _target_abs(target_dir: str) -> str:
    return os.path.abspath(target_dir)


def _ensure_under_target(target_dir_abs: str, path_abs: str) -> None:
    target_dir_abs = os.path.abspath(target_dir_abs)
    path_abs = os.path.abspath(path_abs)
    common = os.path.commonpath([target_dir_abs, path_abs])
    if common != target_dir_abs:
        raise ValueError(f"Path escapes target_dir: {path_abs!r} not under {target_dir_abs!r}")


def _materialize_one_fixture(
    fixture_id: str,
    spec: Dict[str, Any],
    target_dir: str,
    cache: Dict[str, str],
) -> str:
    """Materialize one fixture definition; return absolute path string for this fixture."""
    if fixture_id in cache:
        return cache[fixture_id]

    kind = spec.get("kind")
    td = _target_abs(target_dir)

    if kind == "directory_with_files":
        rr = spec.get("relative_root")
        if not isinstance(rr, str):
            raise ValueError(f"fixture {fixture_id}: relative_root must be string")
        root_abs = os.path.normpath(os.path.join(td, rr))
        _ensure_under_target(td, root_abs)
        os.makedirs(root_abs, exist_ok=True)
        files = spec.get("files") or {}
        if not isinstance(files, dict):
            raise ValueError(f"fixture {fixture_id}: files must be object")
        for rel_name, finfo in files.items():
            if not isinstance(rel_name, str) or ".." in rel_name or rel_name.startswith(("/", "\\")):
                raise ValueError(f"fixture {fixture_id}: bad file key {rel_name!r}")
            dest = os.path.abspath(os.path.join(root_abs, rel_name))
            root_abs_ab = os.path.abspath(root_abs)
            if os.path.commonpath([root_abs_ab, dest]) != root_abs_ab:
                raise ValueError(f"fixture {fixture_id}: file path escapes root: {rel_name!r}")
            parent = os.path.dirname(dest)
            if parent:
                os.makedirs(parent, exist_ok=True)
            if not isinstance(finfo, dict):
                raise ValueError(f"fixture {fixture_id} file {rel_name!r}: spec must be object")
            enc = finfo.get("encoding", "text")
            data = finfo.get("data", "")
            if enc == "base64":
                if not isinstance(data, str):
                    raise ValueError(f"fixture {fixture_id} file {rel_name!r}: base64 data must be string")
                raw = base64.b64decode(data.encode("ascii"), validate=True)
                with open(dest, "wb") as f:
                    f.write(raw)
            else:
                text = data if isinstance(data, str) else str(data)
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(text)
        cache[fixture_id] = root_abs
        return root_abs

    if kind == "empty_directory":
        rr = spec.get("relative_root")
        if not isinstance(rr, str):
            raise ValueError(f"fixture {fixture_id}: relative_root must be string")
        root_abs = os.path.normpath(os.path.join(td, rr))
        _ensure_under_target(td, root_abs)
        os.makedirs(root_abs, exist_ok=True)
        cache[fixture_id] = root_abs
        return root_abs

    if kind == "path_literal":
        p = spec.get("path")
        # Missing path or LLM used relative_root only — default to nonexistent path (contract repair should fix JSON)
        if not isinstance(p, str) or not p.strip():
            p = "__NONEXISTENT__"
        if p == "__NONEXISTENT__":
            parent = os.path.join(td, ".autotrim_fixtures", "__nonexistent__")
            os.makedirs(parent, exist_ok=True)
            missing = os.path.join(parent, f"missing_{uuid.uuid4().hex[:12]}")
            _ensure_under_target(td, missing)
            # Do not create `missing` — path must not exist
            cache[fixture_id] = missing
            return missing
        if not isinstance(p, str):
            raise ValueError(f"fixture {fixture_id}: path must be string")
        if os.path.isabs(p):
            path_abs = os.path.normpath(p)
        else:
            path_abs = os.path.normpath(os.path.join(td, p))
        _ensure_under_target(td, path_abs)
        cache[fixture_id] = path_abs
        return path_abs

    raise ValueError(f"fixture {fixture_id}: unknown kind {kind!r}")


def materialize_fixtures(contract: Mapping[str, Any], target_dir: str) -> Dict[str, str]:
    """
    Create all fixtures under target_dir. Returns mapping fixture_id -> absolute path
    (directory root for directory kinds, or resolved path for path_literal).
    """
    merged = merge_fixture_defs(dict(contract))
    cache: Dict[str, str] = {}
    for fid, spec in merged.items():
        if not isinstance(spec, dict):
            continue
        _materialize_one_fixture(fid, spec, target_dir, cache)
    # Lightweight observability for fixture scale; warning-only.
    max_file = 0
    max_file_path = ""
    total_files = 0
    total_bytes = 0
    for _fid, path in cache.items():
        if not os.path.exists(path):
            continue
        if os.path.isfile(path):
            try:
                sz = os.path.getsize(path)
            except OSError:
                sz = 0
            total_files += 1
            total_bytes += sz
            if sz > max_file:
                max_file = sz
                max_file_path = path
            continue
        for root, _dirs, files in os.walk(path):
            for fn in files:
                fp = os.path.join(root, fn)
                try:
                    sz = os.path.getsize(fp)
                except OSError:
                    sz = 0
                total_files += 1
                total_bytes += sz
                if sz > max_file:
                    max_file = sz
                    max_file_path = fp
    total_mb = total_bytes / (1024.0 * 1024.0)
    max_file_mb = max_file / (1024.0 * 1024.0)
    _FX_LOG.info(
        "[fixture] materialized fixtures: count=%d files=%d total_size=%.2fMB max_file=%.2fMB (%s)",
        len(cache),
        total_files,
        total_mb,
        max_file_mb,
        max_file_path or "n/a",
    )
    warn_total_mb = float((os.environ.get("AUTO_TRIMMER_FIXTURE_WARN_TOTAL_MB") or "256").strip() or "256")
    warn_max_file_mb = float((os.environ.get("AUTO_TRIMMER_FIXTURE_WARN_MAX_FILE_MB") or "64").strip() or "64")
    if total_mb > warn_total_mb or max_file_mb > warn_max_file_mb:
        _FX_LOG.warning(
            "[fixture] stress-scale warning: total_size=%.2fMB (limit=%.2fMB), max_file=%.2fMB (limit=%.2fMB)",
            total_mb,
            warn_total_mb,
            max_file_mb,
            warn_max_file_mb,
        )
    return cache


def resolve_fixture_string(value: str, id_to_path: Mapping[str, str]) -> str:
    m = FIXTURE_REF_RE.match(value.strip())
    if not m:
        return value
    fid = m.group(1)
    if fid not in id_to_path:
        raise ValueError(f"Unresolved fixture placeholder: {value!r}")
    return id_to_path[fid]


def deep_resolve_placeholders(obj: Any, id_to_path: Mapping[str, str]) -> Any:
    """Recursively replace @fixture:id strings in dict/list structures."""
    if isinstance(obj, str):
        return resolve_fixture_string(obj, id_to_path)
    if isinstance(obj, list):
        return [deep_resolve_placeholders(x, id_to_path) for x in obj]
    if isinstance(obj, dict):
        return {k: deep_resolve_placeholders(v, id_to_path) for k, v in obj.items()}
    return obj


def assert_no_unresolved_placeholders(obj: Any, path: str = "root") -> None:
    """Raise if any string still matches @fixture:... after resolution."""

    def walk(x: Any, p: str) -> None:
        if isinstance(x, str):
            if FIXTURE_REF_RE.match(x.strip()):
                raise ValueError(f"Unresolved fixture reference at {p}: {x!r}")
        elif isinstance(x, list):
            for i, it in enumerate(x):
                walk(it, f"{p}[{i}]")
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{p}.{k}")

    walk(obj, path)


def materialize_and_resolve_tests(
    tests: List[Dict[str, Any]],
    contract: Mapping[str, Any],
    target_dir: str,
) -> List[Dict[str, Any]]:
    """Materialize fixtures, deep-copy-resolve tests, assert no leftover placeholders."""
    id_to_path = materialize_fixtures(contract, target_dir)
    import copy

    resolved = deep_resolve_placeholders(copy.deepcopy(tests), id_to_path)
    if not isinstance(resolved, list):
        raise ValueError("tests must be a list")
    for i, t in enumerate(resolved):
        assert_no_unresolved_placeholders(t, f"tests[{i}]")
    return resolved  # type: ignore[return-value]


def build_negative_test_from_template(
    neg: Dict[str, Any],
    contract: Mapping[str, Any],
    target_dir: str,
) -> Dict[str, Any]:
    """Build a single runnable test dict from contract negative_tests entry."""
    import copy

    tid = neg.get("id", "negative")
    desc = neg.get("description", "")
    tmpl = neg.get("event_template")
    if not isinstance(tmpl, dict):
        raise ValueError(f"negative_tests[{tid!r}]: event_template must be object")
    name = f"contract_negative:{tid}"
    ctx: Dict[str, Any] = dict(neg.get("context") or {})
    test = {
        "name": name,
        "event": copy.deepcopy(tmpl),
        "context": ctx,
        "expect_failure": True,
        "_contract_negative_id": tid,
        "_contract_negative_description": desc,
    }
    resolved = materialize_and_resolve_tests([test], contract, target_dir)
    return resolved[0]
