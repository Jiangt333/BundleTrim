import collections.abc
import tempfile
import sys
import warnings
import operator
import io
import itertools
import functools
import ctypes
import os
import gc
import re
import weakref
import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import pathlib
import builtins
from decimal import Decimal
import mmap

import numpy as np
import numpy.core._multiarray_tests as _multiarray_tests
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


def _aligned_zeros(shape, dtype=float, order="C", align=None):
    pass  # [NSGD] 函数体被裁剪


class TestFlags:
    pass  # [NSGD] 类体被裁剪


class TestHash:
    pass  # [NSGD] 类体被裁剪


class TestAttributes:
    pass  # [NSGD] 类体被裁剪


class TestArrayConstruction:
    pass  # [NSGD] 类体被裁剪


class TestAssignment:
    pass  # [NSGD] 类体被裁剪


class TestDtypedescr:
    pass  # [NSGD] 类体被裁剪


class TestZeroRank:
    pass  # [NSGD] 类体被裁剪


class TestScalarIndexing:
    pass  # [NSGD] 类体被裁剪


class TestCreation:
    pass  # [NSGD] 类体被裁剪

class TestStructured:
    pass  # [NSGD] 类体被裁剪

class TestBool:
    pass  # [NSGD] 类体被裁剪


class TestZeroSizeFlexible:
    pass  # [NSGD] 类体被裁剪


class TestMethods:
    pass  # [NSGD] 类体被裁剪

class TestCequenceMethods:
    pass  # [NSGD] 类体被裁剪

class TestBinop:
    pass  # [NSGD] 类体被裁剪


class TestTemporaryElide:
    pass  # [NSGD] 类体被裁剪


class TestCAPI:
    pass  # [NSGD] 类体被裁剪


class TestSubscripting:
    pass  # [NSGD] 类体被裁剪


class TestPickling:
    pass  # [NSGD] 类体被裁剪


class TestFancyIndexing:
    pass  # [NSGD] 类体被裁剪


class TestStringCompare:
    pass  # [NSGD] 类体被裁剪

class TestArgmaxArgminCommon:
    pass  # [NSGD] 类体被裁剪

class TestArgmax:
    pass  # [NSGD] 类体被裁剪

class TestArgmin:
    pass  # [NSGD] 类体被裁剪

class TestMinMax:
    pass  # [NSGD] 类体被裁剪


class TestNewaxis:
    pass  # [NSGD] 类体被裁剪


class TestClip:
    pass  # [NSGD] 类体被裁剪


class TestCompress:
    pass  # [NSGD] 类体被裁剪


class TestPutmask:
    pass  # [NSGD] 类体被裁剪


class TestTake:
    pass  # [NSGD] 类体被裁剪


class TestLexsort:
    pass  # [NSGD] 类体被裁剪

class TestIO:
    pass  # [NSGD] 类体被裁剪


class TestFromBuffer:
    pass  # [NSGD] 类体被裁剪

class TestFlat:
    pass  # [NSGD] 类体被裁剪


class TestResize:
    pass  # [NSGD] 类体被裁剪


class TestRecord:
    pass  # [NSGD] 类体被裁剪

class TestView:
    pass  # [NSGD] 类体被裁剪


def _mean(a, **args):
    pass  # [NSGD] 函数体被裁剪


def _var(a, **args):
    pass  # [NSGD] 函数体被裁剪


def _std(a, **args):
    pass  # [NSGD] 函数体被裁剪


class TestStats:
    pass  # [NSGD] 类体被裁剪


class TestVdot:
    pass  # [NSGD] 类体被裁剪


class TestDot:
    pass  # [NSGD] 类体被裁剪


class MatmulCommon:
    pass  # [NSGD] 类体被裁剪


class TestMatmul(MatmulCommon):
    pass  # [NSGD] 类体被裁剪


class TestMatmulOperator(MatmulCommon):
    pass  # [NSGD] 类体被裁剪

def test_matmul_inplace():
    pass  # [NSGD] 函数体被裁剪

def test_matmul_axes():
    pass  # [NSGD] 函数体被裁剪


class TestInner:
    pass  # [NSGD] 类体被裁剪


class TestChoose:
    pass  # [NSGD] 类体被裁剪


class TestRepeat:
    pass  # [NSGD] 类体被裁剪


