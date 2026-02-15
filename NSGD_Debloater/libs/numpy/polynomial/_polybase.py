import os
import abc
import numbers
import numpy as np
from . import polyutils as pu
__all__ = ['ABCPolyBase']

class ABCPolyBase(abc.ABC):
    __hash__ = None
    __array_ufunc__ = None

    @property
    def symbol(self):
        return self._symbol

    @property
    @abc.abstractmethod
    def domain(self):
        pass

    @property
    @abc.abstractmethod
    def window(self):
        pass

    @property
    @abc.abstractmethod
    def basis_name(self):
        pass

    @staticmethod
    @abc.abstractmethod
    def _add(c1, c2):
        pass

    @staticmethod
    @abc.abstractmethod
    def _sub(c1, c2):
        pass

    @staticmethod
    @abc.abstractmethod
    def _mul(c1, c2):
        pass

    @staticmethod
    @abc.abstractmethod
    def _div(c1, c2):
        pass

    @staticmethod
    @abc.abstractmethod
    def _pow(c, pow, maxpower=None):
        pass

    @staticmethod
    @abc.abstractmethod
    def _val(x, c):
        pass

    @staticmethod
    @abc.abstractmethod
    def _int(c, m, k, lbnd, scl):
        pass

    @staticmethod
    @abc.abstractmethod
    def _der(c, m, scl):
        pass

    @staticmethod
    @abc.abstractmethod
    def _fit(x, y, deg, rcond, full):
        pass

    @staticmethod
    @abc.abstractmethod
    def _line(off, scl):
        pass

    @staticmethod
    @abc.abstractmethod
    def _roots(c):
        pass

    @staticmethod
    @abc.abstractmethod
    def _fromroots(r):
        pass

    def has_samecoef(self, other):
        pass

    def has_samedomain(self, other):
        return np.all(self.domain == other.domain)

    def has_samewindow(self, other):
        return np.all(self.window == other.window)

    def has_sametype(self, other):
        return isinstance(other, self.__class__)

    def _get_coefficients(self, other):
        return other

    def __init__(self, coef, domain=None, window=None, symbol='x'):

    def __repr__(self):
        return f"{name}({coef}, domain={domain}, window={window}, symbol='{self.symbol}')"

    def __format__(self, fmt_str):
        return self._generate_string(self._str_term_unicode)

    def __str__(self):
        return self._generate_string(self._str_term_ascii)

    def _generate_string(self, term_method):
        for (i, coef) in enumerate(self.coef[1:]):
            out += ' '
            next_term += term_method(power, self.symbol)
            out += next_term
        return out

    @classmethod
    def _str_term_unicode(cls, i, arg_str):
        return f'·{cls.basis_name}{i.translate(cls._subscript_mapping)}({arg_str})'

    @classmethod
    def _str_term_ascii(cls, i, arg_str):
        return f' {cls.basis_name}_{i}({arg_str})'

    @classmethod
    def _repr_latex_term(cls, i, arg_str, needs_parens):
        return f'{{{cls.basis_name}}}_{{{i}}}({arg_str})'

    @staticmethod
    def _repr_latex_scalar(x, parens=False):
        return '\\text{{{}}}'.format(pu.format_float(x, parens=parens))

    def _repr_latex_(self):
        for (i, c) in enumerate(self.coef):
            parts.append(part)
        return f'${self.symbol} \\mapsto {body}$'

    def __getstate__(self):
        return ret

    def __setstate__(self, dict):

    def __call__(self, arg):
        return self._val(arg, self.coef)

    def __iter__(self):
        return iter(self.coef)

    def __len__(self):
        return len(self.coef)

    def __neg__(self):
        return self.__class__(-self.coef, self.domain, self.window, self.symbol)

    def __pos__(self):
        return self

    def __add__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __sub__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __mul__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __truediv__(self, other):
        return self.__floordiv__(other)

    def __floordiv__(self, other):
        return res[0]

    def __mod__(self, other):
        return res[1]

    def __divmod__(self, other):
        return (quo, rem)

    def __pow__(self, other):
        return res

    def __radd__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __rsub__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __rmul__(self, other):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def __rdiv__(self, other):
        return self.__rfloordiv__(other)

    def __rtruediv__(self, other):
        return NotImplemented

    def __rfloordiv__(self, other):
        return res[0]

    def __rmod__(self, other):
        return res[1]

    def __rdivmod__(self, other):
        return (quo, rem)

    def __eq__(self, other):
        return res

    def __ne__(self, other):
        return not self.__eq__(other)

    def copy(self):
        return self.__class__(self.coef, self.domain, self.window, self.symbol)

    def degree(self):
        return len(self) - 1

    def cutdeg(self, deg):
        return self.truncate(deg + 1)

    def trim(self, tol=0):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def truncate(self, size):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def convert(self, domain=None, kind=None, window=None):
        return self(kind.identity(domain, window=window, symbol=self.symbol))

    def mapparms(self):
        return pu.mapparms(self.domain, self.window)

    def integ(self, m=1, k=[], lbnd=None):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def deriv(self, m=1):
        return self.__class__(coef, self.domain, self.window, self.symbol)

    def roots(self):
        return pu.mapdomain(roots, self.window, self.domain)

    def linspace(self, n=100, domain=None):
        return (x, y)

    @classmethod
    def fit(cls, x, y, deg, domain=None, rcond=None, full=False, w=None, window=None, symbol='x'):
        pass

    @classmethod
    def fromroots(cls, roots, domain=[], window=None, symbol='x'):
        return cls(coef, domain=domain, window=window, symbol=symbol)

    @classmethod
    def identity(cls, domain=None, window=None, symbol='x'):
        return cls(coef, domain, window, symbol)

    @classmethod
    def basis(cls, deg, domain=None, window=None, symbol='x'):
        return cls([0] * ideg + [1], domain, window, symbol)

    @classmethod
    def cast(cls, series, domain=None, window=None):
        return series.convert(domain, cls, window)