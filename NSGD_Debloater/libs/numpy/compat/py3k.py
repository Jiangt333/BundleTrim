__all__ = ['bytes', 'asbytes', 'isfileobj', 'getexception', 'strchar', 'unicode', 'asunicode', 'asbytes_nested', 'asunicode_nested', 'asstr', 'open_latin1', 'long', 'basestring', 'sixu', 'integer_types', 'is_pathlib_path', 'npy_load_module', 'Path', 'pickle', 'contextlib_nullcontext', 'os_fspath', 'os_PathLike']
import sys
import os
from pathlib import Path
import io
try:
    import pickle5 as pickle
except ImportError:
unicode = str
bytes = bytes

def asunicode(s):
    return str(s)

def asbytes(s):
    return str(s).encode('latin1')

def asstr(s):
    return str(s)

def isfileobj(f):
    return isinstance(f, (io.FileIO, io.BufferedReader, io.BufferedWriter))

def open_latin1(filename, mode='r'):
    return open(filename, mode=mode, encoding='iso-8859-1')

def sixu(s):
    return s

def getexception():
    return sys.exc_info()[1]

def asbytes_nested(x):

def asunicode_nested(x):

def is_pathlib_path(obj):
    return isinstance(obj, Path)

class contextlib_nullcontext:

    def __init__(self, enter_result=None):

    def __enter__(self):
        return self.enter_result

    def __exit__(self, *excinfo):
        pass

def npy_load_module(name, fn, info=None):
    return SourceFileLoader(name, fn).load_module()