# TODO: test for multidimensional
NEIGH_MODE = {'zero': 0, 'one': 1, 'constant': 2, 'circular': 3, 'mirror': 4}


@pytest.mark.parametrize('dt', [float, Decimal], ids=['float', 'object'])
class TestNeighborhoodIter:
    pass  # [NSGD] 类体被裁剪


# Test stacking neighborhood iterators
class TestStackedNeighborhoodIter:
    pass  # [NSGD] 类体被裁剪

class TestWarnings:
    pass  # [NSGD] 类体被裁剪


class TestMinScalarType:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 闲置引用被裁剪


class TestPEP3118Dtype:
    pass  # [NSGD] 类体被裁剪


class TestNewBufferProtocol:
    pass  # [NSGD] 类体被裁剪


class TestArrayCreationCopyArgument(object):
    pass  # [NSGD] 类体被裁剪


class TestArrayAttributeDeletion:
    pass  # [NSGD] 类体被裁剪


class TestArrayInterface():
    pass  # [NSGD] 类体被裁剪

def test_interface_no_shape():
    pass  # [NSGD] 函数体被裁剪


def test_array_interface_itemsize():
    pass  # [NSGD] 函数体被裁剪


def test_array_interface_empty_shape():
    pass  # [NSGD] 函数体被裁剪

def test_array_interface_offset():
    pass  # [NSGD] 函数体被裁剪

def test_array_interface_unicode_typestr():
    pass  # [NSGD] 函数体被裁剪

def test_flat_element_deletion():
    pass  # [NSGD] 函数体被裁剪


def test_scalar_element_deletion():
    pass  # [NSGD] 函数体被裁剪


class TestMapIter:
    pass  # [NSGD] 类体被裁剪


class TestAsCArray:
    pass  # [NSGD] 类体被裁剪


class TestConversion:
    pass  # [NSGD] 类体被裁剪


class TestWhere:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑


class TestHashing:
    pass  # [NSGD] 类体被裁剪


class TestArrayPriority:
    pass  # [NSGD] 类体被裁剪


class TestBytestringArrayNonzero:
    pass  # [NSGD] 类体被裁剪


class TestUnicodeEncoding:
    pass  # [NSGD] 类体被裁剪


class TestUnicodeArrayNonzero:
    pass  # [NSGD] 类体被裁剪


class TestFormat:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 闲置引用被裁剪

class TestCTypes:
    pass  # [NSGD] 类体被裁剪


class TestWritebackIfCopy:
    pass  # [NSGD] 类体被裁剪


class TestArange:
    pass  # [NSGD] 类体被裁剪


class TestArrayFinalize:
    pass  # [NSGD] 类体被裁剪


def test_orderconverter_with_nonASCII_unicode_ordering():
    pass  # [NSGD] 函数体被裁剪


def test_equal_override():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    ["fun", "npfun"],
    [
        (_multiarray_tests.npy_cabs, np.absolute),
        (_multiarray_tests.npy_carg, np.angle)
    ]
)
@pytest.mark.parametrize("x", [1, np.inf, -np.inf, np.nan])
@pytest.mark.parametrize("y", [1, np.inf, -np.inf, np.nan])
@pytest.mark.parametrize("test_dtype", np.complexfloating.__subclasses__())
def test_npymath_complex(fun, npfun, x, y, test_dtype):
    pass  # [NSGD] 函数体被裁剪


def test_npymath_real():
    pass  # [NSGD] 函数体被裁剪

def test_uintalignment_and_alignment():
    pass  # [NSGD] 函数体被裁剪

class TestAlignment:
    pass  # [NSGD] 类体被裁剪

def test_getfield():
    pass  # [NSGD] 函数体被裁剪


class TestViewDtype:
    pass  # [NSGD] 类体被裁剪


# Test various array sizes that hit different code paths in quicksort-avx512
@pytest.mark.parametrize("N", [8, 16, 24, 32, 48, 64, 96, 128, 151, 191,
                               256, 383, 512, 1023, 2047])
def test_sort_float(N):
    pass  # [NSGD] 函数体被裁剪


def test_sort_int():
    pass  # [NSGD] 函数体被裁剪


def test_sort_uint():
    pass  # [NSGD] 函数体被裁剪
