
import atexit
import inspect
import os
import pprint
import re
import subprocess
import textwrap

# These flags are used to compile any C++ source within Numpy.
# They are chosen to have very few runtime dependencies.
NPY_CXX_FLAGS = [
    '-std=c++11',  # Minimal standard version
    '-D__STDC_VERSION__=0',  # for compatibility with C headers
    '-fno-exceptions',  # no exception support
    '-fno-rtti']  # no runtime type information


class _Config:
    pass  # [NSGD] 类体被裁剪

class _Distutils:
    pass  # [NSGD] 类体被裁剪

_share_cache = {}
class _Cache:
    pass  # [NSGD] 类体被裁剪

class _CCompiler:
    pass  # [NSGD] 类体被裁剪

class _Feature:
    pass  # [NSGD] 类体被裁剪

class _Parse:
    pass  # [NSGD] 类体被裁剪

class CCompilerOpt(_Config, _Distutils, _Cache, _CCompiler, _Feature, _Parse):
    pass  # [NSGD] 类体被裁剪

def new_ccompiler_opt(compiler, dispatch_hpath, **kwargs):
    pass  # [NSGD] 函数体被裁剪
