"""Unit tests for AST summary, contract schema, and fixture materializer (no LLM)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from analysis.ast_event_summary import build_summary
from llm.contract_schema import (
    inject_static_grounding,
    repair_contract_path_semantics,
    repair_path_literal_specs_in_contract,
    repair_tests_path_field_values,
    validate_contract,
    validate_tests_path_fields,
)
from support.fixture_materializer import (
    FIXTURE_REF_RE,
    deep_resolve_placeholders,
    materialize_and_resolve_tests,
    materialize_fixtures,
)
from llm.llm_contract_generator import generate_contract_dict


class TestTwoPhaseContract(unittest.TestCase):
    def test_build_summary_event_keys_branch_io(self):
        src = """
def handler(event, context):
    if event.get("foo"):
        pass
    x = event["bar"]
    try:
        open("x")
    except Exception:
        pass
"""
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            p = f.name
        try:
            s = build_summary(p)
            self.assertEqual(s["handler_name"], "handler")
            self.assertIn("foo", s["event_keys"])
            self.assertIn("bar", s["event_keys"])
            self.assertIs(s["event_get_dynamic"], False)
            kind_set = {h["kind"] for h in s["branch_hints"]}
            self.assertIn("if", kind_set)
            self.assertIn("try", kind_set)
            self.assertIn("except", kind_set)
            self.assertIn("file_read", s["io_hints"])
        finally:
            os.unlink(p)

    def test_branch_hints_recursion_while_for_elif(self):
        src = """
def handler(event, context):
    if event.get("a"):
        pass
    elif event.get("b"):
        while event.get("n", 0) < 1:
            pass
    for i in (1, 2):
        if i:
            pass
"""
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            p = f.name
        try:
            s = build_summary(p)
            kinds = [h["kind"] for h in s["branch_hints"]]
            self.assertEqual(
                kinds,
                ["if", "if", "while", "for", "if"],
                msg=s["branch_hints"],
            )
        finally:
            os.unlink(p)

    @unittest.skipIf(sys.version_info < (3, 10), "structural pattern matching requires 3.10+")
    def test_branch_hints_match_case(self):
        src = """
def handler(event, context):
    match event.get("kind"):
        case "x" if True:
            pass
        case _:
            pass
"""
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            p = f.name
        try:
            s = build_summary(p)
            kinds = [h["kind"] for h in s["branch_hints"]]
            self.assertIn("match", kinds)
            self.assertGreaterEqual(kinds.count("case"), 2)
        finally:
            os.unlink(p)

    def test_build_summary_dynamic_get(self):
        src = """
