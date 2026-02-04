import os
import io

from numpy.core.overrides import set_module


_open = open


def _check_mode(mode, encoding, newline):
    pass  # [NSGD] 函数体被裁剪


# Using a class instead of a module-level dictionary
# to reduce the initial 'import numpy' overhead by
# deferring the import of lzma, bz2 and gzip until needed

# TODO: .zip support, .tar support?
class _FileOpeners:
    pass  # [NSGD] 类体被裁剪

_file_openers = _FileOpeners()

def open(path, mode='r', destpath=os.curdir, encoding=None, newline=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
class DataSource:
    pass  # [NSGD] 类体被裁剪


class Repository (DataSource):
    pass  # [NSGD] 类体被裁剪
