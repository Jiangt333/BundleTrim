import functools

import numpy.core.numeric as _nx
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


__all__ = [
    'column_stack', 'row_stack', 'dstack', 'array_split', 'split',
    'hsplit', 'vsplit', 'dsplit', 'apply_over_axes', 'expand_dims',
    'apply_along_axis', 'kron', 'tile', 'get_array_wrap', 'take_along_axis',
    'put_along_axis'
    ]


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


def _make_along_axis_idx(arr_shape, indices, axis):
    pass  # [NSGD] 函数体被裁剪


def _take_along_axis_dispatcher(arr, indices, axis):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_take_along_axis_dispatcher)
def take_along_axis(arr, indices, axis):
    pass  # [NSGD] 函数体被裁剪


def _put_along_axis_dispatcher(arr, indices, values, axis):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_put_along_axis_dispatcher)
def put_along_axis(arr, indices, values, axis):
    pass  # [NSGD] 函数体被裁剪


def _apply_along_axis_dispatcher(func1d, axis, arr, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_apply_along_axis_dispatcher)
def apply_along_axis(func1d, axis, arr, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _apply_over_axes_dispatcher(func, a, axes):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_apply_over_axes_dispatcher)
def apply_over_axes(func, a, axes):
    pass  # [NSGD] 函数体被裁剪


def _expand_dims_dispatcher(a, axis):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_expand_dims_dispatcher)
def expand_dims(a, axis):
    pass  # [NSGD] 函数体被裁剪


row_stack = vstack


def _column_stack_dispatcher(tup):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_column_stack_dispatcher)
def column_stack(tup):
    pass  # [NSGD] 函数体被裁剪


def _dstack_dispatcher(tup):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_dstack_dispatcher)
def dstack(tup):
    pass  # [NSGD] 函数体被裁剪


def _replace_zero_by_x_arrays(sub_arys):
    pass  # [NSGD] 函数体被裁剪


def _array_split_dispatcher(ary, indices_or_sections, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_array_split_dispatcher)
def array_split(ary, indices_or_sections, axis=0):
    pass  # [NSGD] 函数体被裁剪


def _split_dispatcher(ary, indices_or_sections, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_split_dispatcher)
def split(ary, indices_or_sections, axis=0):
    pass  # [NSGD] 函数体被裁剪


def _hvdsplit_dispatcher(ary, indices_or_sections):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_hvdsplit_dispatcher)
def hsplit(ary, indices_or_sections):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_hvdsplit_dispatcher)
def vsplit(ary, indices_or_sections):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_hvdsplit_dispatcher)
def dsplit(ary, indices_or_sections):
    pass  # [NSGD] 函数体被裁剪

def get_array_prepare(*args):
    pass  # [NSGD] 函数体被裁剪

def get_array_wrap(*args):
    pass  # [NSGD] 函数体被裁剪


def _kron_dispatcher(a, b):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_kron_dispatcher)
def kron(a, b):
    pass  # [NSGD] 函数体被裁剪


def _tile_dispatcher(A, reps):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_tile_dispatcher)
def tile(A, reps):
    pass  # [NSGD] 函数体被裁剪
