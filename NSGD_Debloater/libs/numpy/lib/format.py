import numpy
import warnings
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


__all__ = []


EXPECTED_KEYS = {'descr', 'fortran_order', 'shape'}
MAGIC_PREFIX = b'\x93NUMPY'
MAGIC_LEN = len(MAGIC_PREFIX) + 2
ARRAY_ALIGN = 64 # plausible values are powers of 2 between 16 and 4096
BUFFER_SIZE = 2**18  # size of buffer for reading npz files in bytes
# allow growth within the address space of a 64 bit machine along one axis
GROWTH_AXIS_MAX_DIGITS = 21  # = len(str(8*2**64-1)) hypothetical int1 dtype

# difference between version 1.0 and 2.0 is a 4 byte (I) header length
# instead of 2 bytes (H) allowing storage of large structured arrays
_header_size_info = {
    (1, 0): ('<H', 'latin1'),
    (2, 0): ('<I', 'latin1'),
    (3, 0): ('<I', 'utf8'),
}

# Python's literal_eval is not actually safe for large inputs, since parsing
# may become slow or even cause interpreter crashes.
# This is an arbitrary, low limit which should make it safe in practice.
_MAX_HEADER_SIZE = 10000

def _check_version(version):
    pass  # [NSGD] 函数体被裁剪

def magic(major, minor):
    pass  # [NSGD] 函数体被裁剪

def read_magic(fp):
    pass  # [NSGD] 函数体被裁剪

def _has_metadata(dt):
    pass  # [NSGD] 函数体被裁剪

def dtype_to_descr(dtype):
    pass  # [NSGD] 函数体被裁剪

def descr_to_dtype(descr):
    pass  # [NSGD] 函数体被裁剪

def header_data_from_array_1_0(array):
    pass  # [NSGD] 函数体被裁剪


def _wrap_header(header, version):
    pass  # [NSGD] 函数体被裁剪


def _wrap_header_guess_version(header):
    pass  # [NSGD] 函数体被裁剪


def _write_array_header(fp, d, version=None):
    pass  # [NSGD] 函数体被裁剪

def write_array_header_1_0(fp, d):
    pass  # [NSGD] 函数体被裁剪


def write_array_header_2_0(fp, d):
    pass  # [NSGD] 函数体被裁剪

def read_array_header_1_0(fp, max_header_size=_MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪

def read_array_header_2_0(fp, max_header_size=_MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪


def _filter_header(s):
    pass  # [NSGD] 函数体被裁剪


def _read_array_header(fp, version, max_header_size=_MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪

def write_array(fp, array, version=None, allow_pickle=True, pickle_kwargs=None):
    pass  # [NSGD] 函数体被裁剪


def read_array(fp, allow_pickle=False, pickle_kwargs=None, *,
               max_header_size=_MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪


def open_memmap(filename, mode='r+', dtype=None, shape=None,
                fortran_order=False, version=None, *,
                max_header_size=_MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪


def _read_bytes(fp, size, error_template="ran out of data"):
    pass  # [NSGD] 函数体被裁剪
