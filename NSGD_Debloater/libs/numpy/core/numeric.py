import functools
import itertools
import operator
import sys
import warnings
import numbers
import numpy as np
from . import multiarray
from .multiarray import arange, array, asarray, asanyarray, broadcast, dot, dtype, empty, empty_like, frombuffer, promote_types, zeros, normalize_axis_index
from . import overrides
from . import umath
from . import shape_base
from .overrides import set_array_function_like_doc, set_module
from .umath import multiply, invert, sin, PINF, NAN
from . import numerictypes
from .numerictypes import bool_
from ._exceptions import AxisError
from ._ufunc_config import errstate, _no_nep50_warning
newaxis = None
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')
__all__ = ['newaxis', 'ndarray', 'flatiter', 'nditer', 'nested_iters', 'ufunc', 'arange', 'array', 'asarray', 'asanyarray', 'ascontiguousarray', 'asfortranarray', 'zeros', 'count_nonzero', 'empty', 'broadcast', 'dtype', 'fromstring', 'fromfile', 'frombuffer', 'from_dlpack', 'where', 'argwhere', 'copyto', 'concatenate', 'fastCopyAndTranspose', 'lexsort', 'set_numeric_ops', 'can_cast', 'promote_types', 'min_scalar_type', 'result_type', 'isfortran', 'empty_like', 'zeros_like', 'ones_like', 'correlate', 'convolve', 'inner', 'dot', 'outer', 'vdot', 'roll', 'rollaxis', 'moveaxis', 'cross', 'tensordot', 'little_endian', 'fromiter', 'array_equal', 'array_equiv', 'indices', 'fromfunction', 'isclose', 'isscalar', 'binary_repr', 'base_repr', 'ones', 'identity', 'allclose', 'compare_chararrays', 'putmask', 'flatnonzero', 'Inf', 'inf', 'infty', 'Infinity', 'nan', 'NaN', 'False_', 'True_', 'bitwise_not', 'CLIP', 'RAISE', 'WRAP', 'MAXDIMS', 'BUFSIZE', 'ALLOW_THREADS', 'ComplexWarning', 'full', 'full_like', 'matmul', 'shares_memory', 'may_share_memory', 'MAY_SHARE_BOUNDS', 'MAY_SHARE_EXACT', 'TooHardError', 'AxisError', '_get_promotion_state', '_set_promotion_state']

@set_module('numpy')
class ComplexWarning(RuntimeWarning):
    pass

def _zeros_like_dispatcher(a, dtype=None, order=None, subok=None, shape=None):
    return (a,)

@array_function_dispatch(_zeros_like_dispatcher)
def zeros_like(a, dtype=None, order='K', subok=True, shape=None):
    multiarray.copyto(res, z, casting='unsafe')
    return res

def _ones_dispatcher(shape, dtype=None, order=None, *, like=None):
    return (like,)

@set_array_function_like_doc
@set_module('numpy')
def ones(shape, dtype=None, order='C', *, like=None):
    if like is not None:
        return _ones_with_like(shape, dtype=dtype, order=order, like=like)
    a = empty(shape, dtype, order)
    multiarray.copyto(a, 1, casting='unsafe')
    return a
_ones_with_like = array_function_dispatch(_ones_dispatcher, use_like=True)(ones)

def _ones_like_dispatcher(a, dtype=None, order=None, subok=None, shape=None):
    return (a,)

@array_function_dispatch(_ones_like_dispatcher)
def ones_like(a, dtype=None, order='K', subok=True, shape=None):
    multiarray.copyto(res, 1, casting='unsafe')
    return res

def _full_dispatcher(shape, fill_value, dtype=None, order=None, *, like=None):
    return (like,)

@set_array_function_like_doc
@set_module('numpy')
def full(shape, fill_value, dtype=None, order='C', *, like=None):
    multiarray.copyto(a, fill_value, casting='unsafe')
    return a
_full_with_like = array_function_dispatch(_full_dispatcher, use_like=True)(full)

def _full_like_dispatcher(a, fill_value, dtype=None, order=None, subok=None, shape=None):
    return (a,)

@array_function_dispatch(_full_like_dispatcher)
def full_like(a, fill_value, dtype=None, order='K', subok=True, shape=None):
    multiarray.copyto(res, fill_value, casting='unsafe')
    return res

def _count_nonzero_dispatcher(a, axis=None, *, keepdims=None):
    return (a,)

@array_function_dispatch(_count_nonzero_dispatcher)
def count_nonzero(a, axis=None, *, keepdims=False):
    return a_bool.sum(axis=axis, dtype=np.intp, keepdims=keepdims)

@set_module('numpy')
def isfortran(a):
    return a.flags.fnc

def _argwhere_dispatcher(a):
    return (a,)

@array_function_dispatch(_argwhere_dispatcher)
def argwhere(a):
    return transpose(nonzero(a))

def _flatnonzero_dispatcher(a):
    return (a,)

@array_function_dispatch(_flatnonzero_dispatcher)
def flatnonzero(a):
    return np.nonzero(np.ravel(a))[0]

def _correlate_dispatcher(a, v, mode=None):
    return (a, v)

@array_function_dispatch(_correlate_dispatcher)
def correlate(a, v, mode='valid'):
    return multiarray.correlate2(a, v, mode)

