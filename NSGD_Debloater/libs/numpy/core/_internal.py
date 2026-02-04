import ast
import re
import sys
import warnings

from .multiarray import dtype, array, ndarray, 
try:
    import ctypes
except ImportError:
    ctypes = None

IS_PYPY = sys.implementation.name == 'pypy'

if sys.byteorder == 'little':
    _nbo = '<'
else:
    _nbo = '>'

def _makenames_list(adict, align):
    pass  # [NSGD] 函数体被裁剪

# Called in PyArray_DescrConverter function when
#  a dictionary without "names" and "formats"
#  fields is used as a data-type descriptor.
def _usefields(adict, align):
    pass  # [NSGD] 函数体被裁剪


# construct an array_protocol descriptor list
#  from the fields attribute of a descriptor
# This calls itself recursively but should eventually hit
#  a descriptor that has no fields and then return
#  a simple typestring

def _array_descr(descriptor):
    pass  # [NSGD] 函数体被裁剪

# Build a new array from the information in a pickle.
# Note that the name numpy.core._internal._reconstruct is embedded in
# pickles of ndarrays made with NumPy before release 1.0
# so don't remove the name here, or you'll
# break backward compatibility.
def _reconstruct(subtype, shape, dtype):
    pass  # [NSGD] 函数体被裁剪


# format_re was originally from numarray by J. Todd Miller

format_re = re.compile(r'(?P<order1>[<>|=]?)'
                       r'(?P<repeats> *[(]?[ ,0-9]*[)]? *)'
                       r'(?P<order2>[<>|=]?)'
                       r'(?P<dtype>[A-Za-z0-9.?]*(?:\[[a-zA-Z0-9,.]+\])?)')
sep_re = re.compile(r'\s*,\s*')
space_re = re.compile(r'\s+$')

# astr is a string (perhaps comma separated)

_convorder = {'=': _nbo}

def _commastring(astr):
    pass  # [NSGD] 函数体被裁剪

class dummy_ctype:
    def __init__(self, cls):
        pass  # [NSGD] 函数体被裁剪
    def __mul__(self, other):
        pass  # [NSGD] 函数体被裁剪
    def __call__(self, *other):
        pass  # [NSGD] 函数体被裁剪
    def __eq__(self, other):
        pass  # [NSGD] 函数体被裁剪
    def __ne__(self, other):
        pass  # [NSGD] 函数体被裁剪

def _getintp_ctype():
    val = _getintp_ctype.cache
    if val is not None:
        return val
    if ctypes is None:
        import numpy as np
        val = dummy_ctype(np.intp)
    else:
        char = dtype('p').char
        if char == 'i':
            val = ctypes.c_int
        elif char == 'l':
            val = ctypes.c_long
        pass  # [NSGD] 未执行If逻辑
    _getintp_ctype.cache = val
    return val
_getintp_ctype.cache = None

# Used for .ctypes attribute of ndarray

class _missing_ctypes:
    def cast(self, num, obj):
        pass  # [NSGD] 函数体被裁剪

    class c_void_p:
        def __init__(self, ptr):
            pass  # [NSGD] 函数体被裁剪


