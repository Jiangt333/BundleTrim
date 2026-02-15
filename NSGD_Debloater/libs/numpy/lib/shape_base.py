import functools
import numpy.core.numeric as _nx
from numpy.core.numeric import asarray, zeros, array, asanyarray
from numpy.core.fromnumeric import reshape, transpose
from numpy.core.multiarray import normalize_axis_index
from numpy.core import overrides
from numpy.core import vstack, atleast_3d
from numpy.core.numeric import normalize_axis_tuple
from numpy.core.shape_base import _arrays_for_stack_dispatcher
from numpy.lib.index_tricks import ndindex
from numpy.matrixlib.defmatrix import matrix
__all__ = ['column_stack', 'row_stack', 'dstack', 'array_split', 'split', 'hsplit', 'vsplit', 'dsplit', 'apply_over_axes', 'expand_dims', 'apply_along_axis', 'kron', 'tile', 'get_array_wrap', 'take_along_axis', 'put_along_axis']
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')

def _make_along_axis_idx(arr_shape, indices, axis):
    for (dim, n) in zip(dest_dims, arr_shape):
    return tuple(fancy_index)

def _take_along_axis_dispatcher(arr, indices, axis):
    return (arr, indices)

@array_function_dispatch(_take_along_axis_dispatcher)
def take_along_axis(arr, indices, axis):
    return arr[_make_along_axis_idx(arr_shape, indices, axis)]

def _put_along_axis_dispatcher(arr, indices, values, axis):
    return (arr, indices, values)

@array_function_dispatch(_put_along_axis_dispatcher)
def put_along_axis(arr, indices, values, axis):
    pass

def _apply_along_axis_dispatcher(func1d, axis, arr, *args, **kwargs):
    return (arr,)

@array_function_dispatch(_apply_along_axis_dispatcher)
def apply_along_axis(func1d, axis, arr, *args, **kwargs):
    for ind in inds:

def _apply_over_axes_dispatcher(func, a, axes):
    return (a,)

@array_function_dispatch(_apply_over_axes_dispatcher)
def apply_over_axes(func, a, axes):
    for axis in axes:
    return val

def _expand_dims_dispatcher(a, axis):
    return (a,)

@array_function_dispatch(_expand_dims_dispatcher)
def expand_dims(a, axis):
    return a.reshape(shape)

def _column_stack_dispatcher(tup):
    return _arrays_for_stack_dispatcher(tup)

@array_function_dispatch(_column_stack_dispatcher)
def column_stack(tup):
    for v in tup:
        arrays.append(arr)
    return _nx.concatenate(arrays, 1)

def _dstack_dispatcher(tup):
    return _arrays_for_stack_dispatcher(tup)

@array_function_dispatch(_dstack_dispatcher)
def dstack(tup):
    return _nx.concatenate(arrs, 2)

def _replace_zero_by_x_arrays(sub_arys):
    for i in range(len(sub_arys)):
    return sub_arys

def _array_split_dispatcher(ary, indices_or_sections, axis=None):
    return (ary, indices_or_sections)

@array_function_dispatch(_array_split_dispatcher)
def array_split(ary, indices_or_sections, axis=0):
    for i in range(Nsections):
        sub_arys.append(_nx.swapaxes(sary[st:end], axis, 0))
    return sub_arys

def _split_dispatcher(ary, indices_or_sections, axis=None):
    return (ary, indices_or_sections)

@array_function_dispatch(_split_dispatcher)
def split(ary, indices_or_sections, axis=0):
    return array_split(ary, indices_or_sections, axis)

def _hvdsplit_dispatcher(ary, indices_or_sections):
    return (ary, indices_or_sections)

@array_function_dispatch(_hvdsplit_dispatcher)
def hsplit(ary, indices_or_sections):
    pass

@array_function_dispatch(_hvdsplit_dispatcher)
def vsplit(ary, indices_or_sections):
    return split(ary, indices_or_sections, 0)

@array_function_dispatch(_hvdsplit_dispatcher)
def dsplit(ary, indices_or_sections):
    return split(ary, indices_or_sections, 2)

def get_array_prepare(*args):
    return None

def get_array_wrap(*args):
    return None

def _kron_dispatcher(a, b):
    return (a, b)

@array_function_dispatch(_kron_dispatcher)
def kron(a, b):
    return result if not is_any_mat else matrix(result, copy=False)

def _tile_dispatcher(A, reps):
    return (A, reps)

@array_function_dispatch(_tile_dispatcher)
def tile(A, reps):
    return c.reshape(shape_out)