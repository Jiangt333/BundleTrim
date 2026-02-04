__all__ = ['poly', 'roots', 'polyint', 'polyder', 'polyadd',
           'polysub', 'polymul', 'polydiv', 'polyval', 'poly1d',
           'polyfit', 'RankWarning']

import functools
import re
import warnings
import numpy.core.numeric as NX

from numpy.core import (isscalar, )
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.lib.type_check import iscomplex, real, 
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


@set_module('numpy')
class RankWarning(UserWarning):
    pass


def _poly_dispatcher(seq_of_zeros):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_poly_dispatcher)
def poly(seq_of_zeros):
    pass  # [NSGD] 函数体被裁剪


def _roots_dispatcher(p):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_roots_dispatcher)
def roots(p):
    pass  # [NSGD] 函数体被裁剪


def _polyint_dispatcher(p, m=None, k=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_polyint_dispatcher)
def polyint(p, m=1, k=None):
    pass  # [NSGD] 函数体被裁剪


def _polyder_dispatcher(p, m=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_polyder_dispatcher)
def polyder(p, m=1):
    pass  # [NSGD] 函数体被裁剪


def _polyfit_dispatcher(x, y, deg, rcond=None, full=None, w=None, cov=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_polyfit_dispatcher)
def polyfit(x, y, deg, rcond=None, full=False, w=None, cov=False):
    pass  # [NSGD] 函数体被裁剪


def _polyval_dispatcher(p, x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_polyval_dispatcher)
def polyval(p, x):
    pass  # [NSGD] 函数体被裁剪


def _binary_op_dispatcher(a1, a2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def polyadd(a1, a2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def polysub(a1, a2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def polymul(a1, a2):
    pass  # [NSGD] 函数体被裁剪


def _polydiv_dispatcher(u, v):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_polydiv_dispatcher)
def polydiv(u, v):
    pass  # [NSGD] 函数体被裁剪

_poly_mat = re.compile(r"\*\*([0-9]*)")
def _raise_power(astr, wrap=70):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
class poly1d:
    __hash__ = None

    @property
    def coeffs(self):
        pass  # [NSGD] 函数体被裁剪

    @coeffs.setter
    def coeffs(self, value):
        pass  # [NSGD] 函数体被裁剪

    @property
    def variable(self):
        pass  # [NSGD] 函数体被裁剪

    # calculated attributes
    @property
    def order(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def roots(self):
        pass  # [NSGD] 函数体被裁剪

    # our internal _coeffs property need to be backed by __dict__['coeffs'] for
    # scipy to work correctly.
    @property
    def _coeffs(self):
        pass  # [NSGD] 函数体被裁剪
    @_coeffs.setter
    def _coeffs(self, coeffs):
        pass  # [NSGD] 函数体被裁剪

    # alias attributes
    r = roots
    c = coef = coefficients = coeffs
    o = order

    def __init__(self, c_or_r, r=False, variable=None):
        pass  # [NSGD] 函数体被裁剪

    def __array__(self, t=None):
        pass  # [NSGD] 函数体被裁剪

    def __repr__(self):
        pass  # [NSGD] 函数体被裁剪

    def __len__(self):
        pass  # [NSGD] 函数体被裁剪

    def __str__(self):
        pass  # [NSGD] 函数体被裁剪

    def __call__(self, val):
        pass  # [NSGD] 函数体被裁剪

    def __neg__(self):
        pass  # [NSGD] 函数体被裁剪

    def __pos__(self):
        pass  # [NSGD] 函数体被裁剪

    def __mul__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __rmul__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __add__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __radd__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __pow__(self, val):
        pass  # [NSGD] 函数体被裁剪

    def __sub__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __rsub__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __div__(self, other):
        pass  # [NSGD] 函数体被裁剪

    __truediv__ = __div__

    def __rdiv__(self, other):
        pass  # [NSGD] 函数体被裁剪

    __rtruediv__ = __rdiv__

    def __eq__(self, other):
        pass  # [NSGD] 函数体被裁剪

    def __ne__(self, other):
        pass  # [NSGD] 函数体被裁剪


    def __getitem__(self, val):
        pass  # [NSGD] 函数体被裁剪

    def __setitem__(self, key, val):
        pass  # [NSGD] 函数体被裁剪

    def __iter__(self):
        pass  # [NSGD] 函数体被裁剪

    def integ(self, m=1, k=0):
        pass  # [NSGD] 函数体被裁剪

    def deriv(self, m=1):
        pass  # [NSGD] 函数体被裁剪

# Stuff to do on module import

warnings.simplefilter('always', RankWarning)
