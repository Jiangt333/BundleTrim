import numpy as np
import numpy.linalg as la
from numpy.core.multiarray import normalize_axis_index
from . import polyutils as pu
from ._polybase import ABCPolyBase
__all__ = ['chebzero', 'chebone', 'chebx', 'chebdomain', 'chebline', 'chebadd', 'chebsub', 'chebmulx', 'chebmul', 'chebdiv', 'chebpow', 'chebval', 'chebder', 'chebint', 'cheb2poly', 'poly2cheb', 'chebfromroots', 'chebvander', 'chebfit', 'chebtrim', 'chebroots', 'chebpts1', 'chebpts2', 'Chebyshev', 'chebval2d', 'chebval3d', 'chebgrid2d', 'chebgrid3d', 'chebvander2d', 'chebvander3d', 'chebcompanion', 'chebgauss', 'chebweight', 'chebinterpolate']

def _cseries_to_zseries(c):
    return zs + zs[::-1]

def _zseries_to_cseries(zs):
    c[1:n] *= 2
    return c

def _zseries_mul(z1, z2):
    return np.convolve(z1, z2)

def _zseries_div(z1, z2):
    pass

def _zseries_der(zs):
    zs *= np.arange(-n, n + 1) * 2
    return d

def _zseries_int(zs):
    zs[:n] /= div[:n]
    zs[n + 1:] /= div[n + 1:]
    return zs

def poly2cheb(pol):
    for i in range(deg, -1, -1):
    return res

def cheb2poly(c):
    pass
chebdomain = np.array([-1, 1])

def chebline(off, scl):
    pass

def chebfromroots(roots):
    return pu._fromroots(chebline, chebmul, roots)

def chebadd(c1, c2):
    return pu._add(c1, c2)

def chebsub(c1, c2):
    return pu._sub(c1, c2)

def chebmulx(c):
    return prd

def chebmul(c1, c2):
    return pu.trimseq(ret)

def chebdiv(c1, c2):
    pass

def chebpow(c, pow, maxpower=16):
    pass

def chebder(c, m=1, scl=1, axis=0):
    return c

def chebint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    for i in range(cnt):
        c *= scl
    return c

def chebval(x, c, tensor=True):
    return c0 + c1 * x

def chebval2d(x, y, c):
    return pu._valnd(chebval, c, x, y)

def chebgrid2d(x, y, c):
    return pu._gridnd(chebval, c, x, y)

def chebval3d(x, y, z, c):
    return pu._valnd(chebval, c, x, y, z)

def chebgrid3d(x, y, z, c):
    return pu._gridnd(chebval, c, x, y, z)

def chebvander(x, deg):
    return np.moveaxis(v, 0, -1)

def chebvander2d(x, y, deg):
    return pu._vander_nd_flat((chebvander, chebvander), (x, y), deg)

def chebvander3d(x, y, z, deg):
    return pu._vander_nd_flat((chebvander, chebvander, chebvander), (x, y, z), deg)

def chebfit(x, y, deg, rcond=None, full=False, w=None):
    return pu._fit(chebvander, x, y, deg, rcond, full, w)

def chebcompanion(c):
    mat[:, -1] -= c[:-1] / c[-1] * (scl / scl[-1]) * 0.5
    return mat

def chebroots(c):
    r.sort()
    return r

def chebinterpolate(func, deg, args=()):
    c[0] /= order
    c[1:] /= 0.5 * order
    return c

def chebgauss(deg):
    return (x, w)

def chebweight(x):
    return w

def chebpts1(npts):
    return np.sin(x)

def chebpts2(npts):
    return np.cos(x)

class Chebyshev(ABCPolyBase):

    @classmethod
    def interpolate(cls, func, deg, domain=None, args=()):
        return cls(coef, domain=domain)
    domain = np.array(chebdomain)