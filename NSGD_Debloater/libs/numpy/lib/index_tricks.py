import functools
import sys
import math
import warnings

import numpy.core.numeric as _nx
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy.matrixlib as matrixlib
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


__all__ = [
    'ravel_multi_index', 'unravel_index', 'mgrid', 'ogrid', 'r_', 'c_',
    's_', 'index_exp', 'ix_', 'ndenumerate', 'ndindex', 'fill_diagonal',
    'diag_indices', 'diag_indices_from'
]


def _ix__dispatcher(*args):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ix__dispatcher)
def ix_(*args):
    pass  # [NSGD] 函数体被裁剪


class nd_grid:
    pass  # [NSGD] 类体被裁剪


class MGridClass(nd_grid):
    pass  # [NSGD] 类体被裁剪


mgrid = MGridClass()


class OGridClass(nd_grid):
    pass  # [NSGD] 类体被裁剪


ogrid = OGridClass()


class AxisConcatenator:
    pass  # [NSGD] 类体被裁剪

# separate classes are used here instead of just making r_ = concatentor(0),
# etc. because otherwise we couldn't get the doc string to come out right
# in help(r_)


class RClass(AxisConcatenator):
    pass  # [NSGD] 类体被裁剪


r_ = RClass()


class CClass(AxisConcatenator):
    pass  # [NSGD] 类体被裁剪


c_ = CClass()


@set_module('numpy')
class ndenumerate:
    pass  # [NSGD] 类体被裁剪


@set_module('numpy')
class ndindex:
    pass  # [NSGD] 类体被裁剪


# You can do all this with slice() plus a few special objects,
# but there's a lot to remember. This version is simpler because
# it uses the standard array indexing syntax.
#
# Written by Konrad Hinsen <hinsen@cnrs-orleans.fr>
# last revision: 1999-7-23
#
# Cosmetic changes by T. Oliphant 2001
#
#

class IndexExpression:
    pass  # [NSGD] 类体被裁剪


index_exp = IndexExpression(maketuple=True)
s_ = IndexExpression(maketuple=False)

# End contribution from Konrad.


# The following functions complement those in twodim_base, but are
# applicable to N-dimensions.


def _fill_diagonal_dispatcher(a, val, wrap=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fill_diagonal_dispatcher)
def fill_diagonal(a, val, wrap=False):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def diag_indices(n, ndim=2):
    pass  # [NSGD] 函数体被裁剪


def _diag_indices_from(arr):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_diag_indices_from)
def diag_indices_from(arr):
    pass  # [NSGD] 函数体被裁剪
