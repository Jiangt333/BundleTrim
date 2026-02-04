__all__ = [
    'apply_along_axis', 'apply_over_axes', 'atleast_1d', 'atleast_2d',
    'atleast_3d', 'average', 'clump_masked', 'clump_unmasked', 'column_stack',
    'compress_cols', 'compress_nd', 'compress_rowcols', 'compress_rows',
    'count_masked', 'corrcoef', 'cov', 'diagflat', 'dot', 'dstack', 'ediff1d',
    'flatnotmasked_contiguous', 'flatnotmasked_edges', 'hsplit', 'hstack',
    'isin', 'in1d', 'intersect1d', 'mask_cols', 'mask_rowcols', 'mask_rows',
    'masked_all', 'masked_all_like', 'median', 'mr_', 'ndenumerate',
    'notmasked_contiguous', 'notmasked_edges', 'polyfit', 'row_stack',
    'setdiff1d', 'setxor1d', 'stack', 'unique', 'union1d', 'vander', 'vstack',
    ]

import itertools
import warnings
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.lib.index_tricks import AxisConcatenator


def issequence(seq):
    pass  # [NSGD] 函数体被裁剪


def count_masked(arr, axis=None):
    pass  # [NSGD] 函数体被裁剪


def masked_all(shape, dtype=float):
    pass  # [NSGD] 函数体被裁剪


def masked_all_like(arr):
    pass  # [NSGD] 函数体被裁剪


#####--------------------------------------------------------------------------
#---- --- Standard functions ---
#####--------------------------------------------------------------------------
class _fromnxfunction:
    pass  # [NSGD] 类体被裁剪


class _fromnxfunction_single(_fromnxfunction):
    pass  # [NSGD] 类体被裁剪


class _fromnxfunction_seq(_fromnxfunction):
    pass  # [NSGD] 类体被裁剪


class _fromnxfunction_args(_fromnxfunction):
    pass  # [NSGD] 类体被裁剪


class _fromnxfunction_allargs(_fromnxfunction):
    pass  # [NSGD] 类体被裁剪


atleast_1d = _fromnxfunction_allargs('atleast_1d')
atleast_2d = _fromnxfunction_allargs('atleast_2d')
atleast_3d = _fromnxfunction_allargs('atleast_3d')

vstack = row_stack = _fromnxfunction_seq('vstack')
hstack = _fromnxfunction_seq('hstack')
column_stack = _fromnxfunction_seq('column_stack')
dstack = _fromnxfunction_seq('dstack')
stack = _fromnxfunction_seq('stack')

hsplit = _fromnxfunction_single('hsplit')

diagflat = _fromnxfunction_single('diagflat')


#####--------------------------------------------------------------------------
#----
#####--------------------------------------------------------------------------
def flatten_inplace(seq):
    pass  # [NSGD] 函数体被裁剪


def apply_along_axis(func1d, axis, arr, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪
apply_along_axis.__doc__ = np.apply_along_axis.__doc__


def apply_over_axes(func, a, axes):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑


def average(a, axis=None, weights=None, returned=False, *,
            keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def median(a, axis=None, out=None, overwrite_input=False, keepdims=False):
    pass  # [NSGD] 函数体被裁剪


def _median(a, axis=None, out=None, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def compress_nd(x, axis=None):
    pass  # [NSGD] 函数体被裁剪


def compress_rowcols(x, axis=None):
    pass  # [NSGD] 函数体被裁剪


def compress_rows(a):
    pass  # [NSGD] 函数体被裁剪


def compress_cols(a):
    pass  # [NSGD] 函数体被裁剪


def mask_rows(a, axis=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def mask_cols(a, axis=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


#####--------------------------------------------------------------------------
#---- --- arraysetops ---
#####--------------------------------------------------------------------------

def ediff1d(arr, to_end=None, to_begin=None):
    pass  # [NSGD] 函数体被裁剪


def unique(ar1, return_index=False, return_inverse=False):
    pass  # [NSGD] 函数体被裁剪


def intersect1d(ar1, ar2, assume_unique=False):
    pass  # [NSGD] 函数体被裁剪


def setxor1d(ar1, ar2, assume_unique=False):
    pass  # [NSGD] 函数体被裁剪


def in1d(ar1, ar2, assume_unique=False, invert=False):
    pass  # [NSGD] 函数体被裁剪


def isin(element, test_elements, assume_unique=False, invert=False):
    pass  # [NSGD] 函数体被裁剪


def union1d(ar1, ar2):
    pass  # [NSGD] 函数体被裁剪


def setdiff1d(ar1, ar2, assume_unique=False):
    pass  # [NSGD] 函数体被裁剪


###############################################################################
#                                Covariance                                   #
###############################################################################


def _covhelper(x, y=None, rowvar=True, allow_masked=True):
    pass  # [NSGD] 函数体被裁剪


def cov(x, y=None, rowvar=True, bias=False, allow_masked=True, ddof=None):
    pass  # [NSGD] 函数体被裁剪


def corrcoef(x, y=None, rowvar=True, bias=np._NoValue, allow_masked=True,
             ddof=np._NoValue):
    pass  # [NSGD] 函数体被裁剪

#####--------------------------------------------------------------------------
#---- --- Concatenation helpers ---
#####--------------------------------------------------------------------------

class MAxisConcatenator(AxisConcatenator):
    pass  # [NSGD] 类体被裁剪


class mr_class(MAxisConcatenator):
    pass  # [NSGD] 类体被裁剪

mr_ = mr_class()


#####--------------------------------------------------------------------------
#---- Find unmasked data ---
#####--------------------------------------------------------------------------

def ndenumerate(a, compressed=True):
    pass  # [NSGD] 函数体被裁剪


def flatnotmasked_edges(a):
    pass  # [NSGD] 函数体被裁剪


def notmasked_edges(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


def flatnotmasked_contiguous(a):
    pass  # [NSGD] 函数体被裁剪


def notmasked_contiguous(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _ezclump(mask):
    pass  # [NSGD] 函数体被裁剪


def clump_unmasked(a):
    pass  # [NSGD] 函数体被裁剪


def clump_masked(a):
    pass  # [NSGD] 函数体被裁剪


###############################################################################
#                              Polynomial fit                                 #
###############################################################################


def vander(x, n=None):
    pass  # [NSGD] 函数体被裁剪

vander.__doc__ = ma.doc_note(np.vander.__doc__, vander.__doc__)


def polyfit(x, y, deg, rcond=None, full=False, w=None, cov=False):
    pass  # [NSGD] 函数体被裁剪

polyfit.__doc__ = ma.doc_note(np.polyfit.__doc__, polyfit.__doc__)
