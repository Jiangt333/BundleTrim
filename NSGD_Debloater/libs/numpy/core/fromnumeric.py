import functools
import types
import warnings

import numpy as np
from . import multiarray as mu
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from . import numerictypes as nt
from .multiarray import asarray, asanyarray, 
from . import _methods

_dt_ = nt.sctype2char

# functions that are methods
__all__ = [
    'all', 'alltrue', 'amax', 'amin', 'any', 'argmax',
    'argmin', 'argpartition', 'argsort', 'around', 'choose', 'clip',
    'compress', 'cumprod', 'cumproduct', 'cumsum', 'diagonal', 'mean',
    'ndim', 'nonzero', 'partition', 'prod', 'product', 'ptp', 'put',
    'ravel', 'repeat', 'reshape', 'resize', 'round_',
    'searchsorted', 'shape', 'size', 'sometrue', 'sort', 'squeeze',
    'std', 'sum', 'swapaxes', 'take', 'trace', 'transpose', 'var',
]

_gentype = types.GeneratorType
# save away Python sum
_sum_ = sum

array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


# functions that are now methods
def _wrapit(obj, method, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


def _wrapfunc(obj, method, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


def _wrapreduction(obj, ufunc, method, axis, dtype, out, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _take_dispatcher(a, indices, axis=None, out=None, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_take_dispatcher)
def take(a, indices, axis=None, out=None, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def _reshape_dispatcher(a, newshape, order=None):
    pass  # [NSGD] 函数体被裁剪


# not deprecated --- copy if necessary, view otherwise
@array_function_dispatch(_reshape_dispatcher)
def reshape(a, newshape, order='C'):
    pass  # [NSGD] 函数体被裁剪


def _choose_dispatcher(a, choices, out=None, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_choose_dispatcher)
def choose(a, choices, out=None, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def _repeat_dispatcher(a, repeats, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_repeat_dispatcher)
def repeat(a, repeats, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _put_dispatcher(a, ind, v, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_put_dispatcher)
def put(a, ind, v, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def _swapaxes_dispatcher(a, axis1, axis2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_swapaxes_dispatcher)
def swapaxes(a, axis1, axis2):
    pass  # [NSGD] 函数体被裁剪


def _transpose_dispatcher(a, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_transpose_dispatcher)
def transpose(a, axes=None):
    pass  # [NSGD] 函数体被裁剪


def _partition_dispatcher(a, kth, axis=None, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_partition_dispatcher)
def partition(a, kth, axis=-1, kind='introselect', order=None):
    pass  # [NSGD] 函数体被裁剪


def _argpartition_dispatcher(a, kth, axis=None, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_argpartition_dispatcher)
def argpartition(a, kth, axis=-1, kind='introselect', order=None):
    pass  # [NSGD] 函数体被裁剪


def _sort_dispatcher(a, axis=None, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_sort_dispatcher)
def sort(a, axis=-1, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


def _argsort_dispatcher(a, axis=None, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_argsort_dispatcher)
def argsort(a, axis=-1, kind=None, order=None):
    pass  # [NSGD] 函数体被裁剪


def _argmax_dispatcher(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_argmax_dispatcher)
def argmax(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _argmin_dispatcher(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_argmin_dispatcher)
def argmin(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _searchsorted_dispatcher(a, v, side=None, sorter=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_searchsorted_dispatcher)
def searchsorted(a, v, side='left', sorter=None):
    pass  # [NSGD] 函数体被裁剪


def _resize_dispatcher(a, new_shape):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_resize_dispatcher)
def resize(a, new_shape):
    pass  # [NSGD] 函数体被裁剪


def _squeeze_dispatcher(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_squeeze_dispatcher)
def squeeze(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _diagonal_dispatcher(a, offset=None, axis1=None, axis2=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_diagonal_dispatcher)
def diagonal(a, offset=0, axis1=0, axis2=1):
    pass  # [NSGD] 函数体被裁剪


def _trace_dispatcher(
        a, offset=None, axis1=None, axis2=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trace_dispatcher)
def trace(a, offset=0, axis1=0, axis2=1, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _ravel_dispatcher(a, order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ravel_dispatcher)
def ravel(a, order='C'):
    pass  # [NSGD] 函数体被裁剪


def _nonzero_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nonzero_dispatcher)
def nonzero(a):
    pass  # [NSGD] 函数体被裁剪


def _shape_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_shape_dispatcher)
def shape(a):
    pass  # [NSGD] 函数体被裁剪


def _compress_dispatcher(condition, a, axis=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_compress_dispatcher)
def compress(condition, a, axis=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _clip_dispatcher(a, a_min, a_max, out=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_clip_dispatcher)
def clip(a, a_min, a_max, out=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _sum_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None,
                    initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_sum_dispatcher)
def sum(a, axis=None, dtype=None, out=None, keepdims=np._NoValue,
        initial=np._NoValue, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _any_dispatcher(a, axis=None, out=None, keepdims=None, *,
                    where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_any_dispatcher)
def any(a, axis=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _all_dispatcher(a, axis=None, out=None, keepdims=None, *,
                    where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_all_dispatcher)
def all(a, axis=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _cumsum_dispatcher(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cumsum_dispatcher)
def cumsum(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _ptp_dispatcher(a, axis=None, out=None, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ptp_dispatcher)
def ptp(a, axis=None, out=None, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _amax_dispatcher(a, axis=None, out=None, keepdims=None, initial=None,
                     where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_amax_dispatcher)
def amax(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue,
         where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _amin_dispatcher(a, axis=None, out=None, keepdims=None, initial=None,
                     where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_amin_dispatcher)
def amin(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue,
         where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _prod_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None,
                     initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_prod_dispatcher)
def prod(a, axis=None, dtype=None, out=None, keepdims=np._NoValue,
         initial=np._NoValue, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _cumprod_dispatcher(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cumprod_dispatcher)
def cumprod(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _ndim_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ndim_dispatcher)
def ndim(a):
    pass  # [NSGD] 函数体被裁剪


def _size_dispatcher(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_size_dispatcher)
def size(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _around_dispatcher(a, decimals=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_around_dispatcher)
def around(a, decimals=0, out=None):
    pass  # [NSGD] 函数体被裁剪


def _mean_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, *,
                     where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_mean_dispatcher)
def mean(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, *,
         where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _std_dispatcher(a, axis=None, dtype=None, out=None, ddof=None,
                    keepdims=None, *, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_std_dispatcher)
def std(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *,
        where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _var_dispatcher(a, axis=None, dtype=None, out=None, ddof=None,
                    keepdims=None, *, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_var_dispatcher)
def var(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *,
        where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


# Aliases of other functions. These have their own definitions only so that
# they can have unique docstrings.

@array_function_dispatch(_around_dispatcher)
def round_(a, decimals=0, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_prod_dispatcher, verify=False)
def product(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cumprod_dispatcher, verify=False)
def cumproduct(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_any_dispatcher, verify=False)
def sometrue(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_all_dispatcher, verify=False)
def alltrue(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪
