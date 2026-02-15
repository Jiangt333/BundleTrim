import functools
import types
import warnings
import numpy as np
from . import multiarray as mu
from . import overrides
from . import numerictypes as nt
from .multiarray import asarray, asanyarray, concatenate
from . import _methods
__all__ = ['all', 'alltrue', 'amax', 'amin', 'any', 'argmax', 'argmin', 'argpartition', 'argsort', 'around', 'choose', 'clip', 'compress', 'cumprod', 'cumproduct', 'cumsum', 'diagonal', 'mean', 'ndim', 'nonzero', 'partition', 'prod', 'product', 'ptp', 'put', 'ravel', 'repeat', 'reshape', 'resize', 'round_', 'searchsorted', 'shape', 'size', 'sometrue', 'sort', 'squeeze', 'std', 'sum', 'swapaxes', 'take', 'trace', 'transpose', 'var']
_gentype = types.GeneratorType
_sum_ = sum
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')

def _wrapit(obj, method, *args, **kwds):
    return result

def _wrapfunc(obj, method, *args, **kwds):

def _wrapreduction(obj, ufunc, method, axis, dtype, out, **kwargs):
    return ufunc.reduce(obj, axis, dtype, out, **passkwargs)

def _take_dispatcher(a, indices, axis=None, out=None, mode=None):
    return (a, out)

@array_function_dispatch(_take_dispatcher)
def take(a, indices, axis=None, out=None, mode='raise'):
    return _wrapfunc(a, 'take', indices, axis=axis, out=out, mode=mode)

def _reshape_dispatcher(a, newshape, order=None):
    return (a,)

@array_function_dispatch(_reshape_dispatcher)
def reshape(a, newshape, order='C'):
    return _wrapfunc(a, 'reshape', newshape, order=order)

def _choose_dispatcher(a, choices, out=None, mode=None):
    yield a
    yield from choices
    yield out

@array_function_dispatch(_choose_dispatcher)
def choose(a, choices, out=None, mode='raise'):
    return _wrapfunc(a, 'choose', choices, out=out, mode=mode)

def _repeat_dispatcher(a, repeats, axis=None):
    return (a,)

@array_function_dispatch(_repeat_dispatcher)
def repeat(a, repeats, axis=None):
    return _wrapfunc(a, 'repeat', repeats, axis=axis)

def _put_dispatcher(a, ind, v, mode=None):
    return (a, ind, v)

@array_function_dispatch(_put_dispatcher)
def put(a, ind, v, mode='raise'):
    return put(ind, v, mode=mode)

def _swapaxes_dispatcher(a, axis1, axis2):
    return (a,)

@array_function_dispatch(_swapaxes_dispatcher)
def swapaxes(a, axis1, axis2):
    return _wrapfunc(a, 'swapaxes', axis1, axis2)

def _transpose_dispatcher(a, axes=None):
    return (a,)

@array_function_dispatch(_transpose_dispatcher)
def transpose(a, axes=None):
    return _wrapfunc(a, 'transpose', axes)

def _partition_dispatcher(a, kth, axis=None, kind=None, order=None):
    return (a,)

@array_function_dispatch(_partition_dispatcher)
def partition(a, kth, axis=-1, kind='introselect', order=None):
    a.partition(kth, axis=axis, kind=kind, order=order)
    return a

def _argpartition_dispatcher(a, kth, axis=None, kind=None, order=None):
    return (a,)

@array_function_dispatch(_argpartition_dispatcher)
def argpartition(a, kth, axis=-1, kind='introselect', order=None):
    return _wrapfunc(a, 'argpartition', kth, axis=axis, kind=kind, order=order)

def _sort_dispatcher(a, axis=None, kind=None, order=None):
    return (a,)

@array_function_dispatch(_sort_dispatcher)
def sort(a, axis=-1, kind=None, order=None):
    a.sort(axis=axis, kind=kind, order=order)
    return a

