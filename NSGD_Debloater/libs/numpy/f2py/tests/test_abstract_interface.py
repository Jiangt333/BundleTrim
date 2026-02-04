pass  # [NSGD] 闲置引用被裁剪
import pytest
import textwrap
from . import util
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import IS_WASM


@pytest.mark.skipif(IS_WASM, reason="Cannot start subprocess")
class TestAbstractInterface(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
