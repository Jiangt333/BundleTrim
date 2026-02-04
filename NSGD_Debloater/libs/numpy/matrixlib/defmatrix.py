__all__ = ['matrix', 'bmat', 'mat', 'asmatrix']

import sys
import warnings
import ast
import numpy.core.numeric as N
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪


def _convert_from_string(data):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def asmatrix(data, dtype=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
class matrix(N.ndarray):
    pass  # [NSGD] 类体被裁剪

def _from_string(str, gdict, ldict):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def bmat(obj, ldict=None, gdict=None):
    pass  # [NSGD] 函数体被裁剪

mat = asmatrix
