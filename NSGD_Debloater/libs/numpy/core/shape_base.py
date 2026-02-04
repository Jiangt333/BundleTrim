__all__ = ['atleast_1d', 'atleast_2d', 'atleast_3d', 'block', 'hstack',
           'stack', 'vstack']

import functools
import itertools
import operator
import warnings

from . import numeric as _nx
from . import overrides
from .multiarray import array, 
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


def _atleast_1d_dispatcher(*arys):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_atleast_1d_dispatcher)
def atleast_1d(*arys):
    pass  # [NSGD] 函数体被裁剪


def _atleast_2d_dispatcher(*arys):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_atleast_2d_dispatcher)
def atleast_2d(*arys):
    pass  # [NSGD] 函数体被裁剪


def _atleast_3d_dispatcher(*arys):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_atleast_3d_dispatcher)
def atleast_3d(*arys):
    pass  # [NSGD] 函数体被裁剪


def _arrays_for_stack_dispatcher(arrays, stacklevel=4):
    pass  # [NSGD] 函数体被裁剪


def _vhstack_dispatcher(tup, *, 
                        dtype=None, casting=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_vhstack_dispatcher)
def vstack(tup, *, dtype=None, casting="same_kind"):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_vhstack_dispatcher)
def hstack(tup, *, dtype=None, casting="same_kind"):
    pass  # [NSGD] 函数体被裁剪


def _stack_dispatcher(arrays, axis=None, out=None, *,
                      dtype=None, casting=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_stack_dispatcher)
def stack(arrays, axis=0, out=None, *, dtype=None, casting="same_kind"):
    pass  # [NSGD] 函数体被裁剪


# Internal functions to eliminate the overhead of repeated dispatch in one of
# the two possible paths inside np.block.
# Use getattr to protect against __array_function__ being disabled.
_size = getattr(_from_nx.size, '__wrapped__', _from_nx.size)
_ndim = getattr(_from_nx.ndim, '__wrapped__', _from_nx.ndim)
_concatenate = getattr(_from_nx.concatenate,
                       '__wrapped__', _from_nx.concatenate)


def _block_format_index(index):
    pass  # [NSGD] 函数体被裁剪


def _block_check_depths_match(arrays, parent_index=[]):
    pass  # [NSGD] 函数体被裁剪


def _atleast_nd(a, ndim):
    pass  # [NSGD] 函数体被裁剪


def _accumulate(values):
    pass  # [NSGD] 函数体被裁剪


def _concatenate_shapes(shapes, axis):
    pass  # [NSGD] 函数体被裁剪


def _block_info_recursion(arrays, max_depth, result_ndim, depth=0):
    pass  # [NSGD] 函数体被裁剪


def _block(arrays, max_depth, result_ndim, depth=0):
    pass  # [NSGD] 函数体被裁剪


def _block_dispatcher(arrays):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_block_dispatcher)
def block(arrays):
    pass  # [NSGD] 函数体被裁剪


# These helper functions are mostly used for testing.
# They allow us to write tests that directly call `_block_slicing`
# or `_block_concatenate` without blocking large arrays to force the wisdom
# to trigger the desired path.
def _block_setup(arrays):
    pass  # [NSGD] 函数体被裁剪


def _block_slicing(arrays, list_ndim, result_ndim):
    pass  # [NSGD] 函数体被裁剪


def _block_concatenate(arrays, list_ndim, result_ndim):
    pass  # [NSGD] 函数体被裁剪
