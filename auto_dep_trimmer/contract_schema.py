"""
Validate autotrim_test_contract.json structure and alignment with AST summary.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Set, Tuple

FIXTURE_REF_RE = re.compile(r"^@fixture:([a-zA-Z0-9_]+)$")

CONTRACT_SCHEMA_VERSION = 1

_VALID_FIXTURE_KINDS = frozenset({"directory_with_files", "empty_directory", "path_literal"})


def repair_fixture_specs_in_contract(contract: Dict[str, Any]) -> List[str]:
    """
    Normalize LLM mistakes before validate_contract:
    - null or non-dict fixture value → path_literal __NONEXISTENT__
    - dict with missing/invalid ``kind`` → infer from keys (files / path / relative_root)
    """
    repairs: List[str] = []
    fallback = {"kind": "path_literal", "path": "__NONEXISTENT__"}
    for key in ("fixtures", "fixtures_extra"):
        block = contract.get(key)
        if not isinstance(block, dict):
            continue
        for fid in list(block.keys()):
            spec = block[fid]
            if spec is None or not isinstance(spec, dict):
                block[fid] = dict(fallback)
                repairs.append(f"{key}[{fid!r}]: replaced null/non-object with path_literal")
                continue
            kind = spec.get("kind")
            if kind in _VALID_FIXTURE_KINDS:
                continue
            if isinstance(spec.get("files"), dict) and len(spec.get("files") or {}) > 0:
                spec["kind"] = "directory_with_files"
                repairs.append(f"{key}[{fid!r}]: inferred kind directory_with_files")
            elif "path" in spec:
                spec["kind"] = "path_literal"
                repairs.append(f"{key}[{fid!r}]: inferred kind path_literal")
            elif "relative_root" in spec:
                spec["kind"] = "empty_directory"
                repairs.append(f"{key}[{fid!r}]: inferred kind empty_directory")
            else:
                block[fid] = dict(fallback)
                repairs.append(f"{key}[{fid!r}]: could not infer kind; set path_literal __NONEXISTENT__")
    return repairs


def merge_fixture_defs(contract: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    fx = contract.get("fixtures")
    if isinstance(fx, dict):
        out.update(fx)
    extra = contract.get("fixtures_extra")
    if isinstance(extra, dict):
        out.update(extra)
    return out


def inject_static_grounding(contract: Dict[str, Any], ast_summary: Dict[str, Any]) -> None:
    """Fill static_grounding from AST (authoritative for event_keys_from_ast)."""
    sg = contract.setdefault("static_grounding", {})
    if not isinstance(sg, dict):
        contract["static_grounding"] = {}
        sg = contract["static_grounding"]
    keys = ast_summary.get("event_keys") or []
    sg["event_keys_from_ast"] = list(keys)
    bh = ast_summary.get("branch_hints") or []
    sg["branch_hint_count"] = len(bh) if isinstance(bh, list) else 0


def repair_directory_fixtures_in_contract(contract: Dict[str, Any]) -> List[str]:
    """
    Fix common LLM mistakes so validate_contract can pass:
    - directory_with_files: missing/empty ``files`` → one small placeholder text file
    - directory_with_files: bad ``relative_root`` (.., absolute, empty) → ``.autotrim_fixtures/<id>``

    Returns log lines describing repairs (empty if nothing changed).
    """
    repairs: List[str] = []
    for key in ("fixtures", "fixtures_extra"):
        block = contract.get(key)
        if not isinstance(block, dict):
            continue
        for fid, spec in block.items():
            if not isinstance(spec, dict):
                continue
            if spec.get("kind") != "directory_with_files":
                continue
            rr = spec.get("relative_root", "")
            if (
                not isinstance(rr, str)
                or ".." in rr
                or rr.startswith("/")
                or not rr.strip()
            ):
                new_rr = f".autotrim_fixtures/{fid}"
                spec["relative_root"] = new_rr
                repairs.append(f"{key}[{fid!r}]: set relative_root={new_rr!r}")
            files = spec.get("files")
            if not isinstance(files, dict) or len(files) == 0:
                spec["files"] = {
                    ".autotrim_placeholder.txt": {"encoding": "text", "data": "autotrim\n"},
                }
                repairs.append(f"{key}[{fid!r}]: added non-empty files (.autotrim_placeholder.txt)")
    return repairs


def repair_path_literal_specs_in_contract(contract: Dict[str, Any]) -> List[str]:
    """
    LLM often sets kind path_literal but uses relative_root (wrong). path_literal requires ``path``.
    Missing/empty path defaults to __NONEXISTENT__ for negative-directory cases.
    """
    repairs: List[str] = []
    for key in ("fixtures", "fixtures_extra"):
        block = contract.get(key)
        if not isinstance(block, dict):
            continue
        for fid, spec in block.items():
            if not isinstance(spec, dict):
                continue
            if spec.get("kind") != "path_literal":
                continue
            if "relative_root" in spec:
                del spec["relative_root"]
                repairs.append(f"{key}[{fid!r}]: removed relative_root from path_literal (use path only)")
            p = spec.get("path")
            if p is None or not isinstance(p, str) or not str(p).strip():
                spec["path"] = "__NONEXISTENT__"
                repairs.append(f"{key}[{fid!r}]: set path=__NONEXISTENT__ (path_literal requires path)")
    return repairs


def nonexistent_fixture_tokens(contract: Dict[str, Any]) -> List[str]:
    """Return @fixture:id tokens for path_literal fixtures with path __NONEXISTENT__."""
    merged = merge_fixture_defs(contract)
    out: List[str] = []
    for fid, spec in merged.items():
        if not isinstance(spec, dict):
            continue
        if spec.get("kind") == "path_literal" and spec.get("path") == "__NONEXISTENT__":
            tok = f"@fixture:{fid}"
            if tok not in out:
                out.append(tok)
    return out


def repair_contract_path_semantics(contract: Dict[str, Any]) -> List[str]:
    """
    - Fix path_literal specs (path required; strip erroneous relative_root).
    - Append nonexistent path_literal fixtures to path_fields[].allowed so negatives can use @fixture:id.
    - Rewrite negative_tests event_template bare paths (e.g. /nonexistent/...) to @fixture:... when needed.
    """
    repairs: List[str] = []
    repairs.extend(repair_path_literal_specs_in_contract(contract))
    tokens = nonexistent_fixture_tokens(contract)
    path_fields = contract.get("path_fields")
    if isinstance(path_fields, list) and tokens:
        for pf in path_fields:
            if not isinstance(pf, dict):
                continue
            allowed = pf.get("allowed")
            if not isinstance(allowed, list):
                pf["allowed"] = []
                allowed = pf["allowed"]
            for tok in tokens:
                if tok not in allowed:
                    allowed.append(tok)
                    repairs.append(
                        f"path_fields[{pf.get('event_key')!r}]: appended {tok} (nonexistent fixture)"
                    )

    if not tokens:
        return repairs
    primary = tokens[0]
    for neg in contract.get("negative_tests") or []:
        if not isinstance(neg, dict):
            continue
        tmpl = neg.get("event_template")
        if not isinstance(tmpl, dict):
            continue
        if not isinstance(path_fields, list):
            continue
        for pf in path_fields:
            if not isinstance(pf, dict):
                continue
            ek = pf.get("event_key")
            allowed = pf.get("allowed")
            if not isinstance(ek, str) or not isinstance(allowed, list):
                continue
            if ek not in tmpl:
                continue
            v = tmpl[ek]
            if not isinstance(v, str):
                continue
            if v in allowed:
                continue
            if v.strip().startswith("@fixture:"):
                continue
            tmpl[ek] = primary
            repairs.append(f"negative_tests[{neg.get('id', '?')!r}].event_template[{ek!r}] -> {primary!r}")
    return repairs


def repair_tests_path_field_values(tests: List[Dict[str, Any]], contract: Dict[str, Any]) -> List[str]:
    """
    Map LLM-produced bare paths (or any value not in path_fields.allowed) to valid @fixture tokens.
    Negative tests (expect_failure) or suspicious strings use nonexistent fixture; others use first 'normal' allowed.
    """
    repairs: List[str] = []
    tokens = nonexistent_fixture_tokens(contract)
    nonexist_set = set(tokens)
    primary = tokens[0] if tokens else None
    path_fields = contract.get("path_fields")
    if not isinstance(path_fields, list):
        return repairs

    def _pick_positive_default(allowed: List[str]) -> str | None:
        for a in allowed:
            if isinstance(a, str) and a not in nonexist_set:
                return a
        return allowed[0] if allowed else None

    for idx, t in enumerate(tests):
        if not isinstance(t, dict):
            continue
        ev = t.get("event")
        if not isinstance(ev, dict):
            continue
        exp_fail = bool(t.get("expect_failure"))
        for pf in path_fields:
            if not isinstance(pf, dict):
                continue
            ek = pf.get("event_key")
            allowed = pf.get("allowed")
            if not isinstance(ek, str) or not isinstance(allowed, list) or not allowed:
                continue
            if ek not in ev:
                continue
            val = ev[ek]
            if not isinstance(val, str):
                continue
            if val in allowed:
                continue
            new_val: str | None = None
            if exp_fail:
                # Negative test: prefer nonexistent-path fixture, else any allowed
                new_val = primary or _pick_positive_default(allowed)
            else:
                # Positive: map invalid values to a normal fixture, not the nonexistent one
                new_val = _pick_positive_default(allowed)
                if new_val is None:
                    new_val = primary
            if new_val is not None and new_val != val:
                ev[ek] = new_val
                repairs.append(f"tests[{idx}] event[{ek!r}]: {val!r} -> {new_val!r}")
    return repairs


def validate_contract(contract: Dict[str, Any], ast_summary: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate contract dict. Returns (ok, error_message).
    """
    if not isinstance(contract, dict):
        return False, "contract must be a JSON object"

    ver = contract.get("schema_version")
    if ver != CONTRACT_SCHEMA_VERSION:
        return False, f"schema_version must be {CONTRACT_SCHEMA_VERSION}, got {ver!r}"

    ast_keys: Set[str] = set(ast_summary.get("event_keys") or [])
    extra_allowed = contract.get("extra_keys_allowed")
    if not isinstance(extra_allowed, list):
        extra_allowed = []
    extra_set = {str(x) for x in extra_allowed if isinstance(x, str)}
    allowed_event_keys = ast_keys | extra_set

    er = contract.get("event_rules")
    if not isinstance(er, dict):
        return False, "event_rules must be an object"

    required = er.get("required_keys")
    if not isinstance(required, list) or not required:
        return False, "event_rules.required_keys must be a non-empty list"
    for k in required:
        if not isinstance(k, str):
            return False, f"invalid required_key entry: {k!r}"
        if k not in allowed_event_keys:
            return (
                False,
                f"event_rules.required_keys contains {k!r} not in AST event_keys {sorted(ast_keys)!r} "
                f"nor extra_keys_allowed {sorted(extra_set)!r}",
            )

    optional = er.get("optional_keys")
    optional_set: Set[str] = set()
    if isinstance(optional, list):
        optional_set = {str(x) for x in optional if isinstance(x, str)}

    all_declared_keys = set(required) | optional_set | extra_set
    # path_fields keys must be subset of something sensible
    for pf in contract.get("path_fields") or []:
        if not isinstance(pf, dict):
            return False, "path_fields entries must be objects"
        ek = pf.get("event_key")
        if not isinstance(ek, str):
            return False, "path_fields.event_key must be a string"
        if ek not in all_declared_keys and ek not in ast_keys:
            return False, f"path_fields references unknown event_key {ek!r}"

        allowed = pf.get("allowed")
        if not isinstance(allowed, list) or not allowed:
            return False, f"path_fields[{ek!r}].allowed must be a non-empty list"
        for a in allowed:
            if not isinstance(a, str):
                return False, f"path_fields allowed value must be string: {a!r}"
            m = FIXTURE_REF_RE.match(a.strip())
            if m:
                fid = m.group(1)
                if fid not in merge_fixture_defs(contract):
                    return False, f"@fixture:{fid} not defined in fixtures/fixtures_extra"
            # else: literal allowed value (e.g. enum) — no extra check

    merged_fx = merge_fixture_defs(contract)
    for fid, spec in merged_fx.items():
        if not isinstance(spec, dict):
            return False, f"fixture {fid!r} must be an object"
        kind = spec.get("kind")
        if kind not in ("directory_with_files", "empty_directory", "path_literal"):
            return False, f"fixture {fid!r} has invalid kind {kind!r}"
        if kind in ("directory_with_files", "empty_directory"):
            rr = spec.get("relative_root")
            if (
                not isinstance(rr, str)
                or ".." in rr
                or rr.startswith("/")
                or not rr.strip()
            ):
                return False, (
                    f"fixture {fid!r} relative_root must be non-empty relative path, no '..', "
                    f"no leading '/'"
                )
        if kind == "directory_with_files":
            files = spec.get("files")
            if not isinstance(files, dict) or not files:
                return False, f"fixture {fid!r} directory_with_files needs non-empty files"
        if kind == "path_literal":
            p = spec.get("path")
            if p is None or not isinstance(p, str) or not p.strip():
                return False, f"fixture {fid!r} path_literal needs non-empty string path"
            if spec.get("relative_root") is not None:
                return False, f"fixture {fid!r} path_literal must not include relative_root"

    return True, ""


