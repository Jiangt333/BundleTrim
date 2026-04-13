"""
PackageEntrySlimmer incremental mode: coverage-protected pkg-internal imports
and per-step oracle.
"""

import os
import subprocess
import sys
import tempfile
import unittest

# Repo root on path so `core` resolves
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.symbol_graph import LibrarySymbolGraph  # noqa: E402
from core.package_slimmer import PackageEntrySlimmer  # noqa: E402


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class TestPackageEntrySlimmerIncremental(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pkg_slim_")
        self._old_inc = os.environ.get("AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL")

    def tearDown(self):
        if self._old_inc is None:
            os.environ.pop("AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL", None)
        else:
            os.environ["AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL"] = self._old_inc
        self._old_inc = os.environ.get("AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL")
        os.environ["AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL"] = "1"

    def tearDown(self):
        if self._old_inc is None:
            os.environ.pop("AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL", None)
        else:
            os.environ["AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL"] = self._old_inc

    def _oracle_factory(self, parent_on_syspath: str):
        def oracle():
            code = (
                "import sys; "
                f"sys.path.insert(0, {parent_on_syspath!r}); "
                "import mypkg; "
                "assert mypkg.x == 42"
            )
            try:
                ret = subprocess.run(
                    [sys.executable, "-c", code],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=parent_on_syspath,
                )
                ok = ret.returncode == 0
                detail = {
                    "exception_type": "subprocess" if not ok else "",
                    "traceback_first_frame": "",
                    "reason_snippet": (ret.stderr or "")[:2000],
                }
                return ok, detail
            except subprocess.TimeoutExpired:
                return False, {
                    "exception_type": "TimeoutExpired",
                    "traceback_first_frame": "",
                    "reason_snippet": "timeout",
                }

        return oracle

    def test_covered_pkg_import_not_removed_unused_importfrom_trimmed(self):
        """
        mypkg/__init__.py:
          import mypkg.reg          # line 1 — covered → never remove
          from mypkg.api import x, y  # y unused → removed incrementally
        """
        os.environ["AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL"] = "1"
        parent = self.tmp
        lib = os.path.join(parent, "mypkg")
        os.makedirs(lib, exist_ok=True)
        init_path = os.path.join(lib, "__init__.py")
        _write(
            init_path,
            "import mypkg.reg\nfrom mypkg.api import x, y\n",
        )
        _write(
            os.path.join(lib, "reg.py"),
            "SIDE = 42\n",
        )
        _write(
            os.path.join(lib, "api.py"),
            "from mypkg.reg import SIDE\nx = SIDE\ny = 0\n",
        )

        init_abs = os.path.abspath(init_path)
        covered_lines_map = {init_abs: {1}}
        target_usage = {"mypkg": {"x"}}
        pre_graph = LibrarySymbolGraph(
            [lib],
            covered_lines_map,
            target_usage,
        )

        slim = PackageEntrySlimmer(
            [lib],
            target_usage,
            pre_graph,
            validate_callback=self._oracle_factory(parent),
            logger=__import__("logging").getLogger("test_pkg_slim"),
            covered_lines_map=covered_lines_map,
        )
        slim.slim()

        with open(init_path, encoding="utf-8") as f:
            out = f.read()
        self.assertIn("import mypkg.reg", out)
        self.assertNotIn(", y", out)
        self.assertIn("x", out)

        ok, _ = self._oracle_factory(parent)()
        self.assertTrue(ok, "oracle must pass after slimming")

    def test_fast_mode_fallback_preserves_covered_side_effect_import(self):
        os.environ.pop("AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL", None)
        parent = self.tmp
        lib = os.path.join(parent, "mypkg")
        os.makedirs(lib, exist_ok=True)
        init_path = os.path.join(lib, "__init__.py")
        _write(
            init_path,
            "import mypkg.reg\nfrom mypkg.api import x, y\n",
        )
        _write(
            os.path.join(lib, "reg.py"),
            "import builtins\nbuiltins._mypkg_ready = True\n",
        )
        _write(
            os.path.join(lib, "api.py"),
            "x = 42\ny = 0\n",
        )

        def oracle():
            code = (
                "import sys; import builtins; "
                f"sys.path.insert(0, {parent!r}); "
                "import mypkg; "
                "assert mypkg.x == 42; "
                "assert getattr(builtins, '_mypkg_ready', False)"
            )
            ret = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=parent,
            )
            return ret.returncode == 0, {
                "exception_type": "subprocess" if ret.returncode else "",
                "traceback_first_frame": "",
                "reason_snippet": (ret.stderr or "")[:2000],
            }

        init_abs = os.path.abspath(init_path)
        covered_lines_map = {init_abs: {1}}
        target_usage = {"mypkg": {"x"}}
        pre_graph = LibrarySymbolGraph([lib], covered_lines_map, target_usage)
        slim = PackageEntrySlimmer(
            [lib],
            target_usage,
            pre_graph,
            validate_callback=oracle,
            logger=__import__("logging").getLogger("test_pkg_slim"),
            covered_lines_map=covered_lines_map,
        )
        slim.slim()

        with open(init_path, encoding="utf-8") as f:
            out = f.read()
        self.assertIn("import mypkg.reg", out)
        self.assertIn("from .api import x", out)


if __name__ == "__main__":
    unittest.main()
