import sys

import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.tests._locales import CommaDecimalPointLocale
pass  # [NSGD] 闲置引用被裁剪

_REF = {np.inf: 'inf', -np.inf: '-inf', np.nan: 'nan'}


@pytest.mark.parametrize('tp', [np.float32, np.double, np.longdouble])
def test_float_types(tp):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('tp', [np.float32, np.double, np.longdouble])
def test_nan_inf_float(tp):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('tp', [np.complex64, np.cdouble, np.clongdouble])
def test_complex_types(tp):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('dtype', [np.complex64, np.cdouble, np.clongdouble])
def test_complex_inf_nan(dtype):
    pass  # [NSGD] 函数体被裁剪


# print tests
def _test_redirected_print(x, tp, ref=None):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('tp', [np.float32, np.double, np.longdouble])
def test_float_type_print(tp):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('tp', [np.complex64, np.cdouble, np.clongdouble])
def test_complex_type_print(tp):
    pass  # [NSGD] 函数体被裁剪


def test_scalar_format():
    pass  # [NSGD] 函数体被裁剪


#
# Locale tests: scalar types formatting should be independent of the locale
#

class TestCommaDecimalPointLocale(CommaDecimalPointLocale):
    pass  # [NSGD] 类体被裁剪
