import os
import tempfile
import unittest

from core.tracer import build_branch_summary_and_covered_lines_from_coverage_json


class TestTracerCoverageJsonFallback(unittest.TestCase):
    def test_build_branch_summary_has_enabled_and_missing_samples(self):
        with tempfile.TemporaryDirectory() as td:
            lib_dir = os.path.join(td, "snappy")
            os.makedirs(lib_dir, exist_ok=True)

            # Minimal shape similar to coverage.py json report.
            coverage_json = {
                "files": {
                    "snappy/snappy.py": {
                        "executed_lines": [1, 2, 3],
                        "summary": {"num_branches": 2, "missing_branches": 1},
                        "missing_branches": [[10, 11]],
                    },
                    "other.py": {
                        "executed_lines": [99],
                        "summary": {"num_branches": 1, "missing_branches": 1},
                        "missing_branches": [[5, 6]],
                    },
                }
            }

            covered, branch_summary = (
                build_branch_summary_and_covered_lines_from_coverage_json(
                    coverage_json=coverage_json,
                    library_paths=[lib_dir],
                    script_dir=td,
                )
            )

            abs_file = os.path.abspath(os.path.join(td, "snappy", "snappy.py"))
            self.assertIn(abs_file, covered)
            self.assertEqual(covered[abs_file], {1, 2, 3})

            self.assertTrue(branch_summary.get("enabled"))
            self.assertIn(abs_file, branch_summary.get("files", {}))
            info = branch_summary["files"][abs_file]
            self.assertEqual(info["n_branches"], 2)
            self.assertEqual(info["n_missing_branches"], 1)
            self.assertEqual(info["missing_arcs_sample"], [[10, 11]])
            self.assertEqual(info["missing_branch_lines"], [10])


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest

from core.tracer import build_branch_summary_and_covered_lines_from_coverage_json


class TestTracerCoverageJsonConversion(unittest.TestCase):
    def test_build_branch_summary_from_coverage_json(self):
        with tempfile.TemporaryDirectory() as td:
            lib_dir = os.path.join(td, "snappy")
            os.makedirs(lib_dir, exist_ok=True)

            coverage_json = {
                "files": {
                    # coverage.py json reports relative keys (typically relative to script_dir)
                    "snappy/snappy.py": {
                        "executed_lines": [1, 2, 3],
                        "summary": {
                            "num_branches": 2,
                            "missing_branches": 1,
                        },
                        "missing_branches": [[10, 11]],
                    },
                    # outside of library_paths should be ignored
                    "other.py": {
                        "executed_lines": [99],
                        "summary": {
                            "num_branches": 1,
                            "missing_branches": 1,
                        },
                        "missing_branches": [[5, 6]],
                    },
                }
            }

            covered, branch_summary = (
                build_branch_summary_and_covered_lines_from_coverage_json(
                    coverage_json=coverage_json,
                    library_paths=[lib_dir],
                    script_dir=td,
                )
            )

            abs_file = os.path.abspath(os.path.join(td, "snappy", "snappy.py"))
            self.assertIn(abs_file, covered)
            self.assertEqual(covered[abs_file], {1, 2, 3})

            self.assertIn("enabled", branch_summary)
            self.assertTrue(branch_summary["enabled"])
            self.assertIn(abs_file, branch_summary["files"])

            info = branch_summary["files"][abs_file]
            self.assertEqual(info["n_branches"], 2)
            self.assertEqual(info["n_missing_branches"], 1)
            self.assertEqual(info["missing_arcs_sample"], [[10, 11]])
            self.assertEqual(info["missing_branch_lines"], [10])

            # "other.py" should not be in the result since it's outside lib_dir.
            other_abs = os.path.abspath(os.path.join(td, "other.py"))
            self.assertNotIn(other_abs, branch_summary["files"])


if __name__ == "__main__":
    unittest.main()

