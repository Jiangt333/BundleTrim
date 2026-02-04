__all__ = ['bytes', 'asbytes', 'isfileobj', 'getexception', 'strchar',
           'unicode', 'asunicode', 'asbytes_nested', 'asunicode_nested',
           'asstr', 'open_latin1', 'long', 'basestring', 'sixu',
           'integer_types', 'is_pathlib_path', 'npy_load_module', 'Path',
           'pickle', 'contextlib_nullcontext', 'os_fspath', 'os_PathLike']

import sys
import os
pass  # [NSGD] 闲置引用被裁剪
import io
pass  # [NSGD] 未执行Try块

long = int
integer_types = (int,)
basestring = str
unicode = str
bytes = bytes

def asunicode(s):
    pass  # [NSGD] 函数体被裁剪

def asbytes(s):
    pass  # [NSGD] 函数体被裁剪

def asstr(s):
    pass  # [NSGD] 函数体被裁剪

def isfileobj(f):
    pass  # [NSGD] 函数体被裁剪

def open_latin1(filename, mode='r'):
    pass  # [NSGD] 函数体被裁剪

def sixu(s):
    pass  # [NSGD] 函数体被裁剪

strchar = 'U'

def getexception():
    pass  # [NSGD] 函数体被裁剪

def asbytes_nested(x):
    pass  # [NSGD] 函数体被裁剪

def asunicode_nested(x):
    pass  # [NSGD] 函数体被裁剪

def is_pathlib_path(obj):
    pass  # [NSGD] 函数体被裁剪

# from Python 3.7
class contextlib_nullcontext:
    pass  # [NSGD] 类体被裁剪


def npy_load_module(name, fn, info=None):
    pass  # [NSGD] 函数体被裁剪


os_fspath = os.fspath
os_PathLike = os.PathLike
