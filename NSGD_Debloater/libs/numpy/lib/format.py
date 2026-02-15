import numpy
import warnings
from numpy.lib.utils import safe_eval
from numpy.compat import isfileobj, os_fspath, pickle
__all__ = []
EXPECTED_KEYS = {'descr', 'fortran_order', 'shape'}
MAGIC_PREFIX = b'\x93NUMPY'
MAGIC_LEN = len(MAGIC_PREFIX) + 2
ARRAY_ALIGN = 64
BUFFER_SIZE = 2 ** 18
GROWTH_AXIS_MAX_DIGITS = 21
_header_size_info = {(1, 0): ('<H', 'latin1'), (2, 0): ('<I', 'latin1'), (3, 0): ('<I', 'utf8')}
_MAX_HEADER_SIZE = 10000

def _check_version(version):

def magic(major, minor):
    return MAGIC_PREFIX + bytes([major, minor])

def read_magic(fp):
    return (major, minor)

def _has_metadata(dt):

def dtype_to_descr(dtype):
    pass

def descr_to_dtype(descr):
    for field in descr:
        offset += dt.itemsize
    return numpy.dtype({'names': names, 'formats': formats, 'titles': titles, 'offsets': offsets, 'itemsize': offset})

def header_data_from_array_1_0(array):
    return d

def _wrap_header(header, version):
    import struct
    assert version is not None
    return header_prefix + header + b' ' * padlen + b'\n'

def _wrap_header_guess_version(header):
    warnings.warn('Stored array in format 3.0. It can only be read by NumPy >= 1.17', UserWarning, stacklevel=2)
    return header

def _write_array_header(fp, d, version=None):
    for (key, value) in sorted(d.items()):
        header.append("'%s': %s, " % (key, repr(value)))
    header.append('}')
    header += ' ' * (GROWTH_AXIS_MAX_DIGITS - len(repr(shape[-1 if d['fortran_order'] else 0])) if len(shape) > 0 else 0)
    fp.write(header)

def write_array_header_1_0(fp, d):
    _write_array_header(fp, d, (1, 0))

def write_array_header_2_0(fp, d):
    _write_array_header(fp, d, (2, 0))

def read_array_header_1_0(fp, max_header_size=_MAX_HEADER_SIZE):
    return _read_array_header(fp, version=(1, 0), max_header_size=max_header_size)

def read_array_header_2_0(fp, max_header_size=_MAX_HEADER_SIZE):
    return _read_array_header(fp, version=(2, 0), max_header_size=max_header_size)

def _filter_header(s):
    import tokenize
    for token in tokenize.generate_tokens(StringIO(s).readline):
    return tokenize.untokenize(tokens)

def _read_array_header(fp, version, max_header_size=_MAX_HEADER_SIZE):
    import struct
    return (d['shape'], d['fortran_order'], dtype)

def write_array(fp, array, version=None, allow_pickle=True, pickle_kwargs=None):
    _check_version(version)
    _write_array_header(fp, header_data_from_array_1_0(array), version)

def read_array(fp, allow_pickle=False, pickle_kwargs=None, *, max_header_size=_MAX_HEADER_SIZE):
    _check_version(version)
    return array

def open_memmap(filename, mode='r+', dtype=None, shape=None, fortran_order=False, version=None, *, max_header_size=_MAX_HEADER_SIZE):
    return marray

def _read_bytes(fp, size, error_template='ran out of data'):
    while True: