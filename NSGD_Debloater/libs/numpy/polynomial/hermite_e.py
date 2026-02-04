import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

__all__ = [
    'hermezero', 'hermeone', 'hermex', 'hermedomain', 'hermeline',
    'hermeadd', 'hermesub', 'hermemulx', 'hermemul', 'hermediv',
    'hermepow', 'hermeval', 'hermeder', 'hermeint', 'herme2poly',
    'poly2herme', 'hermefromroots', 'hermevander', 'hermefit', 'hermetrim',
    'hermeroots', 'HermiteE', 'hermeval2d', 'hermeval3d', 'hermegrid2d',
    'hermegrid3d', 'hermevander2d', 'hermevander3d', 'hermecompanion',
    'hermegauss', 'hermeweight']

hermetrim = pu.trimcoef


def poly2herme(pol):
    pass  # [NSGD] 函数体被裁剪


def herme2poly(c):
    pass  # [NSGD] 函数体被裁剪

#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Hermite
hermedomain = np.array([-1, 1])

# Hermite coefficients representing zero.
hermezero = np.array([0])

# Hermite coefficients representing one.
hermeone = np.array([1])

# Hermite coefficients representing the identity x.
hermex = np.array([0, 1])


def hermeline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def hermefromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def hermeadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermesub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermemulx(c):
    pass  # [NSGD] 函数体被裁剪


def hermemul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermediv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def hermepow(c, pow, maxpower=16):
    pass  # [NSGD] 函数体被裁剪


def hermeder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def hermeint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def hermeval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def hermeval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def hermegrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def hermeval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def hermegrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def hermevander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def hermevander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def hermevander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def hermefit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def hermecompanion(c):
    pass  # [NSGD] 函数体被裁剪


def hermeroots(c):
    pass  # [NSGD] 函数体被裁剪


def _normed_hermite_e_n(x, n):
    pass  # [NSGD] 函数体被裁剪


def hermegauss(deg):
    pass  # [NSGD] 函数体被裁剪


def hermeweight(x):
    pass  # [NSGD] 函数体被裁剪


#
# HermiteE series class
#

class HermiteE(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
