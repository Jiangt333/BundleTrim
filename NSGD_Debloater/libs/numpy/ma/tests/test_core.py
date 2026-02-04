# pylint: disable-msg=W0400,W0511,W0611,W0612,W0614,R0201,E1102
__author__ = "Pierre GF Gerard-Marchant"

import sys
import warnings
import operator
import itertools
import textwrap
import pytest
pass  # [NSGD] 闲置引用被裁剪


import numpy as np
import numpy.ma.core
import numpy.core.fromnumeric as fromnumeric
import numpy.core.umath as umath
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

pi = np.pi


suppress_copy_mask_on_assignment = suppress_warnings()
suppress_copy_mask_on_assignment.filter(
    numpy.ma.core.MaskedArrayFutureWarning,
    "setting an item on a masked array which has a shared mask will not copy")


# For parametrized numeric testing
num_dts = [np.dtype(dt_) for dt_ in '?bhilqBHILQefdgFD']
num_ids = [dt_.char for dt_ in num_dts]


class TestMaskedArray:
    pass  # [NSGD] 类体被裁剪


class TestMaskedArrayArithmetic:
    pass  # [NSGD] 类体被裁剪


class TestMaskedArrayAttributes:
    pass  # [NSGD] 类体被裁剪


class TestFillingValues:
    pass  # [NSGD] 类体被裁剪


class TestUfuncs:
    pass  # [NSGD] 类体被裁剪

class TestMaskedArrayInPlaceArithmetic:
    pass  # [NSGD] 类体被裁剪


class TestMaskedArrayMethods:
    pass  # [NSGD] 类体被裁剪


class TestMaskedArrayMathMethods:
    pass  # [NSGD] 类体被裁剪

class TestMaskedArrayMathMethodsComplex:
    pass  # [NSGD] 类体被裁剪


class TestMaskedArrayFunctions:
    pass  # [NSGD] 类体被裁剪


class TestMaskedFields:
    pass  # [NSGD] 类体被裁剪


class TestMaskedObjectArray:
    pass  # [NSGD] 类体被裁剪


class TestMaskedView:
    pass  # [NSGD] 类体被裁剪


class TestOptionalArgs:
    pass  # [NSGD] 类体被裁剪


class TestMaskedConstant:
    pass  # [NSGD] 类体被裁剪


class TestMaskedWhereAliases:
    pass  # [NSGD] 类体被裁剪


def test_masked_array():
    pass  # [NSGD] 函数体被裁剪

def test_masked_array_no_copy():
    pass  # [NSGD] 函数体被裁剪

def test_append_masked_array():
    pass  # [NSGD] 函数体被裁剪


def test_append_masked_array_along_axis():
    pass  # [NSGD] 函数体被裁剪

def test_default_fill_value_complex():
    pass  # [NSGD] 函数体被裁剪


def test_ufunc_with_output():
    pass  # [NSGD] 函数体被裁剪


def test_ufunc_with_out_varied():
    pass  # [NSGD] 函数体被裁剪


def test_astype_mask_ordering():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('dt1', num_dts, ids=num_ids)
@pytest.mark.parametrize('dt2', num_dts, ids=num_ids)
@pytest.mark.filterwarnings('ignore::numpy.ComplexWarning')
def test_astype_basic(dt1, dt2):
    pass  # [NSGD] 函数体被裁剪


def test_fieldless_void():
    pass  # [NSGD] 函数体被裁剪


def test_mask_shape_assignment_does_not_break_masked():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(sys.flags.optimize > 1,
                    reason="no docstrings present to inspect when PYTHONOPTIMIZE/Py_OptimizeFlag > 1")
def test_doc_note():
    pass  # [NSGD] 函数体被裁剪
