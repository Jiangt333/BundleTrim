import inspect
import sys
import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.lib import deprecate, deprecate_with_doc
import numpy.lib.utils as utils
pass  # [NSGD] 闲置引用被裁剪


@pytest.mark.skipif(sys.flags.optimize == 2, reason="Python running -OO")
@pytest.mark.skipif(
    sys.version_info == (3, 10, 0, "candidate", 1),
    reason="Broken as of bpo-44524",
)
def test_lookfor():
    pass  # [NSGD] 函数体被裁剪


@deprecate
def old_func(self, x):
    pass  # [NSGD] 函数体被裁剪


@deprecate(message="Rather use new_func2")
def old_func2(self, x):
    pass  # [NSGD] 函数体被裁剪


def old_func3(self, x):
    pass  # [NSGD] 函数体被裁剪
new_func3 = deprecate(old_func3, old_name="old_func3", new_name="new_func3")


def old_func4(self, x):
    pass  # [NSGD] 函数体被裁剪
new_func4 = deprecate(old_func4)


def old_func5(self, x):
    pass  # [NSGD] 函数体被裁剪
new_func5 = deprecate(old_func5, message="This function is\ndeprecated.")


def old_func6(self, x):
    pass  # [NSGD] 函数体被裁剪
new_func6 = deprecate(old_func6)


@deprecate_with_doc(msg="Rather use new_func7")
def old_func7(self,x):
    pass  # [NSGD] 函数体被裁剪


def test_deprecate_decorator():
    pass  # [NSGD] 函数体被裁剪


def test_deprecate_decorator_message():
    pass  # [NSGD] 函数体被裁剪


def test_deprecate_fn():
    pass  # [NSGD] 函数体被裁剪


def test_deprecate_with_doc_decorator_message():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(sys.flags.optimize == 2, reason="-OO discards docstrings")
@pytest.mark.parametrize('old_func, new_func', [
    (old_func4, new_func4),
    (old_func5, new_func5),
    (old_func6, new_func6),
])
def test_deprecate_help_indentation(old_func, new_func):
    pass  # [NSGD] 函数体被裁剪


def _compare_docs(old_func, new_func):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(sys.flags.optimize == 2, reason="-OO discards docstrings")
def test_deprecate_preserve_whitespace():
    pass  # [NSGD] 函数体被裁剪


def test_deprecate_module():
    pass  # [NSGD] 函数体被裁剪


def test_safe_eval_nameconstant():
    pass  # [NSGD] 函数体被裁剪


class TestByteBounds:
    pass  # [NSGD] 类体被裁剪


def test_assert_raises_regex_context_manager():
    pass  # [NSGD] 函数体被裁剪


def test_info_method_heading():
    pass  # [NSGD] 函数体被裁剪
