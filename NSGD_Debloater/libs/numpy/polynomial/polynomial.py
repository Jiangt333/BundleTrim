__all__ = [
    'polyzero', 'polyone', 'polyx', 'polydomain', 'polyline', 'polyadd',
    'polysub', 'polymulx', 'polymul', 'polydiv', 'polypow', 'polyval',
    'polyvalfromroots', 'polyder', 'polyint', 'polyfromroots', 'polyvander',
    'polyfit', 'polytrim', 'polyroots', 'Polynomial', 'polyval2d', 'polyval3d',
    'polygrid2d', 'polygrid3d', 'polyvander2d', 'polyvander3d']

import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

polytrim = pu.trimcoef

#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Polynomial default domain.
polydomain = np.array([-1, 1])

# Polynomial coefficients representing zero.
polyzero = np.array([0])

# Polynomial coefficients representing one.
polyone = np.array([1])

# Polynomial coefficients representing the identity x.
polyx = np.array([0, 1])

#
# Polynomial series functions
#


def polyline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def polyfromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def polyadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def polysub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def polymulx(c):
    pass  # [NSGD] 函数体被裁剪


def polymul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def polydiv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def polypow(c, pow, maxpower=None):
    pass  # [NSGD] 函数体被裁剪


def polyder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def polyint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def polyval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def polyvalfromroots(x, r, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def polyval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def polygrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def polyval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def polygrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def polyvander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def polyvander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def polyvander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def polyfit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def polycompanion(c):
    pass  # [NSGD] 函数体被裁剪


def polyroots(c):
    pass  # [NSGD] 函数体被裁剪


#
# polynomial class
#

class Polynomial(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
