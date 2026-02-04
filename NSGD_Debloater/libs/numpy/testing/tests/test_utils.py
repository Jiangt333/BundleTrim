import warnings
import sys
import os
import itertools
import pytest
import weakref

import numpy as np
from numpy.testing import (
    clear_and_catch_warnings, HAS_REFCOUNT
    )
pass  # [NSGD] 闲置引用被裁剪


class _GenericTest:
    pass  # [NSGD] 类体被裁剪


class TestArrayEqual(_GenericTest):
    pass  # [NSGD] 类体被裁剪


class TestBuildErrorMessage:
    pass  # [NSGD] 类体被裁剪


class TestEqual(TestArrayEqual):
    pass  # [NSGD] 类体被裁剪


class TestArrayAlmostEqual(_GenericTest):
    pass  # [NSGD] 类体被裁剪


class TestAlmostEqual(_GenericTest):
    pass  # [NSGD] 类体被裁剪


class TestApproxEqual:
    pass  # [NSGD] 类体被裁剪


class TestArrayAssertLess:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skip(reason="The raises decorator depends on Nose")
class TestRaises:
    pass  # [NSGD] 类体被裁剪


class TestWarns:
    pass  # [NSGD] 类体被裁剪


class TestAssertAllclose:
    pass  # [NSGD] 类体被裁剪


class TestArrayAlmostEqualNulp:
    pass  # [NSGD] 类体被裁剪


class TestULP:
    pass  # [NSGD] 类体被裁剪


class TestStringEqual:
    pass  # [NSGD] 类体被裁剪


def assert_warn_len_equal(mod, n_in_context):
    pass  # [NSGD] 函数体被裁剪


def test_warn_len_equal_call_scenarios():
    pass  # [NSGD] 函数体被裁剪


def _get_fresh_mod():
    pass  # [NSGD] 函数体被裁剪


def test_clear_and_catch_warnings():
    pass  # [NSGD] 函数体被裁剪


def test_suppress_warnings_module():
    pass  # [NSGD] 函数体被裁剪


def test_suppress_warnings_type():
    pass  # [NSGD] 函数体被裁剪


def test_suppress_warnings_decorate_no_record():
    pass  # [NSGD] 函数体被裁剪


def test_suppress_warnings_record():
    pass  # [NSGD] 函数体被裁剪


def test_suppress_warnings_forwarding():
    pass  # [NSGD] 函数体被裁剪


def test_tempdir():
    pass  # [NSGD] 函数体被裁剪


def test_temppath():
    pass  # [NSGD] 函数体被裁剪


class my_cacw(clear_and_catch_warnings):
    pass  # [NSGD] 类体被裁剪


def test_clear_and_catch_warnings_inherit():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
class TestAssertNoGcCycles:
    pass  # [NSGD] 类体被裁剪
