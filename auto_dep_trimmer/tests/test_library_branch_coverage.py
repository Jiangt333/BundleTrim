"""Tests for library branch hints, branch coverage hint builder, and ast_event_summary export."""

import json
import os
import tempfile
import unittest

from analysis.ast_event_summary import collect_branch_hints_from_stmts, build_summary
from analysis.library_branch_hints import collect_library_branch_hints, collect_library_function_catalog
from analysis.library_branch_report import build_branch_coverage_hint


class TestCollectBranchHintsFromStmts(unittest.TestCase):
    def test_if_snippet(self):
        src = "def f():\n    if x > 100:\n        return 1\n    return 0\n"
        tree = __import__("ast").parse(src)
        fn = tree.body[0]
        hints = collect_branch_hints_from_stmts(src, fn.body)
        kinds = [h["kind"] for h in hints]
        self.assertIn("if", kinds)
        self.assertTrue(any("100" in h.get("snippet", "") for h in hints if h["kind"] == "if"))


class TestLibraryBranchHints(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("AUTO_TRIMMER_LIB_BRANCH_HINTS")
        os.environ["AUTO_TRIMMER_LIB_BRANCH_HINTS"] = "1"

    def tearDown(self):
        if self._old is None:
            os.environ.pop("AUTO_TRIMMER_LIB_BRANCH_HINTS", None)
        else:
            os.environ["AUTO_TRIMMER_LIB_BRANCH_HINTS"] = self._old

    def test_static_hints_from_from_import_call(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "mypkg")
            os.makedirs(pkg, exist_ok=True)
            impl = os.path.join(pkg, "impl.py")
            with open(impl, "w", encoding="utf-8") as f:
                f.write(
                    "def process_large(x):\n"
                    "    if x > 100:\n"
                    "        return x * 2\n"
                    "    return x + 1\n"
                )
            init_py = os.path.join(pkg, "__init__.py")
            with open(init_py, "w", encoding="utf-8") as f:
                f.write("from .impl import process_large\n")

            lam = os.path.join(td, "lambda.py")
            with open(lam, "w", encoding="utf-8") as f:
                f.write(
                    "from mypkg import process_large\n"
                    "def handler(event, context=None):\n"
                    "    v = event.get('v', 0)\n"
                    "    process_large(v)\n"
                )

            hints = collect_library_branch_hints(lam, [pkg])
            self.assertTrue(hints, "expected at least one library branch hint")
            if_snippets = [h["snippet"] for h in hints if h.get("kind") == "if"]
            self.assertTrue(any("100" in s for s in if_snippets), if_snippets)

    def test_function_catalog_scope_and_source_excerpt(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "mylib")
            os.makedirs(pkg, exist_ok=True)
            with open(os.path.join(pkg, "tools.py"), "w", encoding="utf-8") as f:
                f.write(
                    "def direct(v):\n"
                    "    if v > 0:\n"
                    "        return 1\n"
                    "    return 0\n"
                    "\n"
                    "def not_called(x):\n"
                    "    if x == 9:\n"
                    "        return 9\n"
                    "    return x\n"
                )
            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as f:
                f.write("from .tools import direct, not_called\n")
            lam = os.path.join(td, "lambda.py")
            with open(lam, "w", encoding="utf-8") as f:
                f.write(
                    "from mylib import direct\n"
                    "def handler(event, context=None):\n"
                    "    return direct(event.get('v', 0))\n"
                )
            catalog = collect_library_function_catalog(lam, [pkg])
            self.assertTrue(catalog)
            quals = [x.get("qualname") for x in catalog]
            self.assertTrue(any("direct" in str(q) for q in quals), quals)
            self.assertFalse(any("not_called" in str(q) for q in quals), quals)
            first = catalog[0]
            self.assertIn("source_excerpt", first)
            self.assertIn("1:", first.get("source_excerpt", ""))
            self.assertTrue(first.get("branch_hints"))


class TestBranchCoverageHint(unittest.TestCase):
    def test_empty(self):
        h = build_branch_coverage_hint(None)
        self.assertFalse(h["branch_trace_enabled"])

    def test_with_samples(self):
        summary = {
            "enabled": True,
            "files": {
                "/abs/pkg/mod.py": {
                    "n_missing_branches": 2,
                    "missing_arcs_sample": [[10, 11], [10, 12]],
                }
            },
            "totals": {"files_measured": 1, "files_with_missing_branches": 1, "missing_arcs": 2},
        }
        h = build_branch_coverage_hint(summary)
        self.assertTrue(h["branch_trace_enabled"])
        self.assertEqual(h["total_missing_branch_arcs"], 2)
        self.assertTrue(h["samples"])


class TestBuildSummaryUnchanged(unittest.TestCase):
    def test_handler_branch_hints(self):
        src = (
            "def handler(event):\n"
            "    if event['a']:\n"
            "        return 1\n"
            "    return 0\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            path = f.name
        try:
            s = build_summary(path, handler_name="handler")
            self.assertEqual(s.get("error"), None)
            self.assertTrue(any(h.get("kind") == "if" for h in s.get("branch_hints") or []))
        finally:
            os.unlink(path)

    def test_short_circuit_hint(self):
        src = (
            "def handler(event):\n"
            "    if event.get('a') and event.get('b'):\n"
            "        return 1\n"
            "    return 0\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(src)
            path = f.name
        try:
            s = build_summary(path, handler_name="handler")
            kinds = [h.get("kind") for h in s.get("branch_hints") or []]
            self.assertIn("short_circuit", kinds)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
