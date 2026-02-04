import pickle
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

@pytest.fixture(scope='module',
                params=(np.bool_, np.int8, np.int16, np.int32, np.int64,
                        np.uint8, np.uint16, np.uint32, np.uint64))
def dtype(request):
    pass  # [NSGD] 函数体被裁剪


def params_0(f):
    pass  # [NSGD] 函数体被裁剪


def params_1(f, bounded=False):
    pass  # [NSGD] 函数体被裁剪


def comp_state(state1, state2):
    pass  # [NSGD] 函数体被裁剪


def warmup(rg, n=None):
    pass  # [NSGD] 函数体被裁剪


class RNG:
    pass  # [NSGD] 类体被裁剪


class TestMT19937(RNG):
    pass  # [NSGD] 类体被裁剪


class TestPhilox(RNG):
    pass  # [NSGD] 类体被裁剪


class TestSFC64(RNG):
    pass  # [NSGD] 类体被裁剪


class TestPCG64(RNG):
    pass  # [NSGD] 类体被裁剪


class TestPCG64DXSM(RNG):
    pass  # [NSGD] 类体被裁剪


class TestDefaultRNG(RNG):
    pass  # [NSGD] 类体被裁剪
