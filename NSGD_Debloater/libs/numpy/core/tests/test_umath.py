import platform
import warnings
import fnmatch
import itertools
import pytest
import sys
import os
import operator
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy.core.umath as ncu
pass  # [NSGD] 闲置引用被裁剪
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

UFUNCS = [obj for obj in np.core.umath.__dict__.values()
         if isinstance(obj, np.ufunc)]

UFUNCS_UNARY = [
    uf for uf in UFUNCS if uf.nin == 1
]
UFUNCS_UNARY_FP = [
    uf for uf in UFUNCS_UNARY if 'f->f' in uf.types
]

UFUNCS_BINARY = [
    uf for uf in UFUNCS if uf.nin == 2
]
UFUNCS_BINARY_ACC = [
    uf for uf in UFUNCS_BINARY if hasattr(uf, "accumulate") and uf.nout == 1
]

def interesting_binop_operands(val1, val2, dtype):
    pass  # [NSGD] 函数体被裁剪


def on_powerpc():
    pass  # [NSGD] 函数体被裁剪


def bad_arcsinh():
    pass  # [NSGD] 函数体被裁剪


class _FilterInvalids:
    pass  # [NSGD] 类体被裁剪


class TestConstants:
    pass  # [NSGD] 类体被裁剪


class TestOut:
    pass  # [NSGD] 类体被裁剪


class TestComparisons:
    pass  # [NSGD] 类体被裁剪


class TestAdd:
    pass  # [NSGD] 类体被裁剪


class TestDivision:
    pass  # [NSGD] 类体被裁剪

def floor_divide_and_remainder(x, y):
    pass  # [NSGD] 函数体被裁剪


def _signs(dt):
    pass  # [NSGD] 函数体被裁剪


class TestRemainder:
    pass  # [NSGD] 类体被裁剪


class TestDivisionIntegerOverflowsAndDivideByZero:
    pass  # [NSGD] 类体被裁剪


class TestCbrt:
    pass  # [NSGD] 类体被裁剪


class TestPower:
    pass  # [NSGD] 类体被裁剪


class TestFloat_power:
    pass  # [NSGD] 类体被裁剪


class TestLog2:
    pass  # [NSGD] 类体被裁剪


class TestExp2:
    pass  # [NSGD] 类体被裁剪