def _argsort_dispatcher(a, axis=None, kind=None, order=None):
    return (a,)

@array_function_dispatch(_argsort_dispatcher)
def argsort(a, axis=-1, kind=None, order=None):
    return _wrapfunc(a, 'argsort', axis=axis, kind=kind, order=order)

def _argmax_dispatcher(a, axis=None, out=None, *, keepdims=np._NoValue):
    return (a, out)

@array_function_dispatch(_argmax_dispatcher)
def argmax(a, axis=None, out=None, *, keepdims=np._NoValue):
    return _wrapfunc(a, 'argmax', axis=axis, out=out, **kwds)

def _argmin_dispatcher(a, axis=None, out=None, *, keepdims=np._NoValue):
    return (a, out)

@array_function_dispatch(_argmin_dispatcher)
def argmin(a, axis=None, out=None, *, keepdims=np._NoValue):
    return _wrapfunc(a, 'argmin', axis=axis, out=out, **kwds)

def _searchsorted_dispatcher(a, v, side=None, sorter=None):
    return (a, v, sorter)

@array_function_dispatch(_searchsorted_dispatcher)
def searchsorted(a, v, side='left', sorter=None):
    return _wrapfunc(a, 'searchsorted', v, side=side, sorter=sorter)

def _resize_dispatcher(a, new_shape):
    return (a,)

@array_function_dispatch(_resize_dispatcher)
def resize(a, new_shape):
    for dim_length in new_shape:
        new_size *= dim_length
    return reshape(a, new_shape)

def _squeeze_dispatcher(a, axis=None):
    return (a,)

@array_function_dispatch(_squeeze_dispatcher)
def squeeze(a, axis=None):
    pass

def _diagonal_dispatcher(a, offset=None, axis1=None, axis2=None):
    return (a,)

@array_function_dispatch(_diagonal_dispatcher)
def diagonal(a, offset=0, axis1=0, axis2=1):
    pass

def _trace_dispatcher(a, offset=None, axis1=None, axis2=None, dtype=None, out=None):
    return (a, out)

@array_function_dispatch(_trace_dispatcher)
def trace(a, offset=0, axis1=0, axis2=1, dtype=None, out=None):
    pass

def _ravel_dispatcher(a, order=None):
    return (a,)

@array_function_dispatch(_ravel_dispatcher)
def ravel(a, order='C'):
    pass

def _nonzero_dispatcher(a):
    return (a,)

@array_function_dispatch(_nonzero_dispatcher)
def nonzero(a):
    return _wrapfunc(a, 'nonzero')

def _shape_dispatcher(a):
    return (a,)

@array_function_dispatch(_shape_dispatcher)
def shape(a):
    return result

def _compress_dispatcher(condition, a, axis=None, out=None):
    return (condition, a, out)

@array_function_dispatch(_compress_dispatcher)
def compress(condition, a, axis=None, out=None):
    return _wrapfunc(a, 'compress', condition, axis=axis, out=out)

def _clip_dispatcher(a, a_min, a_max, out=None, **kwargs):
    return (a, a_min, a_max)

@array_function_dispatch(_clip_dispatcher)
def clip(a, a_min, a_max, out=None, **kwargs):
    return _wrapfunc(a, 'clip', a_min, a_max, out=out, **kwargs)

