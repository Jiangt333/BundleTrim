import contextlib
import sys
import warnings
import itertools
import operator
import platform
pass  # [NSGD] 闲置引用被裁剪
import pytest
from hypothesis import given, settings
from hypothesis.strategies import sampled_from
from hypothesis.extra import numpy as hynp

import numpy as np
pass  # [NSGD] 闲置引用被裁剪

types = [np.bool_, np.byte, np.ubyte, np.short, np.ushort, np.intc, np.uintc,
         np.int_, np.uint, np.longlong, np.ulonglong,
         np.single, np.double, np.longdouble, np.csingle,
         np.cdouble, np.clongdouble]

floating_types = np.floating.__subclasses__()
complex_floating_types = np.complexfloating.__subclasses__()

objecty_things = [object(), None]

reasonable_operators_for_scalars = [
    operator.lt, operator.le, operator.eq, operator.ne, operator.ge,
    operator.gt, operator.add, operator.floordiv, operator.mod,
    operator.mul, operator.pow, operator.sub, operator.truediv,
]


# This compares scalarmath against ufuncs.

class TestTypes:
    pass  # [NSGD] 类体被裁剪


def check_ufunc_scalar_equivalence(op, arr1, arr2):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@settings(max_examples=10000, deadline=2000)
@given(sampled_from(reasonable_operators_for_scalars),
       hynp.arrays(dtype=hynp.scalar_dtypes(), shape=()),
       hynp.arrays(dtype=hynp.scalar_dtypes(), shape=()))
def test_array_scalar_ufunc_equivalence(op, arr1, arr2):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@given(sampled_from(reasonable_operators_for_scalars),
       hynp.scalar_dtypes(), hynp.scalar_dtypes())
def test_array_scalar_ufunc_dtypes(op, dt1, dt2):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("fscalar", [np.float16, np.float32])
def test_int_float_promotion_truediv(fscalar):
    pass  # [NSGD] 函数体被裁剪


class TestBaseMath:
    pass  # [NSGD] 类体被裁剪


class TestPower:
    pass  # [NSGD] 类体被裁剪


def floordiv_and_mod(x, y):
    pass  # [NSGD] 函数体被裁剪


def _signs(dt):
    pass  # [NSGD] 函数体被裁剪


class TestModulus:
    pass  # [NSGD] 类体被裁剪


class TestComplexDivision:
    pass  # [NSGD] 类体被裁剪


class TestConversion:
    pass  # [NSGD] 类体被裁剪


#class TestRepr:
#    def test_repr(self):
#        for t in types:
#            val = t(1197346475.0137341)
#            val_repr = repr(val)
#            val2 = eval(val_repr)
#            assert_equal( val, val2 )


class TestRepr:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑


class TestMultiply:
    pass  # [NSGD] 类体被裁剪


class TestNegative:
    pass  # [NSGD] 类体被裁剪

class TestSubtract:
    pass  # [NSGD] 类体被裁剪


class TestAbs:
    pass  # [NSGD] 类体被裁剪

class TestBitShifts:
    pass  # [NSGD] 类体被裁剪


class TestHash:
    pass  # [NSGD] 类体被裁剪


@contextlib.contextmanager
def recursionlimit(n):
    pass  # [NSGD] 函数体被裁剪


@given(sampled_from(objecty_things),
       sampled_from(reasonable_operators_for_scalars),
       sampled_from(types))
def test_operator_object_left(o, op, type_):
    pass  # [NSGD] 函数体被裁剪


@given(sampled_from(objecty_things),
       sampled_from(reasonable_operators_for_scalars),
       sampled_from(types))
def test_operator_object_right(o, op, type_):
    pass  # [NSGD] 函数体被裁剪


@given(sampled_from(reasonable_operators_for_scalars),
       sampled_from(types),
       sampled_from(types))
def test_operator_scalars(op, type1, type2):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("op", reasonable_operators_for_scalars)
@pytest.mark.parametrize("val", [None, 2**64])
def test_longdouble_inf_loop(op, val):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("op", reasonable_operators_for_scalars)
@pytest.mark.parametrize("val", [None, 2**64])
def test_clongdouble_inf_loop(op, val):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["AllInteger"])
@pytest.mark.parametrize("operation", [
        lambda min, max: max + max,
        lambda min, max: min - max,
        lambda min, max: max * max], ids=["+", "-", "*"])
def test_scalar_integer_operation_overflow(dtype, operation):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["Integer"])
@pytest.mark.parametrize("operation", [
        lambda min, neg_1: -min,
        lambda min, neg_1: abs(min),
        lambda min, neg_1: min * neg_1,
        pytest.param(lambda min, neg_1: min // neg_1,
            marks=pytest.mark.skip(reason="broken on some platforms"))],
        ids=["neg", "abs", "*", "//"])
def test_scalar_signed_integer_overflow(dtype, operation):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["UnsignedInteger"])
def test_scalar_unsigned_integer_overflow(dtype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dtype", np.typecodes["AllInteger"])
@pytest.mark.parametrize("operation", [
        lambda val, zero: val // zero,
        lambda val, zero: val % zero, ], ids=["//", "%"])
def test_scalar_integer_operation_divbyzero(dtype, operation):
    pass  # [NSGD] 函数体被裁剪


ops_with_names = [
    ("__lt__", "__gt__", operator.lt, True),
    ("__le__", "__ge__", operator.le, True),
    ("__eq__", "__eq__", operator.eq, True),
    # Note __op__ and __rop__ may be identical here:
    ("__ne__", "__ne__", operator.ne, True),
    ("__gt__", "__lt__", operator.gt, True),
    ("__ge__", "__le__", operator.ge, True),
    ("__floordiv__", "__rfloordiv__", operator.floordiv, False),
    ("__truediv__", "__rtruediv__", operator.truediv, False),
    ("__add__", "__radd__", operator.add, False),
    ("__mod__", "__rmod__", operator.mod, False),
    ("__mul__", "__rmul__", operator.mul, False),
    ("__pow__", "__rpow__", operator.pow, False),
    ("__sub__", "__rsub__", operator.sub, False),
]


@pytest.mark.parametrize(["__op__", "__rop__", "op", "cmp"], ops_with_names)
@pytest.mark.parametrize("sctype", [np.float32, np.float64, np.longdouble])
def test_subclass_deferral(sctype, __op__, __rop__, op, cmp):
    pass  # [NSGD] 函数体被裁剪


def test_longdouble_complex():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(["__op__", "__rop__", "op", "cmp"], ops_with_names)
@pytest.mark.parametrize("subtype", [float, int, complex, np.float16])
@np._no_nep50_warning()
def test_pyscalar_subclasses(subtype, __op__, __rop__, op, cmp):
    pass  # [NSGD] 函数体被裁剪