class TestLogAddExp2(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestLog:
    pass  # [NSGD] 类体被裁剪

class TestExp:
    pass  # [NSGD] 类体被裁剪

class TestSpecialFloats:
    pass  # [NSGD] 类体被裁剪

class TestFPClass:
    pass  # [NSGD] 类体被裁剪

class TestLDExp:
    pass  # [NSGD] 类体被裁剪

class TestFRExp:
    pass  # [NSGD] 类体被裁剪

# func : [maxulperror, low, high]
avx_ufuncs = {'sqrt'        :[1,  0.,   100.],
              'absolute'    :[0, -100., 100.],
              'reciprocal'  :[1,  1.,   100.],
              'square'      :[1, -100., 100.],
              'rint'        :[0, -100., 100.],
              'floor'       :[0, -100., 100.],
              'ceil'        :[0, -100., 100.],
              'trunc'       :[0, -100., 100.]}

class TestAVXUfuncs:
    pass  # [NSGD] 类体被裁剪

class TestAVXFloat32Transcendental:
    pass  # [NSGD] 类体被裁剪

class TestLogAddExp(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestLog1p:
    pass  # [NSGD] 类体被裁剪


class TestExpm1:
    pass  # [NSGD] 类体被裁剪


class TestHypot:
    pass  # [NSGD] 类体被裁剪


def assert_hypot_isnan(x, y):
    pass  # [NSGD] 函数体被裁剪


def assert_hypot_isinf(x, y):
    pass  # [NSGD] 函数体被裁剪


class TestHypotSpecialValues:
    pass  # [NSGD] 类体被裁剪


def assert_arctan2_isnan(x, y):
    pass  # [NSGD] 函数体被裁剪


def assert_arctan2_ispinf(x, y):
    pass  # [NSGD] 函数体被裁剪


def assert_arctan2_isninf(x, y):
    pass  # [NSGD] 函数体被裁剪


def assert_arctan2_ispzero(x, y):
    pass  # [NSGD] 函数体被裁剪


def assert_arctan2_isnzero(x, y):
    pass  # [NSGD] 函数体被裁剪


class TestArctan2SpecialValues:
    pass  # [NSGD] 类体被裁剪


class TestLdexp:
    pass  # [NSGD] 类体被裁剪


class TestMaximum(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestMinimum(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestFmax(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestFmin(_FilterInvalids):
    pass  # [NSGD] 类体被裁剪


class TestBool:
    pass  # [NSGD] 类体被裁剪


class TestBitwiseUFuncs:
    pass  # [NSGD] 类体被裁剪


class TestInt:
    pass  # [NSGD] 类体被裁剪


class TestFloatingPoint:
    pass  # [NSGD] 类体被裁剪


class TestDegrees:
    pass  # [NSGD] 类体被裁剪


class TestRadians:
    pass  # [NSGD] 类体被裁剪


class TestHeavside:
    pass  # [NSGD] 类体被裁剪


class TestSign:
    pass  # [NSGD] 类体被裁剪

class TestMinMax:
    pass  # [NSGD] 类体被裁剪


class TestAbsoluteNegative:
    pass  # [NSGD] 类体被裁剪


class TestPositive:
    pass  # [NSGD] 类体被裁剪


class TestSpecialMethods:
    pass  # [NSGD] 类体被裁剪


class TestChoose:
    pass  # [NSGD] 类体被裁剪


class TestRationalFunctions:
    pass  # [NSGD] 类体被裁剪


class TestRoundingFunctions:
    pass  # [NSGD] 类体被裁剪


class TestComplexFunctions:
    pass  # [NSGD] 类体被裁剪


class TestAttributes:
    pass  # [NSGD] 类体被裁剪


class TestSubclass:
    pass  # [NSGD] 类体被裁剪


class TestFrompyfunc:
    pass  # [NSGD] 类体被裁剪


def _check_branch_cut(f, x0, dx, re_sign=1, im_sign=-1, sig_zero_ok=False,
                      dtype=complex):
    pass  # [NSGD] 函数体被裁剪

def test_copysign():
    pass  # [NSGD] 函数体被裁剪

def _test_nextafter(t):
    pass  # [NSGD] 函数体被裁剪

def test_nextafter():
    pass  # [NSGD] 函数体被裁剪


def test_nextafterf():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(np.finfo(np.double) == np.finfo(np.longdouble),
                    reason="long double is same as double")
@pytest.mark.xfail(condition=platform.machine().startswith("ppc64"),
                    reason="IBM double double")
def test_nextafterl():
    pass  # [NSGD] 函数体被裁剪


def test_nextafter_0():
    pass  # [NSGD] 函数体被裁剪

def _test_spacing(t):
    pass  # [NSGD] 函数体被裁剪

def test_spacing():
    pass  # [NSGD] 函数体被裁剪

def test_spacingf():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(np.finfo(np.double) == np.finfo(np.longdouble),
                    reason="long double is same as double")
@pytest.mark.xfail(condition=platform.machine().startswith("ppc64"),
                    reason="IBM double double")
def test_spacingl():
    pass  # [NSGD] 函数体被裁剪

def test_spacing_gfortran():
    pass  # [NSGD] 函数体被裁剪

def test_nextafter_vs_spacing():
    pass  # [NSGD] 函数体被裁剪

def test_pos_nan():
    pass  # [NSGD] 函数体被裁剪

def test_reduceat():
    pass  # [NSGD] 函数体被裁剪

def test_reduceat_empty():
    pass  # [NSGD] 函数体被裁剪

def test_complex_nan_comparisons():
    pass  # [NSGD] 函数体被裁剪


def test_rint_big_int():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('ftype', [np.float32, np.float64])
def test_memoverlap_accumulate(ftype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("ufunc, dtype", [
    (ufunc, t[0])
    for ufunc in UFUNCS_BINARY_ACC
    for t in ufunc.types
    if t[-1] == '?' and t[0] not in 'DFGMmO'
])
def test_memoverlap_accumulate_cmp(ufunc, dtype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("ufunc, dtype", [
    (ufunc, t[0])
    for ufunc in UFUNCS_BINARY_ACC
    for t in ufunc.types
    if t[0] == t[1] and t[0] == t[-1] and t[0] not in 'DFGMmO?'
])
def test_memoverlap_accumulate_symmetric(ufunc, dtype):
    pass  # [NSGD] 函数体被裁剪

def test_signaling_nan_exceptions():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("arr", [
    np.arange(2),
    np.matrix([0, 1]),
    np.matrix([[0, 1], [2, 5]]),
    ])
def test_outer_subclass_preserve(arr):
    pass  # [NSGD] 函数体被裁剪

def test_outer_bad_subclass():
    pass  # [NSGD] 函数体被裁剪

def test_outer_exceeds_maxdims():
    pass  # [NSGD] 函数体被裁剪

def test_bad_legacy_ufunc_silent_errors():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('x1', [np.arange(3.0), [0.0, 1.0, 2.0]])
def test_bad_legacy_gufunc_silent_errors(x1):
    pass  # [NSGD] 函数体被裁剪
