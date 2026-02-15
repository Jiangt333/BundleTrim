import numpy as np
import numpy.linalg as la
from numpy.core.multiarray import normalize_axis_index
from . import polyutils as pu
from ._polybase import ABCPolyBase
__all__ = ['legzero', 'legone', 'legx', 'legdomain', 'legline', 'legadd', 'legsub', 'legmulx', 'legmul', 'legdiv', 'legpow', 'legval', 'legder', 'legint', 'leg2poly', 'poly2leg', 'legfromroots', 'legvander', 'legfit', 'legtrim', 'legroots', 'Legendre', 'legval2d', 'legval3d', 'leggrid2d', 'leggrid3d', 'legvander2d', 'legvander3d', 'legcompanion', 'leggauss', 'legweight']

def poly2leg(pol):
    for i in range(deg, -1, -1):
    return res

def leg2poly(c):
    pass
legdomain = np.array([-1, 1])

def legline(off, scl):
    pass

def legfromroots(roots):
    return pu._fromroots(legline, legmul, roots)

def legadd(c1, c2):
    return pu._add(c1, c2)

def legsub(c1, c2):
    return pu._sub(c1, c2)

def legmulx(c):
    for i in range(1, len(c)):
        prd[k] += c[i] * i / s
    return prd

def legmul(c1, c2):
    return legadd(c0, legmulx(c1))

def legdiv(c1, c2):
    return pu._div(legmul, c1, c2)

def legpow(c, pow, maxpower=16):
    return pu._pow(legmul, c, pow, maxpower)

def legder(c, m=1, scl=1, axis=0):
    return c

def legint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    for i in range(cnt):
        c *= scl
    return c

def legval(x, c, tensor=True):
    return c0 + c1 * x

def legval2d(x, y, c):
    return pu._valnd(legval, c, x, y)

def leggrid2d(x, y, c):
    return pu._gridnd(legval, c, x, y)

def legval3d(x, y, z, c):
    return pu._valnd(legval, c, x, y, z)

def leggrid3d(x, y, z, c):
    return pu._gridnd(legval, c, x, y, z)

def legvander(x, deg):
    return np.moveaxis(v, 0, -1)

def legvander2d(x, y, deg):
    return pu._vander_nd_flat((legvander, legvander), (x, y), deg)

def legvander3d(x, y, z, deg):
    return pu._vander_nd_flat((legvander, legvander, legvander), (x, y, z), deg)

def legfit(x, y, deg, rcond=None, full=False, w=None):
    return pu._fit(legvander, x, y, deg, rcond, full, w)

def legcompanion(c):
    mat[:, -1] -= c[:-1] / c[-1] * (scl / scl[-1]) * (n / (2 * n - 1))
    return mat

def legroots(c):
    r.sort()
    return r

def leggauss(deg):
    x -= dy / df
    fm /= np.abs(fm).max()
    df /= np.abs(df).max()
    w *= 2.0 / w.sum()
    return (x, w)

def legweight(x):
    return w

class Legendre(ABCPolyBase):
    pass