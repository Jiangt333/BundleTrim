"""
Unit tests for target_missing_branches mapping (coverage -> recursive AST branches).
"""
import json
import os
import unittest

from llm.llm_test_generator import (
    _canonical_file_path,
    _priority_dynamic_sites_json,
    _target_missing_branches_json,
)


def _lib_ctx(lib_file: str) -> dict:
    return {
        "ast_branches": {
            "business_branches": [],
            "reachable_library_function_branches_recursive": [
                {
                    "module": "snappy.snappy",
                    "function": "compress",
                    "file": lib_file,
                    "depth": 1,
                    "branches": [
                        {
                            "line": 75,
                            "kind": "if",
                            "condition_snippet": "isinstance(data, str)",
                        }
                    ],
                }
            ],
        }
    }


class TestTargetMissingBranches(unittest.TestCase):
    def test_maps_arc_to_nearest_branch(self):
        lib = os.path.abspath("/tmp/autotrim_test_lib/snappy.py")
        ctx = _lib_ctx(lib)
        summary = {
            "enabled": True,
            "totals": {"missing_arcs": 3},
            "files": {
                lib: {
                    "missing_arcs_sample": [[75, 76]],
                    "missing_branch_lines": [75],
                }
            },
        }
        raw = _target_missing_branches_json(
            branch_summary=summary, reachable_ctx=ctx, round_idx=2
        )
        data = json.loads(raw)
        self.assertEqual(data["round"], 2)
        self.assertTrue(data["targets"])
        br = data["targets"][0]["branches"][0]
        self.assertEqual(br["line"], 75)
        self.assertEqual(br["missing_arcs"], [[75, 76]])
        self.assertEqual(br["goal"], "cover_true_false_paths")
        self.assertFalse(data["unmapped"])

    def test_unmapped_when_arc_too_far(self):
        lib = os.path.abspath("/tmp/autotrim_test_lib/far.py")
        ctx = _lib_ctx(lib)
        summary = {
            "enabled": True,
            "totals": {"missing_arcs": 1},
            "files": {
                lib: {
                    "missing_arcs_sample": [[200, 201]],
                    "missing_branch_lines": [],
                }
            },
        }
        raw = _target_missing_branches_json(
            branch_summary=summary, reachable_ctx=ctx, round_idx=3
        )
        data = json.loads(raw)
        self.assertTrue(data["unmapped"])
        self.assertEqual(data["unmapped"][0]["reason"], "arc_too_far_from_branch_line")

    def test_missing_line_without_arc_sample(self):
        lib = os.path.abspath("/tmp/autotrim_test_lib/orphan.py")
        ctx = _lib_ctx(lib)
        summary = {
            "enabled": True,
            "totals": {"missing_arcs": 0},
            "files": {
                lib: {
                    "missing_arcs_sample": [],
                    "missing_branch_lines": [75],
                }
            },
        }
        raw = _target_missing_branches_json(
            branch_summary=summary, reachable_ctx=ctx, round_idx=2
        )
        data = json.loads(raw)
        self.assertTrue(data["targets"])
        br = data["targets"][0]["branches"][0]
        self.assertEqual(br["line"], 75)
        self.assertEqual(br["missing_arcs"], [])

    def test_no_branch_summary(self):
        raw = _target_missing_branches_json(
            branch_summary=None, reachable_ctx=_lib_ctx("/x.py"), round_idx=1
        )
        data = json.loads(raw)
        self.assertEqual(data["targets"], [])

    def test_canonical_path_matches_relative_vs_absolute(self):
        # AST uses absolute path; coverage key might differ by norm — same canonical should match.
        lib_abs = os.path.abspath("/tmp/autotrim_canon/snappy.py")
        os.makedirs(os.path.dirname(lib_abs), exist_ok=True)
        try:
            open(lib_abs, "w").close()
        except OSError:
            self.skipTest("cannot create temp file")
        ctx = _lib_ctx(lib_abs)
        # Use realpath-equivalent key as in tracer output
        cov_key = _canonical_file_path(lib_abs)
        summary = {
            "enabled": True,
            "totals": {"missing_arcs": 1},
            "files": {
                cov_key: {
                    "missing_arcs_sample": [[75, 76]],
                    "missing_branch_lines": [75],
                }
            },
        }
        raw = _target_missing_branches_json(
            branch_summary=summary, reachable_ctx=ctx, round_idx=2
        )
        data = json.loads(raw)
        self.assertTrue(data["targets"])


class TestPriorityDynamicSitesCanonical(unittest.TestCase):
    def test_matches_site_file_to_coverage_by_canonical_path(self):
        lib = os.path.abspath("/tmp/autotrim_prio/site.py")
        sites = [{"file": lib, "line": 10, "uncertainty_level": "low"}]
        summary = {
            "enabled": True,
            "files": {
                _canonical_file_path(lib): {
                    "missing_branch_lines": [10],
                    "missing_arcs_sample": [],
                }
            },
        }
        out = json.loads(
            _priority_dynamic_sites_json(sites, summary, phase="additional", max_priority=5)
        )
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["line"], 10)

    def test_empty_when_no_branch_summary(self):
        lib = os.path.abspath("/tmp/autotrim_prio/nosummary.py")
        sites = [{"file": lib, "line": 1, "uncertainty_level": "low"}]
        out = json.loads(
            _priority_dynamic_sites_json(sites, None, phase="additional", max_priority=5)
        )
        self.assertEqual(out, [])

    def test_empty_when_no_line_match_no_fallback(self):
        lib = os.path.abspath("/tmp/autotrim_prio/nomatch.py")
        sites = [{"file": lib, "line": 99, "uncertainty_level": "low"}]
        summary = {
            "enabled": True,
            "files": {
                _canonical_file_path(lib): {
                    "missing_branch_lines": [10],
                    "missing_arcs_sample": [],
                }
            },
        }
        out = json.loads(
            _priority_dynamic_sites_json(sites, summary, phase="additional", max_priority=5)
        )
        self.assertEqual(out, [])

    def test_empty_when_no_missing_branch_lines_in_summary(self):
        lib = os.path.abspath("/tmp/autotrim_prio/nolines.py")
        sites = [{"file": lib, "line": 1}]
        summary = {"enabled": True, "files": {lib: {"missing_branch_lines": [], "missing_arcs_sample": []}}}
        out = json.loads(
            _priority_dynamic_sites_json(sites, summary, phase="additional", max_priority=5)
        )
        self.assertEqual(out, [])


if __name__ == "__main__":
    unittest.main()