def _sum_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_sum_dispatcher)
def sum(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return _wrapreduction(a, np.add, 'sum', axis, dtype, out, keepdims=keepdims, initial=initial, where=where)

def _any_dispatcher(a, axis=None, out=None, keepdims=None, *, where=np._NoValue):
    return (a, where, out)

@array_function_dispatch(_any_dispatcher)
def any(a, axis=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    return _wrapreduction(a, np.logical_or, 'any', axis, None, out, keepdims=keepdims, where=where)

def _all_dispatcher(a, axis=None, out=None, keepdims=None, *, where=None):
    return (a, where, out)

@array_function_dispatch(_all_dispatcher)
def all(a, axis=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    return _wrapreduction(a, np.logical_and, 'all', axis, None, out, keepdims=keepdims, where=where)

def _cumsum_dispatcher(a, axis=None, dtype=None, out=None):
    return (a, out)

@array_function_dispatch(_cumsum_dispatcher)
def cumsum(a, axis=None, dtype=None, out=None):
    return _wrapfunc(a, 'cumsum', axis=axis, dtype=dtype, out=out)

def _ptp_dispatcher(a, axis=None, out=None, keepdims=None):
    return (a, out)

@array_function_dispatch(_ptp_dispatcher)
def ptp(a, axis=None, out=None, keepdims=np._NoValue):
    return _methods._ptp(a, axis=axis, out=out, **kwargs)

def _amax_dispatcher(a, axis=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_amax_dispatcher)
def amax(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return _wrapreduction(a, np.maximum, 'max', axis, None, out, keepdims=keepdims, initial=initial, where=where)

def _amin_dispatcher(a, axis=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_amin_dispatcher)
def amin(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return _wrapreduction(a, np.minimum, 'min', axis, None, out, keepdims=keepdims, initial=initial, where=where)

def _prod_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_prod_dispatcher)
def prod(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return _wrapreduction(a, np.multiply, 'prod', axis, dtype, out, keepdims=keepdims, initial=initial, where=where)

def _cumprod_dispatcher(a, axis=None, dtype=None, out=None):
    return (a, out)

@array_function_dispatch(_cumprod_dispatcher)
def cumprod(a, axis=None, dtype=None, out=None):
    return _wrapfunc(a, 'cumprod', axis=axis, dtype=dtype, out=out)

def _ndim_dispatcher(a):
    return (a,)

@array_function_dispatch(_ndim_dispatcher)
def ndim(a):
    pass

def _size_dispatcher(a, axis=None):
    return (a,)

@array_function_dispatch(_size_dispatcher)
def size(a, axis=None):
    pass

def _around_dispatcher(a, decimals=None, out=None):
    return (a, out)

@array_function_dispatch(_around_dispatcher)
def around(a, decimals=0, out=None):
    return _wrapfunc(a, 'round', decimals=decimals, out=out)

def _mean_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, *, where=None):
    return (a, where, out)

@array_function_dispatch(_mean_dispatcher)
def mean(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    return _methods._mean(a, axis=axis, dtype=dtype, out=out, **kwargs)

def _std_dispatcher(a, axis=None, dtype=None, out=None, ddof=None, keepdims=None, *, where=None):
    return (a, where, out)

@array_function_dispatch(_std_dispatcher)
def std(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *, where=np._NoValue):
    return _methods._std(a, axis=axis, dtype=dtype, out=out, ddof=ddof, **kwargs)

def _var_dispatcher(a, axis=None, dtype=None, out=None, ddof=None, keepdims=None, *, where=None):
    return (a, where, out)

@array_function_dispatch(_var_dispatcher)
def var(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *, where=np._NoValue):
    return _methods._var(a, axis=axis, dtype=dtype, out=out, ddof=ddof, **kwargs)

@array_function_dispatch(_around_dispatcher)
def round_(a, decimals=0, out=None):
    return around(a, decimals=decimals, out=out)

@array_function_dispatch(_prod_dispatcher, verify=False)
def product(*args, **kwargs):
    return prod(*args, **kwargs)

@array_function_dispatch(_cumprod_dispatcher, verify=False)
def cumproduct(*args, **kwargs):
    return cumprod(*args, **kwargs)

@array_function_dispatch(_any_dispatcher, verify=False)
def sometrue(*args, **kwargs):
    return any(*args, **kwargs)

@array_function_dispatch(_all_dispatcher, verify=False)
def alltrue(*args, **kwargs):
    return all(*args, **kwargs)