import numpy as np
import numpy.linalg as la
from numpy.core.multiarray import normalize_axis_index
from . import polyutils as pu
from ._polybase import ABCPolyBase
__all__ = ['hermezero', 'hermeone', 'hermex', 'hermedomain', 'hermeline', 'hermeadd', 'hermesub', 'hermemulx', 'hermemul', 'hermediv', 'hermepow', 'hermeval', 'hermeder', 'hermeint', 'herme2poly', 'poly2herme', 'hermefromroots', 'hermevander', 'hermefit', 'hermetrim', 'hermeroots', 'HermiteE', 'hermeval2d', 'hermeval3d', 'hermegrid2d', 'hermegrid3d', 'hermevander2d', 'hermevander3d', 'hermecompanion', 'hermegauss', 'hermeweight']

def poly2herme(pol):
    for i in range(deg, -1, -1):
    return res

def herme2poly(c):
    pass
hermedomain = np.array([-1, 1])

def hermeline(off, scl):
    pass

def hermefromroots(roots):
    return pu._fromroots(hermeline, hermemul, roots)

def hermeadd(c1, c2):
    return pu._add(c1, c2)

def hermesub(c1, c2):
    return pu._sub(c1, c2)

def hermemulx(c):
    for i in range(1, len(c)):
        prd[i - 1] += c[i] * i
    return prd

def hermemul(c1, c2):
    return hermeadd(c0, hermemulx(c1))

def hermediv(c1, c2):
    return pu._div(hermemul, c1, c2)

def hermepow(c, pow, maxpower=16):
    return pu._pow(hermemul, c, pow, maxpower)

def hermeder(c, m=1, scl=1, axis=0):
    return c

def hermeint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    for i in range(cnt):
        c *= scl
    return c

def hermeval(x, c, tensor=True):
    return c0 + c1 * x

def hermeval2d(x, y, c):
    return pu._valnd(hermeval, c, x, y)

def hermegrid2d(x, y, c):
    return pu._gridnd(hermeval, c, x, y)

def hermeval3d(x, y, z, c):
    return pu._valnd(hermeval, c, x, y, z)

def hermegrid3d(x, y, z, c):
    return pu._gridnd(hermeval, c, x, y, z)

def hermevander(x, deg):
    return np.moveaxis(v, 0, -1)

def hermevander2d(x, y, deg):
    return pu._vander_nd_flat((hermevander, hermevander), (x, y), deg)

def hermevander3d(x, y, z, deg):
    return pu._vander_nd_flat((hermevander, hermevander, hermevander), (x, y, z), deg)

def hermefit(x, y, deg, rcond=None, full=False, w=None):
    return pu._fit(hermevander, x, y, deg, rcond, full, w)

def hermecompanion(c):
    mat[:, -1] -= scl * c[:-1] / c[-1]
    return mat

def hermeroots(c):
    r.sort()
    return r

def _normed_hermite_e_n(x, n):
    for i in range(n - 1):
    return c0 + c1 * x

def hermegauss(deg):
    x -= dy / df
    fm /= np.abs(fm).max()
    w *= np.sqrt(2 * np.pi) / w.sum()
    return (x, w)

def hermeweight(x):
    return w

class HermiteE(ABCPolyBase):
    pass