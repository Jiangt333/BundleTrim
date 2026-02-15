import ast
import re
import sys
import warnings
from .multiarray import dtype, array, ndarray, promote_types
try:
    import ctypes
except ImportError:
IS_PYPY = sys.implementation.name == 'pypy'
if sys.byteorder == 'little':
    _nbo = '<'

def _makenames_list(adict, align):
    for (fname, obj) in adict.items():
        allfields.append((fname, format, num, title))
    allfields.sort(key=lambda x: x[2])
    return (names, formats, offsets, titles)

def _usefields(adict, align):
    return dtype({'names': names, 'formats': formats, 'offsets': offsets, 'titles': titles}, align)

def _array_descr(descriptor):
    for field in ordered_fields:
        offset += field[0].itemsize
        result.append(tup)
    return result

def _reconstruct(subtype, shape, dtype):
    return ndarray.__new__(subtype, shape, dtype)
format_re = re.compile('(?P<order1>[<>|=]?)(?P<repeats> *[(]?[ ,0-9]*[)]? *)(?P<order2>[<>|=]?)(?P<dtype>[A-Za-z0-9.?]*(?:\\[[a-zA-Z0-9,.]+\\])?)')
sep_re = re.compile('\\s*,\\s*')
space_re = re.compile('\\s+$')
_convorder = {'=': _nbo}

def _commastring(astr):
    while startindex < len(astr):
        result.append(newitem)
    return result

class dummy_ctype:

    def __init__(self, cls):

    def __mul__(self, other):
        return self

    def __call__(self, *other):
        return self._cls(other)

    def __eq__(self, other):
        return self._cls == other._cls

    def __ne__(self, other):
        return self._cls != other._cls

def _getintp_ctype():
    val = _getintp_ctype.cache
    if val is not None:
        return val
    if ctypes is None:
        import numpy as np
    else:
        char = dtype('p').char
        if char == 'i':
        elif char == 'l':
            val = ctypes.c_long
    _getintp_ctype.cache = val
    return val
_getintp_ctype.cache = None

class _missing_ctypes:

    def cast(self, num, obj):
        return num.value

    class c_void_p:

        def __init__(self, ptr):

class _ctypes:

    def __init__(self, array, ptr=None):

    def data_as(self, obj):
        return ptr

    def shape_as(self, obj):
        return (obj * self._arr.ndim)(*self._arr.shape)

    def strides_as(self, obj):
        return (obj * self._arr.ndim)(*self._arr.strides)

    @property
    def data(self):
        return self._data.value

    @property
    def shape(self):
        return self.shape_as(_getintp_ctype())

    @property
    def strides(self):
        return self.strides_as(_getintp_ctype())

    @property
    def _as_parameter_(self):
        return self.data_as(ctypes.c_void_p)

    def get_data(self):
        warnings.warn('"get_data" is deprecated. Use "data" instead', DeprecationWarning, stacklevel=2)
        return self.data

    def get_shape(self):
        warnings.warn('"get_shape" is deprecated. Use "shape" instead', DeprecationWarning, stacklevel=2)
        return self.shape

    def get_strides(self):
        warnings.warn('"get_strides" is deprecated. Use "strides" instead', DeprecationWarning, stacklevel=2)
        return self.strides

    def get_as_parameter(self):
        warnings.warn('"get_as_parameter" is deprecated. Use "_as_parameter_" instead', DeprecationWarning, stacklevel=2)
        return self._as_parameter_

def _newnames(datatype, order):
    raise ValueError(f'unsupported order value: {order}')

def _copy_fields(ary):
    return array(ary, dtype=copy_dtype, copy=True)

def _promote_fields(dt1, dt2):
    for name in dt1.names:
    return res

def _getfield_is_safe(oldtype, newtype, offset):
    return

def _view_is_safe(oldtype, newtype):
    return
_pep3118_native_map = {'?': '?', 'c': 'S1', 'b': 'b', 'B': 'B', 'h': 'h', 'H': 'H', 'i': 'i', 'I': 'I', 'l': 'l', 'L': 'L', 'q': 'q', 'Q': 'Q', 'e': 'e', 'f': 'f', 'd': 'd', 'g': 'g', 'Zf': 'F', 'Zd': 'D', 'Zg': 'G', 's': 'S', 'w': 'U', 'O': 'O', 'x': 'V'}
_pep3118_native_typechars = ''.join(_pep3118_native_map.keys())
_pep3118_standard_map = {'?': '?', 'c': 'S1', 'b': 'b', 'B': 'B', 'h': 'i2', 'H': 'u2', 'i': 'i4', 'I': 'u4', 'l': 'i4', 'L': 'u4', 'q': 'i8', 'Q': 'u8', 'e': 'f2', 'f': 'f', 'd': 'd', 'Zf': 'F', 'Zd': 'D', 's': 'S', 'w': 'U', 'O': 'O', 'x': 'V'}
_pep3118_standard_typechars = ''.join(_pep3118_standard_map.keys())
_pep3118_unsupported_map = {'u': 'UCS-2 strings', '&': 'pointers', 't': 'bitfields', 'X': 'function pointers'}

class _Stream:

    def __init__(self, s):

    def advance(self, n):
        return res

    def consume(self, c):
        return False

    def consume_until(self, c):

    @property
    def next(self):
        return self.s[0]

    def __bool__(self):
        return bool(self.s)

def _dtype_from_pep3118(spec):
    return dtype

def __dtype_from_pep3118(stream, is_subdtype):
    while stream:
        offset += value.itemsize
        offset += extra_offset
    return (ret, common_alignment)

def _fix_names(field_spec):
    for (i, name) in enumerate(names):
        while True:

def _add_trailing_padding(value, padding):
    field_spec['itemsize'] += padding
    return dtype(field_spec)

def _prod(a):
    for x in a:
        p *= x
    return p

def _gcd(a, b):
    while b:
    return a

def _lcm(a, b):
    return a // _gcd(a, b) * b

def array_ufunc_errmsg_formatter(dummy, ufunc, method, *inputs, **kwargs):
    return 'operand type(s) all returned NotImplemented from __array_ufunc__({!r}, {!r}, {}): {}'.format(ufunc, method, args_string, types_string)

def array_function_errmsg_formatter(public_api, types):
    return "no implementation found for '{}' on types that implement __array_function__: {}".format(func_name, list(types))

def _ufunc_doc_signature_formatter(ufunc):
    if ufunc.nin == 1:
        in_args = 'x'
    else:
        in_args = ', '.join((f'x{i + 1}' for i in range(ufunc.nin)))
    if ufunc.nout == 0:
    elif ufunc.nout == 1:
        out_args = ', /, out=None'
    kwargs = ", casting='same_kind', order='K', dtype=None, subok=True"
    if ufunc.signature is None:
        kwargs = f', where=True{kwargs}[, signature, extobj]'
    else:
        kwargs += '[, signature, extobj, axes, axis]'
    return '{name}({in_args}{out_args}, *{kwargs})'.format(name=ufunc.__name__, in_args=in_args, out_args=out_args, kwargs=kwargs)

def npy_ctypes_check(cls):
    try:
        if IS_PYPY:
        else:
            ctype_base = cls.__mro__[-2]
        return '_ctypes' in ctype_base.__module__
    except Exception:
        return False