class _ctypes:
    def __init__(self, array, ptr=None):
        pass  # [NSGD] 函数体被裁剪

    def data_as(self, obj):
        pass  # [NSGD] 函数体被裁剪

    def shape_as(self, obj):
        pass  # [NSGD] 函数体被裁剪

    def strides_as(self, obj):
        pass  # [NSGD] 函数体被裁剪

    @property
    def data(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def shape(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def strides(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def _as_parameter_(self):
        pass  # [NSGD] 函数体被裁剪

    # Numpy 1.21.0, 2021-05-18

    def get_data(self):
        pass  # [NSGD] 函数体被裁剪

    def get_shape(self):
        pass  # [NSGD] 函数体被裁剪

    def get_strides(self):
        pass  # [NSGD] 函数体被裁剪

    def get_as_parameter(self):
        pass  # [NSGD] 函数体被裁剪


def _newnames(datatype, order):
    pass  # [NSGD] 函数体被裁剪

def _copy_fields(ary):
    pass  # [NSGD] 函数体被裁剪

def _promote_fields(dt1, dt2):
    pass  # [NSGD] 函数体被裁剪


def _getfield_is_safe(oldtype, newtype, offset):
    pass  # [NSGD] 函数体被裁剪

def _view_is_safe(oldtype, newtype):
    pass  # [NSGD] 函数体被裁剪

# Given a string containing a PEP 3118 format specifier,
# construct a NumPy dtype

_pep3118_native_map = {
    '?': '?',
    'c': 'S1',
    'b': 'b',
    'B': 'B',
    'h': 'h',
    'H': 'H',
    'i': 'i',
    'I': 'I',
    'l': 'l',
    'L': 'L',
    'q': 'q',
    'Q': 'Q',
    'e': 'e',
    'f': 'f',
    'd': 'd',
    'g': 'g',
    'Zf': 'F',
    'Zd': 'D',
    'Zg': 'G',
    's': 'S',
    'w': 'U',
    'O': 'O',
    'x': 'V',  # padding
}
_pep3118_native_typechars = ''.join(_pep3118_native_map.keys())

_pep3118_standard_map = {
    '?': '?',
    'c': 'S1',
    'b': 'b',
    'B': 'B',
    'h': 'i2',
    'H': 'u2',
    'i': 'i4',
    'I': 'u4',
    'l': 'i4',
    'L': 'u4',
    'q': 'i8',
    'Q': 'u8',
    'e': 'f2',
    'f': 'f',
    'd': 'd',
    'Zf': 'F',
    'Zd': 'D',
    's': 'S',
    'w': 'U',
    'O': 'O',
    'x': 'V',  # padding
}
_pep3118_standard_typechars = ''.join(_pep3118_standard_map.keys())

_pep3118_unsupported_map = {
    'u': 'UCS-2 strings',
    '&': 'pointers',
    't': 'bitfields',
    'X': 'function pointers',
}

class _Stream:
    def __init__(self, s):
        pass  # [NSGD] 函数体被裁剪

    def advance(self, n):
        pass  # [NSGD] 函数体被裁剪

    def consume(self, c):
        pass  # [NSGD] 函数体被裁剪

    def consume_until(self, c):
        pass  # [NSGD] 函数体被裁剪

    @property
    def next(self):
        pass  # [NSGD] 函数体被裁剪

    def __bool__(self):
        pass  # [NSGD] 函数体被裁剪


def _dtype_from_pep3118(spec):
    pass  # [NSGD] 函数体被裁剪

def __dtype_from_pep3118(stream, is_subdtype):
    pass  # [NSGD] 函数体被裁剪

def _fix_names(field_spec):
    pass  # [NSGD] 函数体被裁剪

def _add_trailing_padding(value, padding):
    pass  # [NSGD] 函数体被裁剪

def _prod(a):
    pass  # [NSGD] 函数体被裁剪

def _gcd(a, b):
    pass  # [NSGD] 函数体被裁剪

def _lcm(a, b):
    pass  # [NSGD] 函数体被裁剪

def array_ufunc_errmsg_formatter(dummy, ufunc, method, *inputs, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def array_function_errmsg_formatter(public_api, types):
    pass  # [NSGD] 函数体被裁剪


def _ufunc_doc_signature_formatter(ufunc):

    # input arguments are simple
    if ufunc.nin == 1:
        in_args = 'x'
    else:
        in_args = ', '.join(f'x{i+1}' for i in range(ufunc.nin))

    # output arguments are both keyword or positional
    if ufunc.nout == 0:
        out_args = ', /, out=()'
    elif ufunc.nout == 1:
        out_args = ', /, out=None'
    else:
        out_args = '[, {positional}], / [, out={default}]'.format(
            positional=', '.join(
                'out{}'.format(i+1) for i in range(ufunc.nout)),
            default=repr((None,)*ufunc.nout)
        )

    # keyword only args depend on whether this is a gufunc
    kwargs = (
        ", casting='same_kind'"
        ", order='K'"
        ", dtype=None"
        ", subok=True"
    )

    # NOTE: gufuncs may or may not support the `axis` parameter
    if ufunc.signature is None:
        kwargs = f", where=True{kwargs}[, signature, extobj]"
    else:
        kwargs += "[, signature, extobj, axes, axis]"

    # join all the parts together
    return '{name}({in_args}{out_args}, *{kwargs})'.format(
        name=ufunc.__name__,
        in_args=in_args,
        out_args=out_args,
        kwargs=kwargs
    )


def npy_ctypes_check(cls):
    # determine if a class comes from ctypes, in order to work around
    # a bug in the buffer protocol for those objects, bpo-10746
    try:
        # ctypes class are new-style, so have an __mro__. This probably fails
        # for ctypes classes with multiple inheritance.
        if IS_PYPY:
            # (..., _ctypes.basics._CData, Bufferable, object)
            ctype_base = cls.__mro__[-3]
        else:
            # # (..., _ctypes._CData, object)
            ctype_base = cls.__mro__[-2]
        # right now, they're part of the _ctypes module
        return '_ctypes' in ctype_base.__module__
    except Exception:
        return False
