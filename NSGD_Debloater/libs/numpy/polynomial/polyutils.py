import operator
import functools
import warnings

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = [
    'RankWarning', 'as_series', 'trimseq',
    'trimcoef', 'getdomain', 'mapdomain', 'mapparms',
    'format_float']

#
# Warnings and Exceptions
#

class RankWarning(UserWarning):
    pass

#
# Helper functions to convert inputs to 1-D arrays
#
def trimseq(seq):
    pass  # [NSGD] 函数体被裁剪


def as_series(alist, trim=True):
    pass  # [NSGD] 函数体被裁剪


def trimcoef(c, tol=0):
    pass  # [NSGD] 函数体被裁剪

def getdomain(x):
    pass  # [NSGD] 函数体被裁剪

def mapparms(old, new):
    pass  # [NSGD] 函数体被裁剪

def mapdomain(x, old, new):
    pass  # [NSGD] 函数体被裁剪


def _nth_slice(i, ndim):
    pass  # [NSGD] 函数体被裁剪


def _vander_nd(vander_fs, points, degrees):
    pass  # [NSGD] 函数体被裁剪


def _vander_nd_flat(vander_fs, points, degrees):
    pass  # [NSGD] 函数体被裁剪


def _fromroots(line_f, mul_f, roots):
    pass  # [NSGD] 函数体被裁剪


def _valnd(val_f, c, *args):
    pass  # [NSGD] 函数体被裁剪


def _gridnd(val_f, c, *args):
    pass  # [NSGD] 函数体被裁剪


def _div(mul_f, c1, c2):
    pass  # [NSGD] 函数体被裁剪


def _add(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def _sub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def _fit(vander_f, x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def _pow(mul_f, c, pow, maxpower):
    pass  # [NSGD] 函数体被裁剪


def _deprecate_as_int(x, desc):
    pass  # [NSGD] 函数体被裁剪


def format_float(x, parens=False):
    pass  # [NSGD] 函数体被裁剪
