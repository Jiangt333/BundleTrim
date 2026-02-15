import numpy as np

def _round_if_needed(arr, dtype):
    pass

def _slice_at_axis(sl, axis):
    pass

def _view_roi(array, original_area_slice, axis):
    pass

def _pad_simple(array, pad_width, fill_value=None):
    pass

def _set_pad_area(padded, axis, width_pair, value_pair):
    pass

def _get_edges(padded, axis, width_pair):
    pass

def _get_linear_ramps(padded, axis, width_pair, end_value_pair):
    pass

def _get_stats(padded, axis, width_pair, length_pair, stat_func):
    pass

def _set_reflect_both(padded, axis, width_pair, method, include_edge=False):
    pass

def _set_wrap_both(padded, axis, width_pair):
    pass

def _as_pairs(x, ndim, as_index=False):
    pass

def _pad_dispatcher(array, pad_width, mode=None, **kwargs):
    pass

def pad(array, pad_width, mode='constant', **kwargs):
    pass