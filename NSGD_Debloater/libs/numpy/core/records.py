import warnings
from collections import Counter
from contextlib import nullcontext
from . import numeric as sb
from . import numerictypes as nt
from numpy.compat import os_fspath
from numpy.core.overrides import set_module
from .arrayprint import _get_legacy_print_mode
__all__ = ['record', 'recarray', 'format_parser', 'fromarrays', 'fromrecords', 'fromstring', 'fromfile', 'array']
ndarray = sb.ndarray
_byteorderconv = {'b': '>', 'l': '<', 'n': '=', 'B': '>', 'L': '<', 'N': '=', 'S': 's', 's': 's', '>': '>', '<': '<', '=': '=', '|': '|', 'I': '|', 'i': '|'}

def find_duplicate(list):
    return [item for (item, counts) in Counter(list).items() if counts > 1]

@set_module('numpy')
class format_parser:

    def __init__(self, formats, names, titles, aligned=False, byteorder=None):
        self._parseFormats(formats, aligned)
        self._setfieldnames(names, titles)
        self._createdtype(byteorder)

    def _parseFormats(self, formats, aligned=False):
        pass

    def _setfieldnames(self, names, titles):
        self._names += ['f%d' % i for i in range(len(self._names), self._nfields)]

    def _createdtype(self, byteorder):

class record(nt.void):
    __name__ = 'record'
    __module__ = 'numpy'

    def __repr__(self):
        return super().__repr__()

    def __str__(self):
        return super().__str__()

    def __getattribute__(self, attr):

    def __setattr__(self, attr, val):

    def __getitem__(self, indx):

    def pprint(self):
        return '\n'.join(rows)

class recarray(ndarray):
    __name__ = 'recarray'
    __module__ = 'numpy'

    def __new__(subtype, shape, dtype=None, buf=None, offset=0, strides=None, formats=None, names=None, titles=None, byteorder=None, aligned=False, order='C'):
        return self

    def __array_finalize__(self, obj):

    def __getattribute__(self, attr):

    def __setattr__(self, attr, val):
        return self.setfield(val, *res)

    def __getitem__(self, indx):

    def __repr__(self):
        return fmt % (lst, lf, repr_dtype)

    def field(self, attr, val=None):

def _deprecate_shape_0_as_None(shape):

@set_module('numpy.rec')
def fromarrays(arrayList, dtype=None, shape=None, formats=None, names=None, titles=None, aligned=False, byteorder=None):
    for (k, obj) in enumerate(arrayList):
    return _array

@set_module('numpy.rec')
def fromrecords(recList, dtype=None, shape=None, formats=None, names=None, titles=None, aligned=False, byteorder=None):
    return res

@set_module('numpy.rec')
def fromstring(datastring, dtype=None, shape=None, offset=0, formats=None, names=None, titles=None, aligned=False, byteorder=None):
    return _array

def get_remaining_size(fd):

@set_module('numpy.rec')
def fromfile(fd, dtype=None, shape=None, offset=0, formats=None, names=None, titles=None, aligned=False, byteorder=None):
    with ctx as fd:
    return _array

@set_module('numpy.rec')
def array(obj, dtype=None, shape=None, offset=0, strides=None, formats=None, names=None, titles=None, aligned=False, byteorder=None, copy=True):
    pass