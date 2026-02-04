pass  # [NSGD] 闲置引用被裁剪

import numpy as np
from .numeric import uint8, ndarray, 
from numpy.compat import is_pathlib_path
from numpy.core.overrides import set_module

__all__ = ['memmap']

dtypedescr = dtype
valid_filemodes = ["r", "c", "r+", "w+"]
writeable_filemodes = ["r+", "w+"]

mode_equivalents = {
    "readonly":"r",
    "copyonwrite":"c",
    "readwrite":"r+",
    "write":"w+"
    }


@set_module('numpy')
class memmap(ndarray):

    __array_priority__ = -100.0

    def __new__(subtype, filename, dtype=uint8, mode='r+', offset=0,
                shape=None, order='C'):
        pass  # [NSGD] 函数体被裁剪

    def __array_finalize__(self, obj):
        pass  # [NSGD] 函数体被裁剪

    def flush(self):
        pass  # [NSGD] 函数体被裁剪

    def __array_wrap__(self, arr, context=None):
        pass  # [NSGD] 函数体被裁剪

    def __getitem__(self, index):
        pass  # [NSGD] 函数体被裁剪
