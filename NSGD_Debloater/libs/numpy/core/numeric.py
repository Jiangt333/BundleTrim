import functools
import itertools
import operator
import sys
import warnings
import numbers

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from . import umath
pass  # [NSGD] 闲置引用被裁剪
from .overrides import set_array_function_like_doc, set_module
pass  # [NSGD] 闲置引用被裁剪
from . import numerictypes
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

bitwise_not = invert
ufunc = type(sin)
newaxis = None

array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


__all__ = [
    'newaxis', 'ndarray', 'flatiter', 'nditer', 'nested_iters', 'ufunc',
    'arange', 'array', 'asarray', 'asanyarray', 'ascontiguousarray',
    'asfortranarray', 'zeros', 'count_nonzero', 'empty', 'broadcast', 'dtype',
    'fromstring', 'fromfile', 'frombuffer', 'from_dlpack', 'where',
    'argwhere', 'copyto', 'concatenate', 'fastCopyAndTranspose', 'lexsort',
    'set_numeric_ops', 'can_cast', 'promote_types', 'min_scalar_type',
    'result_type', 'isfortran', 'empty_like', 'zeros_like', 'ones_like',
    'correlate', 'convolve', 'inner', 'dot', 'outer', 'vdot', 'roll',
    'rollaxis', 'moveaxis', 'cross', 'tensordot', 'little_endian',
    'fromiter', 'array_equal', 'array_equiv', 'indices', 'fromfunction',
    'isclose', 'isscalar', 'binary_repr', 'base_repr', 'ones',
    'identity', 'allclose', 'compare_chararrays', 'putmask',
    'flatnonzero', 'Inf', 'inf', 'infty', 'Infinity', 'nan', 'NaN',
    'False_', 'True_', 'bitwise_not', 'CLIP', 'RAISE', 'WRAP', 'MAXDIMS',
    'BUFSIZE', 'ALLOW_THREADS', 'ComplexWarning', 'full', 'full_like',
    'matmul', 'shares_memory', 'may_share_memory', 'MAY_SHARE_BOUNDS',
    'MAY_SHARE_EXACT', 'TooHardError', 'AxisError',
    '_get_promotion_state', '_set_promotion_state']


@set_module('numpy')
class ComplexWarning(RuntimeWarning):
    pass  # [NSGD] 类体被裁剪


def _zeros_like_dispatcher(a, dtype=None, order=None, subok=None, shape=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_zeros_like_dispatcher)
def zeros_like(a, dtype=None, order='K', subok=True, shape=None):
    pass  # [NSGD] 函数体被裁剪


def _ones_dispatcher(shape, dtype=None, order=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def ones(shape, dtype=None, order='C', *, like=None):
    pass  # [NSGD] 函数体被裁剪


_ones_with_like = array_function_dispatch(
    _ones_dispatcher, use_like=True
)(ones)


def _ones_like_dispatcher(a, dtype=None, order=None, subok=None, shape=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ones_like_dispatcher)
def ones_like(a, dtype=None, order='K', subok=True, shape=None):
    pass  # [NSGD] 函数体被裁剪


def _full_dispatcher(shape, fill_value, dtype=None, order=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def full(shape, fill_value, dtype=None, order='C', *, like=None):
    pass  # [NSGD] 函数体被裁剪


_full_with_like = array_function_dispatch(
    _full_dispatcher, use_like=True
)(full)


def _full_like_dispatcher(a, fill_value, dtype=None, order=None, subok=None, shape=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_full_like_dispatcher)
def full_like(a, fill_value, dtype=None, order='K', subok=True, shape=None):
    pass  # [NSGD] 函数体被裁剪


def _count_nonzero_dispatcher(a, axis=None, *, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_nonzero_dispatcher)
def count_nonzero(a, axis=None, *, keepdims=False):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def isfortran(a):
    pass  # [NSGD] 函数体被裁剪


def _argwhere_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_argwhere_dispatcher)
def argwhere(a):
    pass  # [NSGD] 函数体被裁剪


def _flatnonzero_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_flatnonzero_dispatcher)
def flatnonzero(a):
    pass  # [NSGD] 函数体被裁剪


