import pytest
pass  # [NSGD] 闲置引用被裁剪
from . import util


class TestReturnLogical(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestFReturnLogical(TestReturnLogical):
    pass  # [NSGD] 类体被裁剪
