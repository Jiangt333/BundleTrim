import itertools
import contextlib
import operator
import pytest

import numpy as np
import numpy.core._multiarray_tests as mt
pass  # [NSGD] 闲置引用被裁剪


INT64_MAX = np.iinfo(np.int64).max
INT64_MIN = np.iinfo(np.int64).min
INT64_MID = 2**32

# int128 is not two's complement, the sign bit is separate
INT128_MAX = 2**128 - 1
INT128_MIN = -INT128_MAX
INT128_MID = 2**64

INT64_VALUES = (
    [INT64_MIN + j for j in range(20)] +
    [INT64_MAX - j for j in range(20)] +
    [INT64_MID + j for j in range(-20, 20)] +
    [2*INT64_MID + j for j in range(-20, 20)] +
    [INT64_MID//2 + j for j in range(-20, 20)] +
    list(range(-70, 70))
)

INT128_VALUES = (
    [INT128_MIN + j for j in range(20)] +
    [INT128_MAX - j for j in range(20)] +
    [INT128_MID + j for j in range(-20, 20)] +
    [2*INT128_MID + j for j in range(-20, 20)] +
    [INT128_MID//2 + j for j in range(-20, 20)] +
    list(range(-70, 70)) +
    [False]  # negative zero
)

INT64_POS_VALUES = [x for x in INT64_VALUES if x > 0]


@contextlib.contextmanager
def exc_iter(*args):
    pass  # [NSGD] 函数体被裁剪


def test_safe_binop():
    pass  # [NSGD] 函数体被裁剪


def test_to_128():
    pass  # [NSGD] 函数体被裁剪


def test_to_64():
    pass  # [NSGD] 函数体被裁剪


def test_mul_64_64():
    pass  # [NSGD] 函数体被裁剪


def test_add_128():
    pass  # [NSGD] 函数体被裁剪


def test_sub_128():
    pass  # [NSGD] 函数体被裁剪


def test_neg_128():
    pass  # [NSGD] 函数体被裁剪


def test_shl_128():
    pass  # [NSGD] 函数体被裁剪


def test_shr_128():
    pass  # [NSGD] 函数体被裁剪


def test_gt_128():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
def test_divmod_128_64():
    pass  # [NSGD] 函数体被裁剪


def test_floordiv_128_64():
    pass  # [NSGD] 函数体被裁剪


def test_ceildiv_128_64():
    pass  # [NSGD] 函数体被裁剪
