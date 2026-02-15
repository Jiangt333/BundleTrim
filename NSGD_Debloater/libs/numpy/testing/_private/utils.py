import warnings
import numpy as np

class KnownFailureException(Exception):
    pass

def import_nose():
    pass

def assert_(val, msg=''):
    pass

def gisnan(x):
    pass

def gisfinite(x):
    pass

def gisinf(x):
    pass

def build_err_msg(arrays, err_msg, header='Items are not equal:', verbose=True, names=('ACTUAL', 'DESIRED'), precision=8):
    pass

def assert_equal(actual, desired, err_msg='', verbose=True):
    pass

def print_assert_equal(test_string, actual, desired):
    pass

def assert_almost_equal(actual, desired, decimal=7, err_msg='', verbose=True):
    pass

def assert_approx_equal(actual, desired, significant=7, err_msg='', verbose=True):
    pass

def assert_array_compare(comparison, x, y, err_msg='', verbose=True, header='', precision=6, equal_nan=True, equal_inf=True, *, strict=False):
    pass

def assert_array_equal(x, y, err_msg='', verbose=True, *, strict=False):
    pass

def assert_array_almost_equal(x, y, decimal=6, err_msg='', verbose=True):
    pass

def assert_array_less(x, y, err_msg='', verbose=True):
    pass

def runstring(astr, dict):
    pass

def assert_string_equal(actual, desired):
    pass

def rundocs(filename=None, raise_on_error=True):
    pass

def raises(*args):
    pass
import unittest

class _Dummy(unittest.TestCase):
    pass

def assert_raises(*args, **kwargs):
    pass

def assert_raises_regex(exception_class, expected_regexp, *args, **kwargs):
    pass

def decorate_methods(cls, decorator, testmatch=None):
    pass

def measure(code_str, times=1, label=None):
    pass

def _assert_valid_refcount(op):
    pass

def assert_allclose(actual, desired, rtol=1e-07, atol=0, equal_nan=True, err_msg='', verbose=True):
    pass

def assert_array_almost_equal_nulp(x, y, nulp=1):
    pass

def assert_array_max_ulp(a, b, maxulp=1, dtype=None):
    pass

def nulp_diff(x, y, dtype=None):
    pass

def _integer_repr(x, vdt, comp):
    pass

def integer_repr(x):
    pass

def _assert_warns_context(warning_class, name=None):
    pass

def assert_warns(warning_class, *args, **kwargs):
    pass

def _assert_no_warnings_context(name=None):
    pass

def assert_no_warnings(*args, **kwargs):
    pass

def _gen_alignment_data(dtype=float32, type='binary', max_size=24):
    pass

class IgnoreException(Exception):
    pass

def tempdir(*args, **kwargs):
    pass

def temppath(*args, **kwargs):
    pass

class clear_and_catch_warnings(warnings.catch_warnings):
    pass

class suppress_warnings:
    pass

def _assert_no_gc_cycles_context(name=None):
    pass

def assert_no_gc_cycles(*args, **kwargs):
    pass

def break_cycles():
    pass

def requires_memory(free_bytes):
    pass

def check_free_memory(free_bytes):
    pass

def _parse_size(size_str):
    pass

def _get_mem_available():
    pass

def _no_tracing(func):
    pass

def _get_glibc_version():
    pass