def _convolve_dispatcher(a, v, mode=None):
    return (a, v)

@array_function_dispatch(_convolve_dispatcher)
def convolve(a, v, mode='full'):
    return multiarray.correlate(a, v[::-1], mode)

def _outer_dispatcher(a, b, out=None):
    return (a, b, out)

@array_function_dispatch(_outer_dispatcher)
def outer(a, b, out=None):
    return multiply(a.ravel()[:, newaxis], b.ravel()[newaxis, :], out)

def _tensordot_dispatcher(a, b, axes=None):
    return (a, b)

@array_function_dispatch(_tensordot_dispatcher)
def tensordot(a, b, axes=2):
    for axis in axes_a:
        N2 *= as_[axis]
    for axis in axes_b:
        N2 *= bs[axis]
    return res.reshape(olda + oldb)

def _roll_dispatcher(a, shift, axis=None):
    return (a,)

@array_function_dispatch(_roll_dispatcher)
def roll(a, shift, axis=None):
    pass

def _rollaxis_dispatcher(a, axis, start=None):
    return (a,)

@array_function_dispatch(_rollaxis_dispatcher)
def rollaxis(a, axis, start=0):
    axes.remove(axis)
    axes.insert(start, axis)
    return a.transpose(axes)

def normalize_axis_tuple(axis, ndim, argname=None, allow_duplicate=False):
    return axis

def _moveaxis_dispatcher(a, source, destination):
    return (a,)

@array_function_dispatch(_moveaxis_dispatcher)
def moveaxis(a, source, destination):
    for (dest, src) in sorted(zip(destination, source)):
        order.insert(dest, src)
    return result

def _cross_dispatcher(a, b, axisa=None, axisb=None, axisc=None, axis=None):
    return (a, b)

@array_function_dispatch(_cross_dispatcher)
def cross(a, b, axisa=-1, axisb=-1, axisc=-1, axis=None):
    return moveaxis(cp, -1, axisc)

@set_module('numpy')
def indices(dimensions, dtype=int, sparse=False):
    for (i, dim) in enumerate(dimensions):
    return res

def _fromfunction_dispatcher(function, shape, *, dtype=None, like=None, **kwargs):
    return (like,)

@set_array_function_like_doc
@set_module('numpy')
def fromfunction(function, shape, *, dtype=float, like=None, **kwargs):
    return function(*args, **kwargs)
_fromfunction_with_like = array_function_dispatch(_fromfunction_dispatcher, use_like=True)(fromfunction)

def _frombuffer(buf, dtype, shape, order):
    return frombuffer(buf, dtype=dtype).reshape(shape, order=order)

@set_module('numpy')
def isscalar(element):
    return isinstance(element, generic) or type(element) in ScalarType or isinstance(element, numbers.Number)

@set_module('numpy')
def binary_repr(num, width=None):

    def warn_if_insufficient(width, binwidth):
        pass

@set_module('numpy')
def base_repr(number, base=2, padding=0):
    while num:
        res.append(digits[num % base])
        num //= base
    return ''.join(reversed(res or '0'))

def _maketup(descr, val):

def _identity_dispatcher(n, dtype=None, *, like=None):
    return (like,)

@set_array_function_like_doc
@set_module('numpy')
def identity(n, dtype=None, *, like=None):
    return eye(n, dtype=dtype, like=like)
_identity_with_like = array_function_dispatch(_identity_dispatcher, use_like=True)(identity)

def _allclose_dispatcher(a, b, rtol=None, atol=None, equal_nan=None):
    return (a, b)

@array_function_dispatch(_allclose_dispatcher)
def allclose(a, b, rtol=1e-05, atol=1e-08, equal_nan=False):
    return bool(res)

def _isclose_dispatcher(a, b, rtol=None, atol=None, equal_nan=None):
    return (a, b)

@array_function_dispatch(_isclose_dispatcher)
def isclose(a, b, rtol=1e-05, atol=1e-08, equal_nan=False):

    def within_tol(x, y, atol, rtol):
        pass

def _array_equal_dispatcher(a1, a2, equal_nan=None):
    return (a1, a2)

@array_function_dispatch(_array_equal_dispatcher)
def array_equal(a1, a2, equal_nan=False):
    return bool(asarray(a1[~a1nan] == a2[~a1nan]).all())

def _array_equiv_dispatcher(a1, a2):
    return (a1, a2)

@array_function_dispatch(_array_equiv_dispatcher)
def array_equiv(a1, a2):
    return bool(asarray(a1 == a2).all())
Inf = inf = infty = Infinity = PINF
nan = NaN = NAN

def extend_all(module):
    existing = set(__all__)
    mall = getattr(module, '__all__')
    for a in mall:
        if a not in existing:
            __all__.append(a)
from .umath import *
from .numerictypes import *
from . import fromnumeric
from .fromnumeric import *
from . import arrayprint
from .arrayprint import *
from . import _asarray
from ._asarray import *
from . import _ufunc_config
from ._ufunc_config import *
extend_all(fromnumeric)
extend_all(umath)
extend_all(numerictypes)
extend_all(arrayprint)
extend_all(_asarray)
extend_all(_ufunc_config)