def validate_tests_path_fields(tests: List[Dict[str, Any]], contract: Dict[str, Any]) -> Tuple[bool, str]:
    """Ensure path_fields keys in each test event use only allowed values."""
    path_fields = contract.get("path_fields") or []
    for idx, t in enumerate(tests):
        if not isinstance(t, dict):
            continue
        ev = t.get("event")
        if not isinstance(ev, dict):
            continue
        for pf in path_fields:
            if not isinstance(pf, dict):
                continue
            ek = pf.get("event_key")
            allowed = pf.get("allowed")
            if ek not in ev:
                continue
            val = ev[ek]
            if not isinstance(val, str):
                return False, f"test[{idx}] event[{ek!r}] must be string for path_field, got {type(val)}"
            if val not in allowed:
                return False, f"test[{idx}] event[{ek!r}]={val!r} not in allowed {allowed!r}"
    return True, ""


def approved_contract_path(target_dir: str) -> str:
    return os.path.join(os.path.abspath(target_dir), "autotrim_test_contract.approved.json")


def draft_contract_path(target_dir: str) -> str:
    return os.path.join(os.path.abspath(target_dir), "autotrim_test_contract.json")


def load_resolved_contract(target_dir: str) -> Dict[str, Any] | None:
    """Load approved contract if present, else None."""
    ap = approved_contract_path(target_dir)
    if os.path.isfile(ap):
        with open(ap, "r", encoding="utf-8") as f:
            return json.load(f)
    return None
