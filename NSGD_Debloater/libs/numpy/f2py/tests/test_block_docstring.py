import sys
import pytest
from . import util
pass  # [NSGD] 闲置引用被裁剪


class TestBlockDocString(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
