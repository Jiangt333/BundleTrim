import os
import sys
import textwrap
import types
import re
import warnings
import functools
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
from numpy.core import ndarray, ufunc, 
import numpy as np

__all__ = [
    'issubclass_', 'issubsctype', 'issubdtype', 'deprecate',
    'deprecate_with_doc', 'get_include', 'info', 'source', 'who',
    'lookfor', 'byte_bounds', 'safe_eval', 'show_runtime'
    ]


def show_runtime():
    pass  # [NSGD] 函数体被裁剪


def get_include():
    pass  # [NSGD] 函数体被裁剪


class _Deprecate:

    def __init__(self, old_name=None, new_name=None, message=None):
        pass  # [NSGD] 函数体被裁剪

    def __call__(self, func, *args, **kwargs):
        pass  # [NSGD] 函数体被裁剪


def _get_indent(lines):
    pass  # [NSGD] 函数体被裁剪


def deprecate(*args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def deprecate_with_doc(msg):
    pass  # [NSGD] 函数体被裁剪


#--------------------------------------------
# Determine if two arrays can share memory
#--------------------------------------------

def byte_bounds(a):
    pass  # [NSGD] 函数体被裁剪


#-----------------------------------------------------------------------------
# Function for output and information on the variables used.
#-----------------------------------------------------------------------------


def who(vardict=None):
    pass  # [NSGD] 函数体被裁剪

#-----------------------------------------------------------------------------


# NOTE:  pydoc defines a help function which works similarly to this
#  except it uses a pager to take over the screen.

# combine name and arguments and split to multiple lines of width
# characters.  End lines on a comma and begin argument list indented with
# the rest of the arguments.
def _split_line(name, arguments, width):
    pass  # [NSGD] 函数体被裁剪

_namedict = None
_dictlist = None

# Traverse all module directories underneath globals
# to see if something is defined
def _makenamedict(module='numpy'):
    pass  # [NSGD] 函数体被裁剪


def _info(obj, output=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def info(object=None, maxwidth=76, output=None, toplevel='numpy'):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def source(object, output=sys.stdout):
    pass  # [NSGD] 函数体被裁剪


# Cache for lookfor: {id(module): {name: (docstring, kind, index), ...}...}
# where kind: "func", "class", "module", "object"
# and index: index in breadth-first namespace traversal
_lookfor_caches = {}

# regexp whose match indicates that the string may contain a function
# signature
_function_signature_re = re.compile(r"[a-z0-9_]+\(.*[,=].*\)", re.I)


@set_module('numpy')
def lookfor(what, module=None, import_modules=True, regenerate=False,
            output=None):
    pass  # [NSGD] 函数体被裁剪

def _lookfor_generate_cache(module, import_modules, regenerate):
    pass  # [NSGD] 函数体被裁剪

def _getmembers(item):
    pass  # [NSGD] 函数体被裁剪


def safe_eval(source):
    pass  # [NSGD] 函数体被裁剪


def _median_nancheck(data, result, axis):
    pass  # [NSGD] 函数体被裁剪

def _opt_info():
    pass  # [NSGD] 函数体被裁剪
#-----------------------------------------------------------------------------
