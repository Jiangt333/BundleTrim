import numpy as np

def _from_ctypes_array(t):
    return np.dtype((dtype_from_ctypes_type(t._type_), (t._length_,)))

def _from_ctypes_structure(t):
    for item in t._fields_:

def _from_ctypes_scalar(t):
    if getattr(t, '__ctype_be__', None) is t:
        return np.dtype('>' + t._type_)
    elif getattr(t, '__ctype_le__', None) is t:
        return np.dtype('<' + t._type_)
    else:
        return np.dtype(t._type_)

def _from_ctypes_union(t):
    import ctypes
    for (fname, ftyp) in t._fields_:
        names.append(fname)
        formats.append(dtype_from_ctypes_type(ftyp))
        offsets.append(0)
    return np.dtype(dict(formats=formats, offsets=offsets, names=names, itemsize=ctypes.sizeof(t)))

def dtype_from_ctypes_type(t):
    import _ctypes
    if issubclass(t, _ctypes.Array):
        return _from_ctypes_array(t)
    elif issubclass(t, _ctypes._Pointer):
        raise TypeError('ctypes pointers have no dtype equivalent')
    elif issubclass(t, _ctypes.Structure):
        return _from_ctypes_structure(t)
    elif issubclass(t, _ctypes.Union):
        return _from_ctypes_union(t)
    elif isinstance(getattr(t, '_type_', None), str):
        return _from_ctypes_scalar(t)
    else:
        raise NotImplementedError('Unknown ctypes type {}'.format(t.__name__))