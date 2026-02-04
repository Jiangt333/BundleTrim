import numpy as np
import numpy.linalg as la
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._polybase import ABCPolyBase

__all__ = [
    'chebzero', 'chebone', 'chebx', 'chebdomain', 'chebline', 'chebadd',
    'chebsub', 'chebmulx', 'chebmul', 'chebdiv', 'chebpow', 'chebval',
    'chebder', 'chebint', 'cheb2poly', 'poly2cheb', 'chebfromroots',
    'chebvander', 'chebfit', 'chebtrim', 'chebroots', 'chebpts1',
    'chebpts2', 'Chebyshev', 'chebval2d', 'chebval3d', 'chebgrid2d',
    'chebgrid3d', 'chebvander2d', 'chebvander3d', 'chebcompanion',
    'chebgauss', 'chebweight', 'chebinterpolate']

chebtrim = pu.trimcoef

#
# A collection of functions for manipulating z-series. These are private
# functions and do minimal error checking.
#

def _cseries_to_zseries(c):
    pass  # [NSGD] 函数体被裁剪


def _zseries_to_cseries(zs):
    pass  # [NSGD] 函数体被裁剪


def _zseries_mul(z1, z2):
    pass  # [NSGD] 函数体被裁剪


def _zseries_div(z1, z2):
    pass  # [NSGD] 函数体被裁剪


def _zseries_der(zs):
    pass  # [NSGD] 函数体被裁剪


def _zseries_int(zs):
    pass  # [NSGD] 函数体被裁剪

#
# Chebyshev series functions
#


def poly2cheb(pol):
    pass  # [NSGD] 函数体被裁剪


def cheb2poly(c):
    pass  # [NSGD] 函数体被裁剪


#
# These are constant arrays are of integer type so as to be compatible
# with the widest range of other types, such as Decimal.
#

# Chebyshev default domain.
chebdomain = np.array([-1, 1])

# Chebyshev coefficients representing zero.
chebzero = np.array([0])

# Chebyshev coefficients representing one.
chebone = np.array([1])

# Chebyshev coefficients representing the identity x.
chebx = np.array([0, 1])


def chebline(off, scl):
    pass  # [NSGD] 函数体被裁剪


def chebfromroots(roots):
    pass  # [NSGD] 函数体被裁剪


def chebadd(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def chebsub(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def chebmulx(c):
    pass  # [NSGD] 函数体被裁剪


def chebmul(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def chebdiv(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def chebpow(c, pow, maxpower=16):
    pass  # [NSGD] 函数体被裁剪


def chebder(c, m=1, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def chebint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    pass  # [NSGD] 函数体被裁剪


def chebval(x, c, tensor=True):
    pass  # [NSGD] 函数体被裁剪


def chebval2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def chebgrid2d(x, y, c):
    pass  # [NSGD] 函数体被裁剪


def chebval3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def chebgrid3d(x, y, z, c):
    pass  # [NSGD] 函数体被裁剪


def chebvander(x, deg):
    pass  # [NSGD] 函数体被裁剪


def chebvander2d(x, y, deg):
    pass  # [NSGD] 函数体被裁剪


def chebvander3d(x, y, z, deg):
    pass  # [NSGD] 函数体被裁剪


def chebfit(x, y, deg, rcond=None, full=False, w=None):
    pass  # [NSGD] 函数体被裁剪


def chebcompanion(c):
    pass  # [NSGD] 函数体被裁剪


def chebroots(c):
    pass  # [NSGD] 函数体被裁剪


def chebinterpolate(func, deg, args=()):
    pass  # [NSGD] 函数体被裁剪


def chebgauss(deg):
    pass  # [NSGD] 函数体被裁剪


def chebweight(x):
    pass  # [NSGD] 函数体被裁剪


def chebpts1(npts):
    pass  # [NSGD] 函数体被裁剪


def chebpts2(npts):
    pass  # [NSGD] 函数体被裁剪


#
# Chebyshev series class
#

class Chebyshev(ABCPolyBase):
    pass  # [NSGD] 类体被裁剪
