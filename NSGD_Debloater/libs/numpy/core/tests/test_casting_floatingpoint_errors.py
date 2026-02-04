import pytest
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import IS_WASM
import numpy as np


def values_and_dtypes():
    pass  # [NSGD] 函数体被裁剪


def check_operations(dtype, value):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(IS_WASM, reason="no wasm fp exception support")
@pytest.mark.parametrize(["value", "dtype"], values_and_dtypes())
@pytest.mark.filterwarnings("ignore::numpy.ComplexWarning")
def test_floatingpoint_errors_casting(dtype, value):
    pass  # [NSGD] 函数体被裁剪

