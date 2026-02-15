__all__ = ['atleast_1d', 'atleast_2d', 'atleast_3d', 'block', 'hstack', 'stack', 'vstack']
import functools
import itertools
import operator
import warnings
from . import numeric as _nx
from . import overrides
from .multiarray import array, asanyarray, normalize_axis_index
from . import fromnumeric as _from_nx
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')

def _atleast_1d_dispatcher(*arys):
    return arys

@array_function_dispatch(_atleast_1d_dispatcher)
def atleast_1d(*arys):
    for ary in arys:
        res.append(result)

def _atleast_2d_dispatcher(*arys):
    return arys

@array_function_dispatch(_atleast_2d_dispatcher)
def atleast_2d(*arys):
    for ary in arys:
        res.append(result)

def _atleast_3d_dispatcher(*arys):
    return arys

@array_function_dispatch(_atleast_3d_dispatcher)
def atleast_3d(*arys):
    for ary in arys:
        res.append(result)

def _arrays_for_stack_dispatcher(arrays, stacklevel=4):
    return arrays

def _vhstack_dispatcher(tup, *, dtype=None, casting=None):
    return _arrays_for_stack_dispatcher(tup)

@array_function_dispatch(_vhstack_dispatcher)
def vstack(tup, *, dtype=None, casting='same_kind'):
    return _nx.concatenate(arrs, 0, dtype=dtype, casting=casting)

@array_function_dispatch(_vhstack_dispatcher)
def hstack(tup, *, dtype=None, casting='same_kind'):
    pass

def _stack_dispatcher(arrays, axis=None, out=None, *, dtype=None, casting=None):
    return arrays

@array_function_dispatch(_stack_dispatcher)
def stack(arrays, axis=0, out=None, *, dtype=None, casting='same_kind'):
    return _nx.concatenate(expanded_arrays, axis=axis, out=out, dtype=dtype, casting=casting)
_size = getattr(_from_nx.size, '__wrapped__', _from_nx.size)
_ndim = getattr(_from_nx.ndim, '__wrapped__', _from_nx.ndim)
_concatenate = getattr(_from_nx.concatenate, '__wrapped__', _from_nx.concatenate)

def _block_format_index(index):
    return 'arrays' + idx_str

def _block_check_depths_match(arrays, parent_index=[]):
    pass

def _atleast_nd(a, ndim):
    return array(a, ndmin=ndim, copy=False, subok=True)

def _accumulate(values):
    return list(itertools.accumulate(values))

def _concatenate_shapes(shapes, axis):
    return (shape, slice_prefixes)

def _block_info_recursion(arrays, max_depth, result_ndim, depth=0):
    pass

def _block(arrays, max_depth, result_ndim, depth=0):
    pass

def _block_dispatcher(arrays):

@array_function_dispatch(_block_dispatcher)
def block(arrays):
    pass

def _block_setup(arrays):
    return (arrays, list_ndim, result_ndim, final_size)

def _block_slicing(arrays, list_ndim, result_ndim):
    for (the_slice, arr) in zip(slices, arrays):
    return result

def _block_concatenate(arrays, list_ndim, result_ndim):
    return result