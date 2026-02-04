import os
import pytest
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from . import util


def get_docdir():
    pass  # [NSGD] 函数体被裁剪


pytestmark = pytest.mark.skipif(
    not os.path.isdir(get_docdir()),
    reason=('Could not find f2py documentation sources'
            f' ({get_docdir()} does not exists)'))


def _path(*a):
    pass  # [NSGD] 函数体被裁剪


class TestDocAdvanced(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
