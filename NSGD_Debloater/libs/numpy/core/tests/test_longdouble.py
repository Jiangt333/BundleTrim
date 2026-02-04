import warnings
import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.tests._locales import CommaDecimalPointLocale


LD_INFO = np.finfo(np.longdouble)
longdouble_longer_than_double = (LD_INFO.eps < np.finfo(np.double).eps)


_o = 1 + LD_INFO.eps
string_to_longdouble_inaccurate = (_o != np.longdouble(repr(_o)))
del _o


def test_scalar_extraction():
    pass  # [NSGD] 函数体被裁剪


# Conversions string -> long double

# 0.1 not exactly representable in base 2 floating point.
repr_precision = len(repr(np.longdouble(0.1)))
# +2 from macro block starting around line 842 in scalartypes.c.src.
@pytest.mark.skipif(LD_INFO.precision + 2 >= repr_precision,
                    reason="repr precision not enough to show eps")
def test_repr_roundtrip():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(string_to_longdouble_inaccurate, reason="Need strtold_l")
def test_repr_roundtrip_bytes():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(string_to_longdouble_inaccurate, reason="Need strtold_l")
@pytest.mark.parametrize("strtype", (np.str_, np.bytes_, str, bytes))
def test_array_and_stringlike_roundtrip(strtype):
    pass  # [NSGD] 函数体被裁剪


def test_bogus_string():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(string_to_longdouble_inaccurate, reason="Need strtold_l")
def test_fromstring():
    pass  # [NSGD] 函数体被裁剪


def test_fromstring_complex():
    pass  # [NSGD] 函数体被裁剪


def test_fromstring_bogus():
    pass  # [NSGD] 函数体被裁剪


def test_fromstring_empty():
    pass  # [NSGD] 函数体被裁剪


def test_fromstring_missing():
    pass  # [NSGD] 函数体被裁剪


class TestFileBased:
    pass  # [NSGD] 类体被裁剪


# Conversions long double -> string


def test_repr_exact():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(longdouble_longer_than_double, reason="BUG #2376")
@pytest.mark.skipif(string_to_longdouble_inaccurate,
                    reason="Need strtold_l")
def test_format():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(longdouble_longer_than_double, reason="BUG #2376")
@pytest.mark.skipif(string_to_longdouble_inaccurate,
                    reason="Need strtold_l")
def test_percent():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(longdouble_longer_than_double,
                    reason="array repr problem")
@pytest.mark.skipif(string_to_longdouble_inaccurate,
                    reason="Need strtold_l")
def test_array_repr():
    pass  # [NSGD] 函数体被裁剪

#
# Locale tests: scalar types formatting should be independent of the locale
#

class TestCommaDecimalPointLocale(CommaDecimalPointLocale):
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize("int_val", [
    # cases discussed in gh-10723
    # and gh-9968
    2 ** 1024, 0])
def test_longdouble_from_int(int_val):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("bool_val", [
    True, False])
def test_longdouble_from_bool(bool_val):
    pass  # [NSGD] 函数体被裁剪
