import operator

import numpy as np
from numpy import ndarray, 
import numpy.core.umath as umath
import numpy.testing
from numpy.testing import (
    assert_, 
    )
from .core import nomask, masked, 

__all__masked = [
    'almost', 'approx', 'assert_almost_equal', 'assert_array_almost_equal',
    'assert_array_approx_equal', 'assert_array_compare',
    'assert_array_equal', 'assert_array_less', 'assert_close',
    'assert_equal', 'assert_equal_records', 'assert_mask_equal',
    'assert_not_equal', 'fail_if_array_equal',
    ]
pass  # [NSGD] 闲置引用被裁剪
__some__from_testing = [
    'TestCase', 'assert_', 'assert_allclose', 'assert_array_almost_equal_nulp',
    'assert_raises'
    ]

__all__ = __all__masked + __some__from_testing


def approx(a, b, fill_value=True, rtol=1e-5, atol=1e-8):
    pass  # [NSGD] 函数体被裁剪


def almost(a, b, decimal=6, fill_value=True):
    pass  # [NSGD] 函数体被裁剪


def _assert_equal_on_sequences(actual, desired, err_msg=''):
    pass  # [NSGD] 函数体被裁剪


def assert_equal_records(a, b):
    pass  # [NSGD] 函数体被裁剪


def assert_equal(actual, desired, err_msg=''):
    pass  # [NSGD] 函数体被裁剪


def fail_if_equal(actual, desired, err_msg='',):
    pass  # [NSGD] 函数体被裁剪


assert_not_equal = fail_if_equal


def assert_almost_equal(actual, desired, decimal=7, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


assert_close = assert_almost_equal


def assert_array_compare(comparison, x, y, err_msg='', verbose=True, header='',
                         fill_value=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_equal(x, y, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def fail_if_array_equal(x, y, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_approx_equal(x, y, decimal=6, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_almost_equal(x, y, decimal=6, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_less(x, y, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_mask_equal(m1, m2, err_msg=''):
    pass  # [NSGD] 函数体被裁剪
