import pytest
pass  # [NSGD] 闲置引用被裁剪
from . import util


class TestReturnInteger(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestFReturnInteger(TestReturnInteger):
    pass  # [NSGD] 类体被裁剪