def handler(event, context):
    k = "dyn"
    event.get(k)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            p = f.name
        try:
            s = build_summary(p)
            self.assertIs(s["event_get_dynamic"], True)
        finally:
            os.unlink(p)

    def test_validate_contract_and_path_fields(self):
        ast_summary = {"event_keys": ["p", "n"], "branch_hints": [{"kind": "if"}], "event_get_dynamic": False}
        contract = {
            "schema_version": 1,
            "lambda_hint": {"handler": "handler", "event_top_level_keys": ["p", "n"]},
            "static_grounding": {},
            "extra_keys_allowed": [],
            "branches": [],
            "event_rules": {"required_keys": ["p", "n"], "types": {"p": "string", "n": "string"}},
            "fixtures": {
                "d1": {
                    "kind": "directory_with_files",
                    "relative_root": ".autotrim_fixtures/d1",
                    "files": {"a.txt": {"encoding": "text", "data": "hi"}},
                }
            },
            "fixtures_extra": {
                "bad": {"kind": "path_literal", "path": "__NONEXISTENT__"},
            },
            "path_fields": [{"event_key": "p", "allowed": ["@fixture:d1"]}],
            "negative_tests": [],
        }
        inject_static_grounding(contract, ast_summary)
        ok, err = validate_contract(contract, ast_summary)
        self.assertTrue(ok, err)

        tests = [{"name": "t1", "event": {"p": "@fixture:d1", "n": "x"}, "context": {}}]
        ok2, err2 = validate_tests_path_fields(tests, contract)
        self.assertTrue(ok2, err2)

        bad_tests = [{"name": "t2", "event": {"p": "/tmp/x", "n": "x"}, "context": {}}]
        ok3, err3 = validate_tests_path_fields(bad_tests, contract)
        self.assertFalse(ok3)

    def test_materialize_and_resolve(self):
        contract = {
            "fixtures": {
                "d1": {
                    "kind": "directory_with_files",
                    "relative_root": ".autotrim_fixtures/d1",
                    "files": {"a.txt": {"encoding": "text", "data": "hi"}},
                }
            },
        }
        with tempfile.TemporaryDirectory() as td:
            materialize_fixtures(contract, td)
            p = os.path.join(td, ".autotrim_fixtures", "d1", "a.txt")
            self.assertTrue(os.path.isfile(p))
            tests = [{"name": "t", "event": {"path": "@fixture:d1"}, "context": {}}]
            out = materialize_and_resolve_tests(tests, contract, td)
            self.assertEqual(out[0]["event"]["path"], os.path.join(td, ".autotrim_fixtures", "d1"))

    def test_fixture_ref_regex(self):
        self.assertTrue(FIXTURE_REF_RE.match("@fixture:abc_1"))
        self.assertIsNone(FIXTURE_REF_RE.match("@fixture:bad-hyphen"))

    def test_repair_path_literal_wrong_relative_root(self):
        contract = {
            "schema_version": 1,
            "fixtures": {
                "bad_lit": {"kind": "path_literal", "relative_root": ".autotrim_fixtures/x"},
            },
            "event_rules": {"required_keys": ["local_path"], "types": {}},
            "path_fields": [{"event_key": "local_path", "allowed": ["@fixture:bad_lit"]}],
        }
        ast_summary = {"event_keys": ["local_path"], "branch_hints": []}
        lines = repair_path_literal_specs_in_contract(contract)
        self.assertTrue(lines)
        self.assertEqual(contract["fixtures"]["bad_lit"]["path"], "__NONEXISTENT__")
        self.assertNotIn("relative_root", contract["fixtures"]["bad_lit"])
        inject_static_grounding(contract, ast_summary)
        ok, err = validate_contract(contract, ast_summary)
        self.assertTrue(ok, err)

    def test_repair_path_fields_and_llm_tests(self):
        contract = {
            "schema_version": 1,
            "fixtures_extra": {
                "nonexistent_path": {"kind": "path_literal", "path": "__NONEXISTENT__"},
            },
            "path_fields": [
                {"event_key": "local_path", "allowed": ["@fixture:good"]},
            ],
            "negative_tests": [
                {
                    "id": "n1",
                    "expect_failure": True,
                    "event_template": {"local_path": "/nonexistent/x", "folder_name": "a"},
                }
            ],
            "event_rules": {"required_keys": ["local_path", "folder_name"], "types": {}},
            "fixtures": {
                "good": {
                    "kind": "directory_with_files",
                    "relative_root": ".autotrim_fixtures/g",
                    "files": {"a.txt": {"encoding": "text", "data": "x"}},
                }
            },
        }
        ast_summary = {"event_keys": ["local_path", "folder_name"], "branch_hints": []}
        lines = repair_contract_path_semantics(contract)
        self.assertTrue(any("appended" in x for x in lines))
        self.assertIn("@fixture:nonexistent_path", contract["path_fields"][0]["allowed"])
        self.assertEqual(
            contract["negative_tests"][0]["event_template"]["local_path"],
            "@fixture:nonexistent_path",
        )
        inject_static_grounding(contract, ast_summary)
        ok, err = validate_contract(contract, ast_summary)
        self.assertTrue(ok, err)

        tests = [
            {
                "name": "neg",
                "expect_failure": True,
                "event": {"local_path": "/bad", "folder_name": "b"},
                "context": {},
            },
            {
                "name": "pos",
                "event": {"local_path": "/alsobad", "folder_name": "c"},
                "context": {},
            },
        ]
        repair_tests_path_field_values(tests, contract)
        self.assertEqual(tests[0]["event"]["local_path"], "@fixture:nonexistent_path")
        self.assertEqual(tests[1]["event"]["local_path"], "@fixture:good")
        ok2, err2 = validate_tests_path_fields(tests, contract)
        self.assertTrue(ok2, err2)

    def test_deep_resolve_preserves_non_fixture_strings(self):
        idmap = {"x": "/abs/x"}
        self.assertEqual(deep_resolve_placeholders({"k": "plain"}, idmap)["k"], "plain")

    def test_contract_generation_prompt_includes_branch_injection_context(self):
        src = """
def handler(event, context):
    local_path = event["local_path"]
    if event.get("folder_name"):
        return {"ok": True, "local_path": local_path}
    return {"ok": False, "local_path": local_path}
"""
        with tempfile.TemporaryDirectory() as td:
            lambda_path = os.path.join(td, "lambda.py")
            with open(lambda_path, "w", encoding="utf-8") as f:
                f.write(src)

            captured: dict = {}

            def _fake_save(*, target_dir, round_idx, phase, messages, model, call_tag=""):
                captured["messages"] = messages

            fake_contract = {
                "schema_version": 1,
                "lambda_hint": {"handler": "handler", "event_top_level_keys": ["local_path", "folder_name"]},
                "branches": [
                    {
                        "id": "b_local_path_if_true",
                        "description": "folder_name truthy path",
                        "coverage_hint": {"file": "lambda.py", "function": "handler", "line": 4, "kind": "if"},
                    }
                ],
                "event_rules": {
                    "required_keys": ["local_path", "folder_name"],
                    "types": {"local_path": "string", "folder_name": "string"},
                },
                "fixtures": {
                    "compress_in": {
                        "kind": "directory_with_files",
                        "relative_root": ".autotrim_fixtures/compress_in",
                        "files": {"a.txt": {"encoding": "text", "data": "x"}},
                    }
                },
                "path_fields": [{"event_key": "local_path", "allowed": ["@fixture:compress_in"]}],
                "negative_tests": [],
                "extra_keys_allowed": [],
                "fixtures_extra": {},
            }

            with patch("llm.llm_contract_generator._save_llm_messages_json", side_effect=_fake_save), patch(
                "llm.llm_contract_generator._call_openai_chat",
                return_value=json.dumps(fake_contract, ensure_ascii=False),
            ), patch("llm.llm_contract_generator.contract_phase_model", return_value="fake-model"):
                out = generate_contract_dict(lambda_path, None, target_dir=td, library_paths=[])

            self.assertTrue(out.get("branches"))
            cov_hint = out["branches"][0].get("coverage_hint", {})
            self.assertEqual(cov_hint.get("kind"), "if")

            msg = captured["messages"][1]["content"]
            self.assertIn("Contract branch injection context", msg)
            self.assertIn("target_missing_branches", msg)
            self.assertIn("ast_branches", msg)
            self.assertNotIn("handler_branch_hints", msg)
            self.assertNotIn("library_branch_hints", msg)


if __name__ == "__main__":
    unittest.main()
