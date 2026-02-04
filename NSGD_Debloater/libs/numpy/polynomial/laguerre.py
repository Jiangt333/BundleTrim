import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

__all__ = [
    'lagzero', 'lagone', 'lagx', 'lagdomain', 'lagline', 'lagadd',
    'lagsub', 'lagmulx', 'lagmul', 'lagdiv', 'lagpow', 'lagval', 'lagder',
    'lagint', 'lag2poly', 'poly2lag', 'lagfromroots', 'lagvander',
    'lagfit', 'lagtrim', 'lagroots', 'Laguerre', 'lagval2d', 'lagval3d',
    'laggrid2d', 'laggrid3d', 'lagvander2d', 'lagvander3d', 'lagcompanion',
    'laggauss', 'lagweight']

lagtrim = pu.trimcoef


def poly2lag(pol):
    pass  # [NSGD] 函数体被裁剪


def lag2poly(c):
    pass  # [NSGD] 函数体被裁剪

#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Laguerre
lagdomain = np.array([0, 1])

# Laguerre coefficients representing zero.
lagzero = np.array([0])

# Laguerre coefficients representing one.
lagone = np.array([1])

# Laguerre coefficients representing the identity x.
lagx = np.array([1, -1])


def lagline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def lagfromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def lagadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def lagsub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def lagmulx(c):
    pass  # [NSGD] 函数体被裁剪


def lagmul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def lagdiv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def lagpow(c, pow, maxpower=16):
    pass  # [NSGD] 函数体被裁剪


def lagder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def lagint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def lagval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def lagval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def laggrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def lagval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def laggrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def lagvander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def lagvander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def lagvander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def lagfit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def lagcompanion(c):
    pass  # [NSGD] 函数体被裁剪


def lagroots(c):
    pass  # [NSGD] 函数体被裁剪


def laggauss(deg):
    pass  # [NSGD] 函数体被裁剪


def lagweight(x):
    pass  # [NSGD] 函数体被裁剪

#
# Laguerre series class
#

class Laguerre(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
