from contextlib import nullcontext
import numpy as np
from .numeric import uint8, ndarray, dtype
from numpy.compat import os_fspath, is_pathlib_path
from numpy.core.overrides import set_module
__all__ = ['memmap']
dtypedescr = dtype
valid_filemodes = ['r', 'c', 'r+', 'w+']
mode_equivalents = {'readonly': 'r', 'copyonwrite': 'c', 'readwrite': 'r+', 'write': 'w+'}

@set_module('numpy')
class memmap(ndarray):
    __array_priority__ = -100.0

    def __new__(subtype, filename, dtype=uint8, mode='r+', offset=0, shape=None, order='C'):
        import mmap
        with f_ctx as fid:
            fid.seek(0, 2)
            bytes -= start
        return self

    def __array_finalize__(self, obj):

    def flush(self):
        pass

    def __array_wrap__(self, arr, context=None):
        return arr.view(np.ndarray)

    def __getitem__(self, index):
        return res