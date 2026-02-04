import sys
import operator
import pytest
import ctypes
import gc
import types
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import (
    HAS_REFCOUNT,
    )
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import random

import hypothesis
pass  # [NSGD] 闲置引用被裁剪



def assert_dtype_equal(a, b):
    pass  # [NSGD] 函数体被裁剪

def assert_dtype_not_equal(a, b):
    pass  # [NSGD] 函数体被裁剪

class TestBuiltin:
    pass  # [NSGD] 类体被裁剪


class TestRecord:
    pass  # [NSGD] 类体被裁剪


class TestSubarray:
    pass  # [NSGD] 类体被裁剪


def iter_struct_object_dtypes():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
class TestStructuredObjectRefcounting:
    pass  # [NSGD] 类体被裁剪


class TestStructuredDtypeSparseFields:
    pass  # [NSGD] 类体被裁剪


class TestMonsterType:
    pass  # [NSGD] 类体被裁剪


class TestMetadata:
    pass  # [NSGD] 类体被裁剪

class TestString:
    pass  # [NSGD] 类体被裁剪


class TestDtypeAttributeDeletion:
    pass  # [NSGD] 类体被裁剪


class TestDtypeAttributes:
    pass  # [NSGD] 类体被裁剪

class TestDTypeMakeCanonical:
    pass  # [NSGD] 类体被裁剪


class TestPickling:
    pass  # [NSGD] 类体被裁剪


class TestPromotion:
    pass  # [NSGD] 类体被裁剪


def test_rational_dtype():
    pass  # [NSGD] 函数体被裁剪


def test_dtypes_are_true():
    pass  # [NSGD] 函数体被裁剪


def test_invalid_dtype_string():
    pass  # [NSGD] 函数体被裁剪


def test_keyword_argument():
    pass  # [NSGD] 函数体被裁剪


def test_ulong_dtype():
    pass  # [NSGD] 函数体被裁剪


class TestFromDTypeAttribute:
    pass  # [NSGD] 类体被裁剪


class TestDTypeClasses:
    pass  # [NSGD] 类体被裁剪


class TestFromCTypes:
    pass  # [NSGD] 类体被裁剪


class TestUserDType:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(sys.version_info < (3, 9), reason="Requires python 3.9")
class TestClassGetItem:
    pass  # [NSGD] 类体被裁剪


def test_result_type_integers_and_unitless_timedelta64():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(sys.version_info >= (3, 9), reason="Requires python 3.8")
def test_class_getitem_38() -> None:
    pass  # [NSGD] 函数体被裁剪
