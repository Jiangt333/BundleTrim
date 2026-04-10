"""Unit tests for core.dead_code_elim."""

import ast
import unittest

from core.dead_code_elim import _FunctionDCE


class TestDeadCodeElim(unittest.TestCase):
    def _dce_func_src(self, src: str) -> str:
        tree = ast.parse(src)
        fn = tree.body[0]
        assert isinstance(fn, ast.FunctionDef)
        dce = _FunctionDCE("/tmp/x.py", fn)
        dce.apply()
        mod = ast.Module(body=[fn], type_ignores=[])
        ast.fix_missing_locations(mod)
        return ast.unparse(mod).strip()

    def test_unreachable_after_return(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    return 1\n"
            "    x = 2\n"
            "    return x\n"
        )
        self.assertNotIn("x = 2", out)
        self.assertIn("return 1", out)

    def test_if_false_branch(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    if False:\n"
            "        x = 1\n"
            "    return 0\n"
        )
        self.assertNotIn("x = 1", out)

    def test_while_false_keeps_else(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    while False:\n"
            "        x = 1\n"
            "    else:\n"
            "        y = 2\n"
            "    return y\n"
        )
        self.assertNotIn("x = 1", out)
        self.assertIn("y = 2", out)

    def test_redundant_assign(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    a = 1\n"
            "    a = 2\n"
            "    return a\n"
        )
        self.assertNotIn("a = 1", out)
        self.assertIn("return a", out)

    def test_assert_true_removed(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    assert True\n"
            "    return 1\n"
        )
        self.assertNotIn("assert", out)

    def test_literal_expr_removed(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    42\n"
            "    return 0\n"
        )
        self.assertNotIn("42", out)

    def test_literal_only_function_keeps_pass(self) -> None:
        out = self._dce_func_src(
            "def f():\n"
            "    42\n"
        )
        self.assertIn("pass", out)


if __name__ == "__main__":
    unittest.main()
