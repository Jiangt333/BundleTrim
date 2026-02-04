__all__ = ['fix', 'isneginf', 'isposinf']

import numpy.core.numeric as nx
from numpy.core.overrides import (
    array_function_dispatch, ARRAY_FUNCTION_ENABLED,
)
import warnings
import functools


def _deprecate_out_named_y(f):
    @functools.wraps(f)
    def func(x, out=None, **kwargs):
        pass  # [NSGD] 函数体被裁剪

    return func


def _fix_out_named_y(f):
    @functools.wraps(f)
    def func(x, out=None, **kwargs):
        pass  # [NSGD] 函数体被裁剪

    return func


def _fix_and_maybe_deprecate_out_named_y(f):
    if ARRAY_FUNCTION_ENABLED:
        return _fix_out_named_y(f)
    else:
        return _deprecate_out_named_y(f)


@_deprecate_out_named_y
def _dispatcher(x, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_dispatcher, verify=False, module='numpy')
@_fix_and_maybe_deprecate_out_named_y
def fix(x, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_dispatcher, verify=False, module='numpy')
@_fix_and_maybe_deprecate_out_named_y
def isposinf(x, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_dispatcher, verify=False, module='numpy')
@_fix_and_maybe_deprecate_out_named_y
def isneginf(x, out=None):
    pass  # [NSGD] 函数体被裁剪
