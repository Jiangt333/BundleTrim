import numpy as np
import numpy.linalg as la
from numpy.core.multiarray import normalize_axis_index
from . import polyutils as pu
from ._polybase import ABCPolyBase
__all__ = ['hermzero', 'hermone', 'hermx', 'hermdomain', 'hermline', 'hermadd', 'hermsub', 'hermmulx', 'hermmul', 'hermdiv', 'hermpow', 'hermval', 'hermder', 'hermint', 'herm2poly', 'poly2herm', 'hermfromroots', 'hermvander', 'hermfit', 'hermtrim', 'hermroots', 'Hermite', 'hermval2d', 'hermval3d', 'hermgrid2d', 'hermgrid3d', 'hermvander2d', 'hermvander3d', 'hermcompanion', 'hermgauss', 'hermweight']

def poly2herm(pol):
    for i in range(deg, -1, -1):
    return res

def herm2poly(c):
    pass
hermdomain = np.array([-1, 1])

def hermline(off, scl):
    pass

def hermfromroots(roots):
    return pu._fromroots(hermline, hermmul, roots)

def hermadd(c1, c2):
    return pu._add(c1, c2)

def hermsub(c1, c2):
    return pu._sub(c1, c2)

def hermmulx(c):
    for i in range(1, len(c)):
        prd[i - 1] += c[i] * i
    return prd

def hermmul(c1, c2):
    return hermadd(c0, hermmulx(c1) * 2)

def hermdiv(c1, c2):
    return pu._div(hermmul, c1, c2)

def hermpow(c, pow, maxpower=16):
    return pu._pow(hermmul, c, pow, maxpower)

def hermder(c, m=1, scl=1, axis=0):
    return c

def hermint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    for i in range(cnt):
        c *= scl
    return c

def hermval(x, c, tensor=True):
    return c0 + c1 * x2

def hermval2d(x, y, c):
    return pu._valnd(hermval, c, x, y)

def hermgrid2d(x, y, c):
    return pu._gridnd(hermval, c, x, y)

def hermval3d(x, y, z, c):
    return pu._valnd(hermval, c, x, y, z)

def hermgrid3d(x, y, z, c):
    return pu._gridnd(hermval, c, x, y, z)

def hermvander(x, deg):
    return np.moveaxis(v, 0, -1)

def hermvander2d(x, y, deg):
    return pu._vander_nd_flat((hermvander, hermvander), (x, y), deg)

def hermvander3d(x, y, z, deg):
    return pu._vander_nd_flat((hermvander, hermvander, hermvander), (x, y, z), deg)

def hermfit(x, y, deg, rcond=None, full=False, w=None):
    return pu._fit(hermvander, x, y, deg, rcond, full, w)

def hermcompanion(c):
    mat[:, -1] -= scl * c[:-1] / (2.0 * c[-1])
    return mat

def hermroots(c):
    r.sort()
    return r

def _normed_hermite_n(x, n):
    for i in range(n - 1):
    return c0 + c1 * x * np.sqrt(2)

def hermgauss(deg):
    x -= dy / df
    fm /= np.abs(fm).max()
    w *= np.sqrt(np.pi) / w.sum()
    return (x, w)

def hermweight(x):
    return w

class Hermite(ABCPolyBase):
    pass