import numpy as np
import pytest
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import (
        IS_WASM
        )
import threading
import queue


def fft1(x):
    pass  # [NSGD] 函数体被裁剪


class TestFFTShift:
    pass  # [NSGD] 类体被裁剪


class TestFFT1D:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize(
        "dtype",
        [np.float32, np.float64, np.complex64, np.complex128])
@pytest.mark.parametrize("order", ["F", 'non-contiguous'])
@pytest.mark.parametrize(
        "fft",
        [np.fft.fft, np.fft.fft2, np.fft.fftn,
         np.fft.ifft, np.fft.ifft2, np.fft.ifftn])
def test_fft_with_order(dtype, order, fft):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="Cannot start thread")
class TestFFTThreadSafe:
    pass  # [NSGD] 类体被裁剪
