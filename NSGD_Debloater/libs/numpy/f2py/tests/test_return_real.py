import platform
import pytest
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from . import util


class TestReturnReal(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(
    platform.system() == "Darwin",
    reason="Prone to error when run with numpy/f2py/tests on mac os, "
    "but not when run in isolation",
)
@pytest.mark.skipif(
    np.dtype(np.intp).itemsize < 8,
    reason="32-bit builds are buggy"
)
class TestCReturnReal(TestReturnReal):
    pass  # [NSGD] 类体被裁剪


class TestFReturnReal(TestReturnReal):
    pass  # [NSGD] 类体被裁剪
