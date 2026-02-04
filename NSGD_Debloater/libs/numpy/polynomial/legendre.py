import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

__all__ = [
    'legzero', 'legone', 'legx', 'legdomain', 'legline', 'legadd',
    'legsub', 'legmulx', 'legmul', 'legdiv', 'legpow', 'legval', 'legder',
    'legint', 'leg2poly', 'poly2leg', 'legfromroots', 'legvander',
    'legfit', 'legtrim', 'legroots', 'Legendre', 'legval2d', 'legval3d',
    'leggrid2d', 'leggrid3d', 'legvander2d', 'legvander3d', 'legcompanion',
    'leggauss', 'legweight']

legtrim = pu.trimcoef


def poly2leg(pol):
    pass  # [NSGD] 函数体被裁剪


def leg2poly(c):
    pass  # [NSGD] 函数体被裁剪

#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Legendre
legdomain = np.array([-1, 1])

# Legendre coefficients representing zero.
legzero = np.array([0])

# Legendre coefficients representing one.
legone = np.array([1])

# Legendre coefficients representing the identity x.
legx = np.array([0, 1])


def legline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def legfromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def legadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def legsub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def legmulx(c):
    pass  # [NSGD] 函数体被裁剪


def legmul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def legdiv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def legpow(c, pow, maxpower=16):
    pass  # [NSGD] 函数体被裁剪


def legder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def legint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def legval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def legval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def leggrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def legval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def leggrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def legvander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def legvander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def legvander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def legfit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def legcompanion(c):
    pass  # [NSGD] 函数体被裁剪


def legroots(c):
    pass  # [NSGD] 函数体被裁剪


def leggauss(deg):
    pass  # [NSGD] 函数体被裁剪


def legweight(x):
    pass  # [NSGD] 函数体被裁剪

#
# Legendre series class
#

class Legendre(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
