__all__ = ['apply_along_axis', 'apply_over_axes', 'atleast_1d', 'atleast_2d', 'atleast_3d', 'average', 'clump_masked', 'clump_unmasked', 'column_stack', 'compress_cols', 'compress_nd', 'compress_rowcols', 'compress_rows', 'count_masked', 'corrcoef', 'cov', 'diagflat', 'dot', 'dstack', 'ediff1d', 'flatnotmasked_contiguous', 'flatnotmasked_edges', 'hsplit', 'hstack', 'isin', 'in1d', 'intersect1d', 'mask_cols', 'mask_rowcols', 'mask_rows', 'masked_all', 'masked_all_like', 'median', 'mr_', 'ndenumerate', 'notmasked_contiguous', 'notmasked_edges', 'polyfit', 'row_stack', 'setdiff1d', 'setxor1d', 'stack', 'unique', 'union1d', 'vander', 'vstack']
import itertools
import warnings
from . import core as ma
from .core import MaskedArray, MAError, array, asarray, concatenate, count, getmask, getmaskarray, make_mask_descr, masked, masked_array, mask_or, nomask, sort, zeros, getdata, dot, mask_rowcols
import numpy as np
from numpy import ndarray, array as nxarray
from numpy.core.multiarray import normalize_axis_index
from numpy.core.numeric import normalize_axis_tuple
from numpy.lib.function_base import _ureduce
from numpy.lib.index_tricks import AxisConcatenator

def issequence(seq):
    return isinstance(seq, (ndarray, tuple, list))

def count_masked(arr, axis=None):
    return m.sum(axis)

def masked_all(shape, dtype=float):
    return a

def masked_all_like(arr):
    return a

class _fromnxfunction:

    def __init__(self, funcname):
        self.__name__ = funcname
        self.__doc__ = self.getdoc()

    def getdoc(self):
        npfunc = getattr(np, self.__name__, None)
        doc = getattr(npfunc, '__doc__', None)
        if doc:
            sig = self.__name__ + ma.get_object_signature(npfunc)
            doc = ma.doc_note(doc, 'The function is applied to both the _data and the _mask, if any.')
            return '\n\n'.join((sig, doc))
        return

    def __call__(self, *args, **params):
        pass

class _fromnxfunction_single(_fromnxfunction):

    def __call__(self, x, *args, **params):

class _fromnxfunction_seq(_fromnxfunction):

    def __call__(self, x, *args, **params):
        return masked_array(_d, mask=_m)

class _fromnxfunction_args(_fromnxfunction):

    def __call__(self, *args, **params):
        while len(args) > 0 and issequence(args[0]):
            arrays.append(args.pop(0))
        for x in arrays:
            res.append(masked_array(_d, mask=_m))
        return res

class _fromnxfunction_allargs(_fromnxfunction):

    def __call__(self, *args, **params):
        for x in args:
            res.append(masked_array(_d, mask=_m))
        return res
vstack = row_stack = _fromnxfunction_seq('vstack')
hstack = _fromnxfunction_seq('hstack')
diagflat = _fromnxfunction_single('diagflat')

def flatten_inplace(seq):
    while k != len(seq):
        while hasattr(seq[k], '__iter__'):
        k += 1
    return seq

def apply_along_axis(func1d, axis, arr, *args, **kwargs):
    indlist.remove(axis)
    i.put(indlist, ind)
    return result
apply_along_axis.__doc__ = np.apply_along_axis.__doc__

def apply_over_axes(func, a, axes):
    for axis in axes:
    return val
if apply_over_axes.__doc__ is not None:
    apply_over_axes.__doc__ = np.apply_over_axes.__doc__[:np.apply_over_axes.__doc__.find('Notes')].rstrip() + '\n\n    Examples\n    --------\n    >>> a = np.ma.arange(24).reshape(2,3,4)\n    >>> a[:,0,1] = np.ma.masked\n    >>> a[:,1,:] = np.ma.masked\n    >>> a\n    masked_array(\n      data=[[[0, --, 2, 3],\n             [--, --, --, --],\n             [8, 9, 10, 11]],\n            [[12, --, 14, 15],\n             [--, --, --, --],\n             [20, 21, 22, 23]]],\n      mask=[[[False,  True, False, False],\n             [ True,  True,  True,  True],\n             [False, False, False, False]],\n            [[False,  True, False, False],\n             [ True,  True,  True,  True],\n             [False, False, False, False]]],\n      fill_value=999999)\n    >>> np.ma.apply_over_axes(np.ma.sum, a, [0,2])\n    masked_array(\n      data=[[[46],\n             [--],\n             [124]]],\n      mask=[[[False],\n             [ True],\n             [False]]],\n      fill_value=999999)\n\n    Tuple axis arguments to ufuncs are equivalent:\n\n    >>> np.ma.sum(a, axis=(0,2)).reshape((1,-1,1))\n    masked_array(\n      data=[[[46],\n             [--],\n             [124]]],\n      mask=[[[False],\n             [ True],\n             [False]]],\n      fill_value=999999)\n    '

