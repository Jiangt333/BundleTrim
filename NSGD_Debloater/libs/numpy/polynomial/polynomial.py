__all__ = ['polyzero', 'polyone', 'polyx', 'polydomain', 'polyline', 'polyadd', 'polysub', 'polymulx', 'polymul', 'polydiv', 'polypow', 'polyval', 'polyvalfromroots', 'polyder', 'polyint', 'polyfromroots', 'polyvander', 'polyfit', 'polytrim', 'polyroots', 'Polynomial', 'polyval2d', 'polyval3d', 'polygrid2d', 'polygrid3d', 'polyvander2d', 'polyvander3d']
import numpy as np
import numpy.linalg as la
from numpy.core.multiarray import normalize_axis_index
from . import polyutils as pu
from ._polybase import ABCPolyBase
polydomain = np.array([-1, 1])

def polyline(off, scl):
    pass

def polyfromroots(roots):
    return pu._fromroots(polyline, polymul, roots)

def polyadd(c1, c2):
    return pu._add(c1, c2)

def polysub(c1, c2):
    return pu._sub(c1, c2)

def polymulx(c):
    return prd

def polymul(c1, c2):
    return pu.trimseq(ret)

def polydiv(c1, c2):
    pass

def polypow(c, pow, maxpower=None):
    return pu._pow(np.convolve, c, pow, maxpower)

def polyder(c, m=1, scl=1, axis=0):
    return c

def polyint(c, m=1, k=[], lbnd=0, scl=1, axis=0):
    for i in range(cnt):
        c *= scl
    return c

def polyval(x, c, tensor=True):
    for i in range(2, len(c) + 1):
    return c0

def polyvalfromroots(x, r, tensor=True):
    return np.prod(x - r, axis=0)

def polyval2d(x, y, c):
    return pu._valnd(polyval, c, x, y)

def polygrid2d(x, y, c):
    return pu._gridnd(polyval, c, x, y)

def polyval3d(x, y, z, c):
    return pu._valnd(polyval, c, x, y, z)

def polygrid3d(x, y, z, c):
    return pu._gridnd(polyval, c, x, y, z)

def polyvander(x, deg):
    return np.moveaxis(v, 0, -1)

def polyvander2d(x, y, deg):
    return pu._vander_nd_flat((polyvander, polyvander), (x, y), deg)

def polyvander3d(x, y, z, deg):
    return pu._vander_nd_flat((polyvander, polyvander, polyvander), (x, y, z), deg)

def polyfit(x, y, deg, rcond=None, full=False, w=None):
    return pu._fit(polyvander, x, y, deg, rcond, full, w)

def polycompanion(c):
    mat[:, -1] -= c[:-1] / c[-1]
    return mat

def polyroots(c):
    r.sort()
    return r

class Polynomial(ABCPolyBase):

    @classmethod
    def _str_term_unicode(cls, i, arg_str):

    @staticmethod
    def _str_term_ascii(i, arg_str):

    @staticmethod
    def _repr_latex_term(i, arg_str, needs_parens):