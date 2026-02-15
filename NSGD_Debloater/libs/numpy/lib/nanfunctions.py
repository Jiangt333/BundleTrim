import functools
import warnings
import numpy as np
from numpy.lib import function_base
from numpy.core import overrides
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')
__all__ = ['nansum', 'nanmax', 'nanmin', 'nanargmax', 'nanargmin', 'nanmean', 'nanmedian', 'nanpercentile', 'nanvar', 'nanstd', 'nanprod', 'nancumsum', 'nancumprod', 'nanquantile']

def _nan_mask(a, out=None):
    return y

def _replace_nan(a, val):
    return (a, mask)

def _copyto(a, val, mask):
    return a

def _remove_nan_1d(arr1d, overwrite_input=False):
    pass

def _divide_by_count(a, b, out=None):
    with np.errstate(invalid='ignore', divide='ignore'):

def _nanmin_dispatcher(a, axis=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_nanmin_dispatcher)
def nanmin(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return res

def _nanmax_dispatcher(a, axis=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_nanmax_dispatcher)
def nanmax(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return res

def _nanargmin_dispatcher(a, axis=None, out=None, *, keepdims=None):
    return (a,)

@array_function_dispatch(_nanargmin_dispatcher)
def nanargmin(a, axis=None, out=None, *, keepdims=np._NoValue):
    return res

def _nanargmax_dispatcher(a, axis=None, out=None, *, keepdims=None):
    return (a,)

@array_function_dispatch(_nanargmax_dispatcher)
def nanargmax(a, axis=None, out=None, *, keepdims=np._NoValue):
    return res

def _nansum_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_nansum_dispatcher)
def nansum(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return np.sum(a, axis=axis, dtype=dtype, out=out, keepdims=keepdims, initial=initial, where=where)

def _nanprod_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, initial=None, where=None):
    return (a, out)

@array_function_dispatch(_nanprod_dispatcher)
def nanprod(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, initial=np._NoValue, where=np._NoValue):
    return np.prod(a, axis=axis, dtype=dtype, out=out, keepdims=keepdims, initial=initial, where=where)

def _nancumsum_dispatcher(a, axis=None, dtype=None, out=None):
    return (a, out)

@array_function_dispatch(_nancumsum_dispatcher)
def nancumsum(a, axis=None, dtype=None, out=None):
    return np.cumsum(a, axis=axis, dtype=dtype, out=out)

def _nancumprod_dispatcher(a, axis=None, dtype=None, out=None):
    return (a, out)

@array_function_dispatch(_nancumprod_dispatcher)
def nancumprod(a, axis=None, dtype=None, out=None):
    return np.cumprod(a, axis=axis, dtype=dtype, out=out)

def _nanmean_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None, *, where=None):
    return (a, out)

@array_function_dispatch(_nanmean_dispatcher)
def nanmean(a, axis=None, dtype=None, out=None, keepdims=np._NoValue, *, where=np._NoValue):
    return avg

def _nanmedian1d(arr1d, overwrite_input=False):
    return np.median(arr1d_parsed, overwrite_input=overwrite_input)

def _nanmedian(a, axis=None, out=None, overwrite_input=False):
    pass

def _nanmedian_small(a, axis=None, out=None, overwrite_input=False):
    for i in range(np.count_nonzero(m.mask.ravel())):
        warnings.warn('All-NaN slice encountered', RuntimeWarning, stacklevel=4)
    return m.filled(fill_value)

def _nanmedian_dispatcher(a, axis=None, out=None, overwrite_input=None, keepdims=None):
    return (a, out)

@array_function_dispatch(_nanmedian_dispatcher)
def nanmedian(a, axis=None, out=None, overwrite_input=False, keepdims=np._NoValue):
    return function_base._ureduce(a, func=_nanmedian, keepdims=keepdims, axis=axis, out=out, overwrite_input=overwrite_input)

def _nanpercentile_dispatcher(a, q, axis=None, out=None, overwrite_input=None, method=None, keepdims=None, *, interpolation=None):
    return (a, q, out)

@array_function_dispatch(_nanpercentile_dispatcher)
def nanpercentile(a, q, axis=None, out=None, overwrite_input=False, method='linear', keepdims=np._NoValue, *, interpolation=None):
    return _nanquantile_unchecked(a, q, axis, out, overwrite_input, method, keepdims)

def _nanquantile_dispatcher(a, q, axis=None, out=None, overwrite_input=None, method=None, keepdims=None, *, interpolation=None):
    return (a, q, out)

@array_function_dispatch(_nanquantile_dispatcher)
def nanquantile(a, q, axis=None, out=None, overwrite_input=False, method='linear', keepdims=np._NoValue, *, interpolation=None):
    return _nanquantile_unchecked(a, q, axis, out, overwrite_input, method, keepdims)

def _nanquantile_unchecked(a, q, axis=None, out=None, overwrite_input=False, method='linear', keepdims=np._NoValue):
    return function_base._ureduce(a, func=_nanquantile_ureduce_func, q=q, keepdims=keepdims, axis=axis, out=out, overwrite_input=overwrite_input, method=method)

def _nanquantile_ureduce_func(a, q, axis=None, out=None, overwrite_input=False, method='linear'):
    return result

def _nanquantile_1d(arr1d, q, overwrite_input=False, method='linear'):
    return function_base._quantile_unchecked(arr1d, q, overwrite_input=overwrite_input, method=method)

def _nanvar_dispatcher(a, axis=None, dtype=None, out=None, ddof=None, keepdims=None, *, where=None):
    return (a, out)

@array_function_dispatch(_nanvar_dispatcher)
def nanvar(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *, where=np._NoValue):
    np.subtract(arr, avg, out=arr, casting='unsafe', where=where)
    return var

def _nanstd_dispatcher(a, axis=None, dtype=None, out=None, ddof=None, keepdims=None, *, where=None):
    return (a, out)

@array_function_dispatch(_nanstd_dispatcher)
def nanstd(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue, *, where=np._NoValue):
    return std