import numpy as np
from numpy.core.overrides import array_function_dispatch
pass  # [NSGD] 闲置引用被裁剪


__all__ = ['pad']


###############################################################################
# Private utility functions.


def _round_if_needed(arr, dtype):
    pass  # [NSGD] 函数体被裁剪


def _slice_at_axis(sl, axis):
    pass  # [NSGD] 函数体被裁剪


def _view_roi(array, original_area_slice, axis):
    pass  # [NSGD] 函数体被裁剪


def _pad_simple(array, pad_width, fill_value=None):
    pass  # [NSGD] 函数体被裁剪


def _set_pad_area(padded, axis, width_pair, value_pair):
    pass  # [NSGD] 函数体被裁剪


def _get_edges(padded, axis, width_pair):
    pass  # [NSGD] 函数体被裁剪


def _get_linear_ramps(padded, axis, width_pair, end_value_pair):
    pass  # [NSGD] 函数体被裁剪


def _get_stats(padded, axis, width_pair, length_pair, stat_func):
    pass  # [NSGD] 函数体被裁剪


def _set_reflect_both(padded, axis, width_pair, method, include_edge=False):
    pass  # [NSGD] 函数体被裁剪


def _set_wrap_both(padded, axis, width_pair):
    pass  # [NSGD] 函数体被裁剪


def _as_pairs(x, ndim, as_index=False):
    pass  # [NSGD] 函数体被裁剪


def _pad_dispatcher(array, pad_width, mode=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


###############################################################################
# Public functions


@array_function_dispatch(_pad_dispatcher, module='numpy')
def pad(array, pad_width, mode='constant', **kwargs):
    pass  # [NSGD] 函数体被裁剪