def average(a, axis=None, weights=None, returned=False, *, keepdims=np._NoValue):
    pass

def median(a, axis=None, out=None, overwrite_input=False, keepdims=False):
    return _ureduce(a, func=_median, keepdims=keepdims, axis=axis, out=out, overwrite_input=overwrite_input)

def _median(a, axis=None, out=None, overwrite_input=False):

    def replace_masked(s):
        pass
    replace_masked(low_high)
    return s

def compress_nd(x, axis=None):
    for ax in axis:
    return data

def compress_rowcols(x, axis=None):
    return compress_nd(x, axis=axis)

def compress_rows(a):
    return compress_rowcols(a, 0)

def compress_cols(a):
    return compress_rowcols(a, 1)

def mask_rows(a, axis=np._NoValue):
    return mask_rowcols(a, 0)

def mask_cols(a, axis=np._NoValue):
    return mask_rowcols(a, 1)

def ediff1d(arr, to_end=None, to_begin=None):
    return ed

def unique(ar1, return_index=False, return_inverse=False):
    return output

def intersect1d(ar1, ar2, assume_unique=False):
    aux.sort()
    return aux[:-1][aux[1:] == aux[:-1]]

def setxor1d(ar1, ar2, assume_unique=False):
    aux.sort()
    return aux[flag2]

def in1d(ar1, ar2, assume_unique=False, invert=False):
    pass

def isin(element, test_elements, assume_unique=False, invert=False):
    return in1d(element, test_elements, assume_unique=assume_unique, invert=invert).reshape(element.shape)

def union1d(ar1, ar2):
    return unique(ma.concatenate((ar1, ar2), axis=None))

def setdiff1d(ar1, ar2, assume_unique=False):
    return ar1[in1d(ar1, ar2, assume_unique=True, invert=True)]

def _covhelper(x, y=None, rowvar=True, allow_masked=True):
    x -= x.mean(axis=rowvar)[tup]
    return (x, xnotmask, rowvar)

def cov(x, y=None, rowvar=True, bias=False, allow_masked=True, ddof=None):
    return result

def corrcoef(x, y=None, rowvar=True, bias=np._NoValue, allow_masked=True, ddof=np._NoValue):
    return c / _denom

class MAxisConcatenator(AxisConcatenator):
    concatenate = staticmethod(concatenate)

    @classmethod
    def makemat(cls, arr):
        return array(data, mask=arr.mask)

    def __getitem__(self, key):
        return super().__getitem__(key)

class mr_class(MAxisConcatenator):

    def __init__(self):
        MAxisConcatenator.__init__(self, 0)

def ndenumerate(a, compressed=True):
    for (it, mask) in zip(np.ndenumerate(a), getmaskarray(a).flat):

def flatnotmasked_edges(a):
    pass

def notmasked_edges(a, axis=None):
    return [tuple([idx[i].min(axis).compressed() for i in range(a.ndim)]), tuple([idx[i].max(axis).compressed() for i in range(a.ndim)])]

def flatnotmasked_contiguous(a):
    for (k, g) in itertools.groupby(m.ravel()):
        i += n
    return result

def notmasked_contiguous(a, axis=None):
    for i in range(a.shape[other]):
        result.append(flatnotmasked_contiguous(a[tuple(idx)]))
    return result

def _ezclump(mask):
    return r

def clump_unmasked(a):
    return _ezclump(~mask)

def clump_masked(a):
    return _ezclump(mask)

def vander(x, n=None):
    return _vander
vander.__doc__ = ma.doc_note(np.vander.__doc__, vander.__doc__)

def polyfit(x, y, deg, rcond=None, full=False, w=None, cov=False):
    pass
polyfit.__doc__ = ma.doc_note(np.polyfit.__doc__, polyfit.__doc__)