def _correlate_dispatcher(a, v, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_correlate_dispatcher)
def correlate(a, v, mode='valid'):
    pass  # [NSGD] 函数体被裁剪


def _convolve_dispatcher(a, v, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_convolve_dispatcher)
def convolve(a, v, mode='full'):
    pass  # [NSGD] 函数体被裁剪


def _outer_dispatcher(a, b, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_outer_dispatcher)
def outer(a, b, out=None):
    pass  # [NSGD] 函数体被裁剪


def _tensordot_dispatcher(a, b, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_tensordot_dispatcher)
def tensordot(a, b, axes=2):
    pass  # [NSGD] 函数体被裁剪


def _roll_dispatcher(a, shift, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_roll_dispatcher)
def roll(a, shift, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _rollaxis_dispatcher(a, axis, start=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rollaxis_dispatcher)
def rollaxis(a, axis, start=0):
    pass  # [NSGD] 函数体被裁剪


def normalize_axis_tuple(axis, ndim, argname=None, allow_duplicate=False):
    pass  # [NSGD] 函数体被裁剪


def _moveaxis_dispatcher(a, source, destination):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_moveaxis_dispatcher)
def moveaxis(a, source, destination):
    pass  # [NSGD] 函数体被裁剪


def _cross_dispatcher(a, b, axisa=None, axisb=None, axisc=None, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cross_dispatcher)
def cross(a, b, axisa=-1, axisb=-1, axisc=-1, axis=None):
    pass  # [NSGD] 函数体被裁剪


little_endian = (sys.byteorder == 'little')


@set_module('numpy')
def indices(dimensions, dtype=int, sparse=False):
    pass  # [NSGD] 函数体被裁剪


def _fromfunction_dispatcher(function, shape, *, dtype=None, like=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def fromfunction(function, shape, *, dtype=float, like=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


_fromfunction_with_like = array_function_dispatch(
    _fromfunction_dispatcher, use_like=True
)(fromfunction)


def _frombuffer(buf, dtype, shape, order):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def isscalar(element):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def binary_repr(num, width=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def base_repr(number, base=2, padding=0):
    pass  # [NSGD] 函数体被裁剪


# These are all essentially abbreviations
# These might wind up in a special abbreviations module


def _maketup(descr, val):
    pass  # [NSGD] 函数体被裁剪


def _identity_dispatcher(n, dtype=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def identity(n, dtype=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


_identity_with_like = array_function_dispatch(
    _identity_dispatcher, use_like=True
)(identity)


def _allclose_dispatcher(a, b, rtol=None, atol=None, equal_nan=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_allclose_dispatcher)
def allclose(a, b, rtol=1.e-5, atol=1.e-8, equal_nan=False):
    pass  # [NSGD] 函数体被裁剪


def _isclose_dispatcher(a, b, rtol=None, atol=None, equal_nan=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_isclose_dispatcher)
def isclose(a, b, rtol=1.e-5, atol=1.e-8, equal_nan=False):
    pass  # [NSGD] 函数体被裁剪


def _array_equal_dispatcher(a1, a2, equal_nan=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array_equal_dispatcher)
def array_equal(a1, a2, equal_nan=False):
    pass  # [NSGD] 函数体被裁剪


def _array_equiv_dispatcher(a1, a2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array_equiv_dispatcher)
def array_equiv(a1, a2):
    pass  # [NSGD] 函数体被裁剪


Inf = inf = infty = Infinity = PINF
nan = NaN = NAN
False_ = bool_(False)
True_ = bool_(True)


def extend_all(module):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from . import fromnumeric
pass  # [NSGD] 闲置引用被裁剪
from . import arrayprint
pass  # [NSGD] 闲置引用被裁剪
from . import _asarray
pass  # [NSGD] 闲置引用被裁剪
from . import _ufunc_config
pass  # [NSGD] 闲置引用被裁剪
extend_all(fromnumeric)
extend_all(umath)
extend_all(numerictypes)
extend_all(arrayprint)
extend_all(_asarray)
extend_all(_ufunc_config)
