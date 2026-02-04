__all__ = ["array2string", "array_str", "array_repr", "set_string_function",
           "set_printoptions", "get_printoptions", "printoptions",
           "format_float_positional", "format_float_scientific"]
__docformat__ = 'restructuredtext'

#
# Written by Konrad Hinsen <hinsenk@ere.umontreal.ca>
# last revision: 1996-3-13
# modified by Jim Hugunin 1997-3-3 for repr's and str's (and other details)
# and by Perry Greenfield 2000-4-1 for numarray
# and by Travis Oliphant  2005-8-22 for numpy


# Note: Both scalartypes.c.src and arrayprint.py implement strs for numpy
# scalars but for different purposes. scalartypes.c.src has str/reprs for when
# the scalar is printed on its own, while arrayprint.py has strs for when
# scalars are printed inside an ndarray. Only the latter strs are currently
# user-customizable.

import functools
import numbers
import sys
pass  # [NSGD] 未执行Try块

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from .overrides import array_function_dispatch, set_module
import operator
import warnings
import contextlib

_format_options = {
    'edgeitems': 3,  # repr N leading and trailing items of each dimension
    'threshold': 1000,  # total items > triggers array summarization
    'floatmode': 'maxprec',
    'precision': 8,  # precision of floating point representations
    'suppress': False,  # suppress printing small floating values in exp format
    'linewidth': 75,
    'nanstr': 'nan',
    'infstr': 'inf',
    'sign': '-',
    'formatter': None,
    # Internally stored as an int to simplify comparisons; converted from/to
    # str/False on the way in/out.
    'legacy': sys.maxsize}

def _make_options_dict(precision=None, threshold=None, edgeitems=None,
                       linewidth=None, suppress=None, nanstr=None, infstr=None,
                       sign=None, formatter=None, floatmode=None, legacy=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def set_printoptions(precision=None, threshold=None, edgeitems=None,
                     linewidth=None, suppress=None, nanstr=None, infstr=None,
                     formatter=None, sign=None, floatmode=None, *, legacy=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def get_printoptions():
    pass  # [NSGD] 函数体被裁剪


def _get_legacy_print_mode():
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
@contextlib.contextmanager
def printoptions(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _leading_trailing(a, edgeitems, index=()):
    pass  # [NSGD] 函数体被裁剪


def _object_format(o):
    pass  # [NSGD] 函数体被裁剪

def repr_format(x):
    pass  # [NSGD] 函数体被裁剪

def str_format(x):
    pass  # [NSGD] 函数体被裁剪

def _get_formatdict(data, *, precision, floatmode, suppress, sign, legacy,
                    formatter, **kwargs):
    pass  # [NSGD] 函数体被裁剪

def _get_format_function(data, **options):
    pass  # [NSGD] 函数体被裁剪


def _recursive_guard(fillvalue='...'):
    pass  # [NSGD] 函数体被裁剪


# gracefully handle recursive calls, when object arrays contain themselves
@_recursive_guard()
def _array2string(a, options, separator=' ', prefix=""):
    pass  # [NSGD] 函数体被裁剪


def _array2string_dispatcher(
        a, max_line_width=None, precision=None,
        suppress_small=None, separator=None, prefix=None,
        style=None, formatter=None, threshold=None,
        edgeitems=None, sign=None, floatmode=None, suffix=None,
        *, legacy=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array2string_dispatcher, module='numpy')
def array2string(a, max_line_width=None, precision=None,
                 suppress_small=None, separator=' ', prefix="",
                 style=np._NoValue, formatter=None, threshold=None,
                 edgeitems=None, sign=None, floatmode=None, suffix="",
                 *, legacy=None):
    pass  # [NSGD] 函数体被裁剪


def _extendLine(s, line, word, line_width, next_line_prefix, legacy):
    pass  # [NSGD] 函数体被裁剪


def _extendLine_pretty(s, line, word, line_width, next_line_prefix, legacy):
    pass  # [NSGD] 函数体被裁剪

def _formatArray(a, format_function, line_width, next_line_prefix,
                 separator, edge_items, summary_insert, legacy):
    pass  # [NSGD] 函数体被裁剪

def _none_or_positive_arg(x, name):
    pass  # [NSGD] 函数体被裁剪

class FloatingFormat:
    pass  # [NSGD] 类体被裁剪


@set_module('numpy')
def format_float_scientific(x, precision=None, unique=True, trim='k',
                            sign=False, pad_left=None, exp_digits=None,
                            min_digits=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def format_float_positional(x, precision=None, unique=True,
                            fractional=True, trim='k', sign=False,
                            pad_left=None, pad_right=None, min_digits=None):
    pass  # [NSGD] 函数体被裁剪


class IntegerFormat:
    pass  # [NSGD] 类体被裁剪


class BoolFormat:
    pass  # [NSGD] 类体被裁剪


class ComplexFloatingFormat:
    pass  # [NSGD] 类体被裁剪


class _TimelikeFormat:
    pass  # [NSGD] 类体被裁剪


class DatetimeFormat(_TimelikeFormat):
    pass  # [NSGD] 类体被裁剪


class TimedeltaFormat(_TimelikeFormat):
    pass  # [NSGD] 类体被裁剪


class SubArrayFormat:
    pass  # [NSGD] 类体被裁剪


class StructuredVoidFormat:
    pass  # [NSGD] 类体被裁剪


def _void_scalar_repr(x):
    pass  # [NSGD] 函数体被裁剪


_typelessdata = [int_, float_, complex_, bool_]


def dtype_is_implied(dtype):
    pass  # [NSGD] 函数体被裁剪


def dtype_short_repr(dtype):
    pass  # [NSGD] 函数体被裁剪


def _array_repr_implementation(
        arr, max_line_width=None, precision=None, suppress_small=None,
        array2string=array2string):
    pass  # [NSGD] 函数体被裁剪


def _array_repr_dispatcher(
        arr, max_line_width=None, precision=None, suppress_small=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array_repr_dispatcher, module='numpy')
def array_repr(arr, max_line_width=None, precision=None, suppress_small=None):
    pass  # [NSGD] 函数体被裁剪


@_recursive_guard()
def _guarded_repr_or_str(v):
    pass  # [NSGD] 函数体被裁剪


def _array_str_implementation(
        a, max_line_width=None, precision=None, suppress_small=None,
        array2string=array2string):
    pass  # [NSGD] 函数体被裁剪


def _array_str_dispatcher(
        a, max_line_width=None, precision=None, suppress_small=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array_str_dispatcher, module='numpy')
def array_str(a, max_line_width=None, precision=None, suppress_small=None):
    pass  # [NSGD] 函数体被裁剪


# needed if __array_function__ is disabled
_array2string_impl = getattr(array2string, '__wrapped__', array2string)
_default_array_str = functools.partial(_array_str_implementation,
                                       array2string=_array2string_impl)
_default_array_repr = functools.partial(_array_repr_implementation,
                                        array2string=_array2string_impl)


def set_string_function(f, repr=True):
    pass  # [NSGD] 函数体被裁剪
