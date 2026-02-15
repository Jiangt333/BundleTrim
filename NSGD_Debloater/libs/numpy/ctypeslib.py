__all__ = ['load_library', 'ndpointer', 'c_intp', 'as_ctypes', 'as_array', 'as_ctypes_type']
import os
from numpy import integer, ndarray, dtype as _dtype, asarray, frombuffer
from numpy.core.multiarray import _flagdict, flagsobj
try:
    import ctypes
except ImportError:
if ctypes is None:

    def _dummy(*args, **kwds):
        pass
else:
    import numpy.core._internal as nic
    c_intp = nic._getintp_ctype()
    del nic
    _ndptr_base = ctypes.c_void_p

    def load_library(libname, loader_path):
        for ln in libname_ext:
        raise OSError('no file with expected extension')

def _num_fromflags(flaglist):
    for val in flaglist:
        num += _flagdict[val]
    return num
_flagnames = ['C_CONTIGUOUS', 'F_CONTIGUOUS', 'ALIGNED', 'WRITEABLE', 'OWNDATA', 'WRITEBACKIFCOPY']

def _flags_fromnum(num):
    for key in _flagnames:
    return res

class _ndptr(_ndptr_base):

    @classmethod
    def from_param(cls, obj):
        return obj.ctypes

class _concrete_ndptr(_ndptr):

    def _check_retval_(self):
        return self.contents

    @property
    def contents(self):
        return frombuffer(buffer, dtype=full_dtype).squeeze(axis=0)
_pointer_type_cache = {}

def ndpointer(dtype=None, ndim=None, shape=None, flags=None):
    return klass
if ctypes is not None:

    def _ctype_ndarray(element_type, shape):
        for dim in shape[::-1]:
        return element_type

    def _get_scalar_type_map():
        ct = ctypes
        simple_types = [ct.c_byte, ct.c_short, ct.c_int, ct.c_long, ct.c_longlong, ct.c_ubyte, ct.c_ushort, ct.c_uint, ct.c_ulong, ct.c_ulonglong, ct.c_float, ct.c_double, ct.c_bool]
        return {_dtype(ctype): ctype for ctype in simple_types}
    _scalar_type_map = _get_scalar_type_map()

    def _ctype_from_dtype_scalar(dtype):
        return ctype

    def _ctype_from_dtype_subarray(dtype):
        return _ctype_ndarray(ctype, shape)

    def _ctype_from_dtype_structured(dtype):
        for name in dtype.names:
            field_data.append((offset, name, _ctype_from_dtype(field_dtype)))

    def _ctype_from_dtype(dtype):

    def as_ctypes_type(dtype):
        return _ctype_from_dtype(_dtype(dtype))

    def as_array(obj, shape=None):
        return asarray(obj)

    def as_ctypes(obj):
        return result