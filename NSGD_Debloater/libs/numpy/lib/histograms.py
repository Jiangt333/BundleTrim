import contextlib
import functools
import operator
import warnings

import numpy as np
pass  # [NSGD] 闲置引用被裁剪

__all__ = ['histogram', 'histogramdd', 'histogram_bin_edges']

array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')

# range is a keyword argument to many functions, so save the builtin so they can
# use it.
_range = range


def _ptp(x):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_sqrt(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_sturges(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_rice(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_scott(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_stone(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_doane(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_fd(x, range):
    pass  # [NSGD] 函数体被裁剪


def _hist_bin_auto(x, range):
    pass  # [NSGD] 函数体被裁剪

# Private dict initialized at module load time
_hist_bin_selectors = {'stone': _hist_bin_stone,
                       'auto': _hist_bin_auto,
                       'doane': _hist_bin_doane,
                       'fd': _hist_bin_fd,
                       'rice': _hist_bin_rice,
                       'scott': _hist_bin_scott,
                       'sqrt': _hist_bin_sqrt,
                       'sturges': _hist_bin_sturges}


def _ravel_and_check_weights(a, weights):
    pass  # [NSGD] 函数体被裁剪


def _get_outer_edges(a, range):
    pass  # [NSGD] 函数体被裁剪


def _unsigned_subtract(a, b):
    pass  # [NSGD] 函数体被裁剪


def _get_bin_edges(a, bins, range, weights):
    pass  # [NSGD] 函数体被裁剪


def _search_sorted_inclusive(a, v):
    pass  # [NSGD] 函数体被裁剪


def _histogram_bin_edges_dispatcher(a, bins=None, range=None, weights=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_histogram_bin_edges_dispatcher)
def histogram_bin_edges(a, bins=10, range=None, weights=None):
    pass  # [NSGD] 函数体被裁剪


def _histogram_dispatcher(
        a, bins=None, range=None, density=None, weights=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_histogram_dispatcher)
def histogram(a, bins=10, range=None, density=None, weights=None):
    pass  # [NSGD] 函数体被裁剪


def _histogramdd_dispatcher(sample, bins=None, range=None, density=None,
                            weights=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_histogramdd_dispatcher)
def histogramdd(sample, bins=10, range=None, density=None, weights=None):
    pass  # [NSGD] 函数体被裁剪
