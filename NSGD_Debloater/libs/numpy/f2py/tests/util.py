import os
import sys
import subprocess
import tempfile
import shutil
import atexit
import textwrap
import re
import pytest
import contextlib
import numpy
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

#
# Maintaining a temporary module directory
#

_module_dir = None
_module_num = 5403


def _cleanup():
    pass  # [NSGD] 函数体被裁剪


def get_module_dir():
    pass  # [NSGD] 函数体被裁剪


def get_temp_module_name():
    pass  # [NSGD] 函数体被裁剪


def _memoize(func):
    pass  # [NSGD] 函数体被裁剪


#
# Building modules
#


@_memoize
def build_module(source_files, options=[], skip=[], only=[], module_name=None):
    pass  # [NSGD] 函数体被裁剪


@_memoize
def build_code(source_code,
               options=[],
               skip=[],
               only=[],
               suffix=None,
               module_name=None):
    pass  # [NSGD] 函数体被裁剪


#
# Check if compilers are available at all...
#

_compiler_status = None


def _get_compiler_status():
    pass  # [NSGD] 函数体被裁剪


def has_c_compiler():
    pass  # [NSGD] 函数体被裁剪


def has_f77_compiler():
    pass  # [NSGD] 函数体被裁剪


def has_f90_compiler():
    pass  # [NSGD] 函数体被裁剪


#
# Building with distutils
#


@_memoize
def build_module_distutils(source_files, config_code, module_name, **kw):
    pass  # [NSGD] 函数体被裁剪


#
# Unittest convenience
#


class F2PyTest:
    pass  # [NSGD] 类体被裁剪


#
# Helper functions
#


def getpath(*a):
    pass  # [NSGD] 函数体被裁剪


@contextlib.contextmanager
def switchdir(path):
    pass  # [NSGD] 函数体被裁剪
