import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

__all__ = [
    'hermzero', 'hermone', 'hermx', 'hermdomain', 'hermline', 'hermadd',
    'hermsub', 'hermmulx', 'hermmul', 'hermdiv', 'hermpow', 'hermval',
    'hermder', 'hermint', 'herm2poly', 'poly2herm', 'hermfromroots',
    'hermvander', 'hermfit', 'hermtrim', 'hermroots', 'Hermite',
    'hermval2d', 'hermval3d', 'hermgrid2d', 'hermgrid3d', 'hermvander2d',
    'hermvander3d', 'hermcompanion', 'hermgauss', 'hermweight']

hermtrim = pu.trimcoef


def poly2herm(pol):
    pass  # [NSGD] 函数体被裁剪


def herm2poly(c):
    pass  # [NSGD] 函数体被裁剪

#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Hermite
hermdomain = np.array([-1, 1])

# Hermite coefficients representing zero.
hermzero = np.array([0])

# Hermite coefficients representing one.
hermone = np.array([1])

# Hermite coefficients representing the identity x.
hermx = np.array([0, 1/2])


def hermline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def hermfromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def hermadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermsub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermmulx(c):
    pass  # [NSGD] 函数体被裁剪


def hermmul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermdiv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermpow(c, pow, maxpower=16):
    pass  # [NSGD] 函数体被裁剪


def hermder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def hermint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def hermval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def hermval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def hermgrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def hermval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def hermgrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def hermvander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def hermvander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def hermvander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def hermfit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def hermcompanion(c):
    pass  # [NSGD] 函数体被裁剪


def hermroots(c):
    pass  # [NSGD] 函数体被裁剪


def _normed_hermite_n(x, n):
    pass  # [NSGD] 函数体被裁剪


def hermgauss(deg):
    pass  # [NSGD] 函数体被裁剪


def hermweight(x):
    pass  # [NSGD] 函数体被裁剪


#
# Hermite series class
#

class Hermite(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
