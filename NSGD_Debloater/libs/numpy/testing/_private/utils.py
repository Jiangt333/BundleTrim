import os
import sys
import platform
import re
import gc
import operator
import warnings
pass  # [NSGD] 闲置引用被裁剪
import shutil
import contextlib
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import pprint

import numpy as np
from numpy.core import(
     float32, )
import numpy.linalg.lapack_lite
pass  # [NSGD] 闲置引用被裁剪

__all__ = [
        'assert_equal', 'assert_almost_equal', 'assert_approx_equal',
        'assert_array_equal', 'assert_array_less', 'assert_string_equal',
        'assert_array_almost_equal', 'assert_raises', 'build_err_msg',
        'decorate_methods', 'jiffies', 'memusage', 'print_assert_equal',
        'raises', 'rundocs', 'runstring', 'verbose', 'measure',
        'assert_', 'assert_array_almost_equal_nulp', 'assert_raises_regex',
        'assert_array_max_ulp', 'assert_warns', 'assert_no_warnings',
        'assert_allclose', 'IgnoreException', 'clear_and_catch_warnings',
        'SkipTest', 'KnownFailureException', 'temppath', 'tempdir', 'IS_PYPY',
        'HAS_REFCOUNT', "IS_WASM", 'suppress_warnings', 'assert_array_compare',
        'assert_no_gc_cycles', 'break_cycles', 'HAS_LAPACK64', 'IS_PYSTON',
        '_OLD_PROMOTION'
        ]


class KnownFailureException(Exception):
    pass  # [NSGD] 类体被裁剪


KnownFailureTest = KnownFailureException  # backwards compat
verbose = 0

IS_WASM = platform.machine() in ["wasm32", "wasm64"]
IS_PYPY = sys.implementation.name == 'pypy'
IS_PYSTON = hasattr(sys, "pyston_version_info")
HAS_REFCOUNT = getattr(sys, 'getrefcount', None) is not None and not IS_PYSTON
HAS_LAPACK64 = numpy.linalg.lapack_lite._ilp64

_OLD_PROMOTION = lambda: np._get_promotion_state() == 'legacy'


def import_nose():
    pass  # [NSGD] 函数体被裁剪


def assert_(val, msg=''):
    pass  # [NSGD] 函数体被裁剪


def gisnan(x):
    pass  # [NSGD] 函数体被裁剪


def gisfinite(x):
    pass  # [NSGD] 函数体被裁剪


def gisinf(x):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
pass  # [NSGD] 未执行If逻辑


def build_err_msg(arrays, err_msg, header='Items are not equal:',
                  verbose=True, names=('ACTUAL', 'DESIRED'), precision=8):
    pass  # [NSGD] 函数体被裁剪


def assert_equal(actual, desired, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def print_assert_equal(test_string, actual, desired):
    pass  # [NSGD] 函数体被裁剪


@np._no_nep50_warning()
def assert_almost_equal(actual,desired,decimal=7,err_msg='',verbose=True):
    pass  # [NSGD] 函数体被裁剪


@np._no_nep50_warning()
def assert_approx_equal(actual,desired,significant=7,err_msg='',verbose=True):
    pass  # [NSGD] 函数体被裁剪


@np._no_nep50_warning()
def assert_array_compare(comparison, x, y, err_msg='', verbose=True, header='',
                         precision=6, equal_nan=True, equal_inf=True,
                         *, strict=False):
    pass  # [NSGD] 函数体被裁剪


def assert_array_equal(x, y, err_msg='', verbose=True, *, strict=False):
    pass  # [NSGD] 函数体被裁剪


@np._no_nep50_warning()
def assert_array_almost_equal(x, y, decimal=6, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_less(x, y, err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def runstring(astr, dict):
    pass  # [NSGD] 函数体被裁剪


def assert_string_equal(actual, desired):
    pass  # [NSGD] 函数体被裁剪


def rundocs(filename=None, raise_on_error=True):
    pass  # [NSGD] 函数体被裁剪


def raises(*args):
    pass  # [NSGD] 函数体被裁剪

#
# assert_raises and assert_raises_regex are taken from unittest.
#
import unittest


class _Dummy(unittest.TestCase):
    pass  # [NSGD] 类体被裁剪

_d = _Dummy('nop')

def assert_raises(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def assert_raises_regex(exception_class, expected_regexp, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def decorate_methods(cls, decorator, testmatch=None):
    pass  # [NSGD] 函数体被裁剪


def measure(code_str, times=1, label=None):
    pass  # [NSGD] 函数体被裁剪


def _assert_valid_refcount(op):
    pass  # [NSGD] 函数体被裁剪


def assert_allclose(actual, desired, rtol=1e-7, atol=0, equal_nan=True,
                    err_msg='', verbose=True):
    pass  # [NSGD] 函数体被裁剪


def assert_array_almost_equal_nulp(x, y, nulp=1):
    pass  # [NSGD] 函数体被裁剪


def assert_array_max_ulp(a, b, maxulp=1, dtype=None):
    pass  # [NSGD] 函数体被裁剪


def nulp_diff(x, y, dtype=None):
    pass  # [NSGD] 函数体被裁剪


def _integer_repr(x, vdt, comp):
    pass  # [NSGD] 函数体被裁剪


def integer_repr(x):
    pass  # [NSGD] 函数体被裁剪


@contextlib.contextmanager
def _assert_warns_context(warning_class, name=None):
    pass  # [NSGD] 函数体被裁剪


def assert_warns(warning_class, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@contextlib.contextmanager
def _assert_no_warnings_context(name=None):
    pass  # [NSGD] 函数体被裁剪


def assert_no_warnings(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _gen_alignment_data(dtype=float32, type='binary', max_size=24):
    pass  # [NSGD] 函数体被裁剪


class IgnoreException(Exception):
    pass  # [NSGD] 类体被裁剪


@contextlib.contextmanager
def tempdir(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@contextlib.contextmanager
def temppath(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


class clear_and_catch_warnings(warnings.catch_warnings):
    pass  # [NSGD] 类体被裁剪


class suppress_warnings:
    pass  # [NSGD] 类体被裁剪


@contextlib.contextmanager
def _assert_no_gc_cycles_context(name=None):
    pass  # [NSGD] 函数体被裁剪


def assert_no_gc_cycles(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪

def break_cycles():
    pass  # [NSGD] 函数体被裁剪


def requires_memory(free_bytes):
    pass  # [NSGD] 函数体被裁剪


def check_free_memory(free_bytes):
    pass  # [NSGD] 函数体被裁剪


def _parse_size(size_str):
    pass  # [NSGD] 函数体被裁剪


def _get_mem_available():
    pass  # [NSGD] 函数体被裁剪


def _no_tracing(func):
    pass  # [NSGD] 函数体被裁剪


def _get_glibc_version():
    pass  # [NSGD] 函数体被裁剪


_glibcver = _get_glibc_version()
_glibc_older_than = lambda x: (_glibcver != '0.0' and _glibcver < x)
