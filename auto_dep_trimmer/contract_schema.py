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
            if not isinstance(rr, str) or ".." in rr or rr.startswith("/"):
                return False, f"fixture {fid!r} relative_root must be relative path without .."
        if kind == "directory_with_files":
            files = spec.get("files")
            if not isinstance(files, dict) or not files:
                return False, f"fixture {fid!r} directory_with_files needs non-empty files"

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
