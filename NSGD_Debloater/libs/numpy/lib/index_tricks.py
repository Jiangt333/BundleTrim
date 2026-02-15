import functools
import sys
import math
import warnings
import numpy.core.numeric as _nx
from numpy.core.numeric import asarray, ScalarType, array, alltrue, cumprod, arange, ndim
from numpy.core.numerictypes import find_common_type, issubdtype
import numpy.matrixlib as matrixlib
from .function_base import diff
from numpy.core.overrides import set_module
from numpy.core import overrides, linspace
from numpy.lib.stride_tricks import as_strided
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy')
__all__ = ['ravel_multi_index', 'unravel_index', 'mgrid', 'ogrid', 'r_', 'c_', 's_', 'index_exp', 'ix_', 'ndenumerate', 'ndindex', 'fill_diagonal', 'diag_indices', 'diag_indices_from']

def _ix__dispatcher(*args):
    return args

@array_function_dispatch(_ix__dispatcher)
def ix_(*args):
    for (k, new) in enumerate(args):
        out.append(new)
    return tuple(out)

class nd_grid:

    def __init__(self, sparse=False):
        self.sparse = sparse

    def __getitem__(self, key):

class MGridClass(nd_grid):

    def __init__(self):
        super().__init__(sparse=False)

class OGridClass(nd_grid):

    def __init__(self):
        super().__init__(sparse=True)

class AxisConcatenator:

    def __init__(self, axis=0, matrix=False, ndmin=1, trans1d=-1):
        self.axis = axis
        self.matrix = matrix
        self.trans1d = trans1d
        self.ndmin = ndmin

    def __getitem__(self, key):
        for (k, item) in enumerate(key):
            objs.append(newobj)
        return res

    def __len__(self):
        return 0

class RClass(AxisConcatenator):

    def __init__(self):
        AxisConcatenator.__init__(self, 0)

class CClass(AxisConcatenator):

    def __init__(self):
        AxisConcatenator.__init__(self, -1, ndmin=2, trans1d=0)

@set_module('numpy')
class ndenumerate:

    def __init__(self, arr):

    def __next__(self):
        return (self.iter.coords, next(self.iter))

    def __iter__(self):
        return self

@set_module('numpy')
class ndindex:

    def __init__(self, *shape):

    def __iter__(self):
        return self

    def ndincr(self):
        warnings.warn('`ndindex.ndincr()` is deprecated, use `next(ndindex)` instead', DeprecationWarning, stacklevel=2)
        next(self)

    def __next__(self):
        next(self._it)
        return self._it.multi_index

class IndexExpression:

    def __init__(self, maketuple):
        self.maketuple = maketuple

    def __getitem__(self, item):

def _fill_diagonal_dispatcher(a, val, wrap=None):
    return (a,)

@array_function_dispatch(_fill_diagonal_dispatcher)
def fill_diagonal(a, val, wrap=False):
    pass

@set_module('numpy')
def diag_indices(n, ndim=2):
    return (idx,) * ndim

def _diag_indices_from(arr):
    return (arr,)

@array_function_dispatch(_diag_indices_from)
def diag_indices_from(arr):
    return diag_indices(arr.shape[0], arr.ndim)