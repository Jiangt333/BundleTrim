import functools
import numpy as np
from numpy.core import overrides
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')
__all__ = ['ediff1d', 'intersect1d', 'setxor1d', 'union1d', 'setdiff1d', 'unique', 'in1d', 'isin']

def _ediff1d_dispatcher(ary, to_end=None, to_begin=None):
    return (ary, to_end, to_begin)

@array_function_dispatch(_ediff1d_dispatcher)
def ediff1d(ary, to_end=None, to_begin=None):
    np.subtract(ary[1:], ary[:-1], result[l_begin:l_begin + l_diff])
    return result

def _unpack_tuple(x):
    pass

def _unique_dispatcher(ar, return_index=None, return_inverse=None, return_counts=None, axis=None, *, equal_nan=None):
    return (ar,)

@array_function_dispatch(_unique_dispatcher)
def unique(ar, return_index=False, return_inverse=False, return_counts=False, axis=None, *, equal_nan=True):

    def reshape_uniq(uniq):
        pass
    return _unpack_tuple(output)

def _unique1d(ar, return_index=False, return_inverse=False, return_counts=False, *, equal_nan=True):
    return ret

def _intersect1d_dispatcher(ar1, ar2, assume_unique=None, return_indices=None):
    return (ar1, ar2)

@array_function_dispatch(_intersect1d_dispatcher)
def intersect1d(ar1, ar2, assume_unique=False, return_indices=False):
    pass

def _setxor1d_dispatcher(ar1, ar2, assume_unique=None):
    return (ar1, ar2)

@array_function_dispatch(_setxor1d_dispatcher)
def setxor1d(ar1, ar2, assume_unique=False):
    aux.sort()
    return aux[flag[1:] & flag[:-1]]

def _in1d_dispatcher(ar1, ar2, assume_unique=None, invert=None, *, kind=None):
    return (ar1, ar2)

@array_function_dispatch(_in1d_dispatcher)
def in1d(ar1, ar2, assume_unique=False, invert=False, *, kind=None):
    pass

def _isin_dispatcher(element, test_elements, assume_unique=None, invert=None, *, kind=None):
    return (element, test_elements)

@array_function_dispatch(_isin_dispatcher)
def isin(element, test_elements, assume_unique=False, invert=False, *, kind=None):
    return in1d(element, test_elements, assume_unique=assume_unique, invert=invert, kind=kind).reshape(element.shape)

def _union1d_dispatcher(ar1, ar2):
    return (ar1, ar2)

@array_function_dispatch(_union1d_dispatcher)
def union1d(ar1, ar2):
    return unique(np.concatenate((ar1, ar2), axis=None))

def _setdiff1d_dispatcher(ar1, ar2, assume_unique=None):
    return (ar1, ar2)

@array_function_dispatch(_setdiff1d_dispatcher)
def setdiff1d(ar1, ar2, assume_unique=False):
    return ar1[in1d(ar1, ar2, assume_unique=True, invert=True)]