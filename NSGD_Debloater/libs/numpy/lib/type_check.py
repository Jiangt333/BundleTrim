import functools
import warnings

__all__ = ['iscomplexobj', 'isrealobj', 'imag', 'iscomplex',
           'isreal', 'nan_to_num', 'real', 'real_if_close',
           'typename', 'asfarray', 'mintypecode',
           'common_type']

import numpy.core.numeric as _nx
from numpy.core.numeric import asarray, asanyarray, 
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


_typecodes_by_elsize = 'GDFgdfQqLlIiHhBb?'


@set_module('numpy')
def mintypecode(typechars, typeset='GDFgdf', default='d'):
    pass  # [NSGD] 函数体被裁剪


def _asfarray_dispatcher(a, dtype=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_asfarray_dispatcher)
def asfarray(a, dtype=_nx.float_):
    pass  # [NSGD] 函数体被裁剪


def _real_dispatcher(val):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_real_dispatcher)
def real(val):
    pass  # [NSGD] 函数体被裁剪


def _imag_dispatcher(val):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_imag_dispatcher)
def imag(val):
    pass  # [NSGD] 函数体被裁剪


def _is_type_dispatcher(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_is_type_dispatcher)
def iscomplex(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_is_type_dispatcher)
def isreal(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_is_type_dispatcher)
def iscomplexobj(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_is_type_dispatcher)
def isrealobj(x):
    pass  # [NSGD] 函数体被裁剪

#-----------------------------------------------------------------------------

def _getmaxmin(t):
    pass  # [NSGD] 函数体被裁剪


def _nan_to_num_dispatcher(x, copy=None, nan=None, posinf=None, neginf=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nan_to_num_dispatcher)
def nan_to_num(x, copy=True, nan=0.0, posinf=None, neginf=None):
    pass  # [NSGD] 函数体被裁剪

#-----------------------------------------------------------------------------

def _real_if_close_dispatcher(a, tol=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_real_if_close_dispatcher)
def real_if_close(a, tol=100):
    pass  # [NSGD] 函数体被裁剪


#-----------------------------------------------------------------------------

_namefromtype = {'S1': 'character',
                 '?': 'bool',
                 'b': 'signed char',
                 'B': 'unsigned char',
                 'h': 'short',
                 'H': 'unsigned short',
                 'i': 'integer',
                 'I': 'unsigned integer',
                 'l': 'long integer',
                 'L': 'unsigned long integer',
                 'q': 'long long integer',
                 'Q': 'unsigned long long integer',
                 'f': 'single precision',
                 'd': 'double precision',
                 'g': 'long precision',
                 'F': 'complex single precision',
                 'D': 'complex double precision',
                 'G': 'complex long double precision',
                 'S': 'string',
                 'U': 'unicode',
                 'V': 'void',
                 'O': 'object'
                 }

@set_module('numpy')
def typename(char):
    pass  # [NSGD] 函数体被裁剪

#-----------------------------------------------------------------------------

#determine the "minimum common type" for a group of arrays.
array_type = [[_nx.half, _nx.single, _nx.double, _nx.longdouble],
              [None, _nx.csingle, _nx.cdouble, _nx.clongdouble]]
array_precision = {_nx.half: 0,
                   _nx.single: 1,
                   _nx.double: 2,
                   _nx.longdouble: 3,
                   _nx.csingle: 1,
                   _nx.cdouble: 2,
                   _nx.clongdouble: 3}


def _common_type_dispatcher(*arrays):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_common_type_dispatcher)
def common_type(*arrays):
    pass  # [NSGD] 函数体被裁剪
