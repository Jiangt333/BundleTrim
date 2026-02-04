import warnings
pass  # [NSGD] 闲置引用被裁剪

from numpy.core import multiarray as mu
from numpy.core import umath as um
pass  # [NSGD] 闲置引用被裁剪
from numpy.core import numerictypes as nt
from numpy.core import _exceptions
from numpy.core._ufunc_config import _no_nep50_warning
from numpy._globals import _NoValue
from numpy.compat import pickle, 

# save those O(100) nanoseconds!
umr_maximum = um.maximum.reduce
umr_minimum = um.minimum.reduce
umr_sum = um.add.reduce
umr_prod = um.multiply.reduce
umr_any = um.logical_or.reduce
umr_all = um.logical_and.reduce

# Complex types to -> (2,)float view for fast-path computation in _var()
_complex_to_float = {
    nt.dtype(nt.csingle) : nt.dtype(nt.single),
    nt.dtype(nt.cdouble) : nt.dtype(nt.double),
}
# Special case for windows: ensure double takes precedence
if nt.dtype(nt.longdouble) != nt.dtype(nt.double):
    _complex_to_float.update({
        nt.dtype(nt.clongdouble) : nt.dtype(nt.longdouble),
    })

# avoid keyword arguments to speed up parsing, saves about 15%-20% for very
# small reductions
def _amax(a, axis=None, out=None, keepdims=False,
          initial=_NoValue, where=True):
    pass  # [NSGD] 函数体被裁剪

def _amin(a, axis=None, out=None, keepdims=False,
          initial=_NoValue, where=True):
    pass  # [NSGD] 函数体被裁剪

def _sum(a, axis=None, dtype=None, out=None, keepdims=False,
         initial=_NoValue, where=True):
    pass  # [NSGD] 函数体被裁剪

def _prod(a, axis=None, dtype=None, out=None, keepdims=False,
          initial=_NoValue, where=True):
    pass  # [NSGD] 函数体被裁剪

def _any(a, axis=None, dtype=None, out=None, keepdims=False, *, where=True):
    pass  # [NSGD] 函数体被裁剪

def _all(a, axis=None, dtype=None, out=None, keepdims=False, *, where=True):
    pass  # [NSGD] 函数体被裁剪

def _count_reduce_items(arr, axis, keepdims=False, where=True):
    pass  # [NSGD] 函数体被裁剪

# Numpy 1.17.0, 2019-02-24
# Various clip behavior deprecations, marked with _clip_dep as a prefix.

def _clip_dep_is_scalar_nan(a):
    pass  # [NSGD] 函数体被裁剪

def _clip_dep_is_byte_swapped(a):
    pass  # [NSGD] 函数体被裁剪

def _clip_dep_invoke_with_casting(ufunc, *args, out=None, casting=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪

def _clip(a, min=None, max=None, out=None, *, casting=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪

def _mean(a, axis=None, dtype=None, out=None, keepdims=False, *, where=True):
    pass  # [NSGD] 函数体被裁剪

def _var(a, axis=None, dtype=None, out=None, ddof=0, keepdims=False, *,
         where=True):
    pass  # [NSGD] 函数体被裁剪

def _std(a, axis=None, dtype=None, out=None, ddof=0, keepdims=False, *,
         where=True):
    pass  # [NSGD] 函数体被裁剪

def _ptp(a, axis=None, out=None, keepdims=False):
    pass  # [NSGD] 函数体被裁剪

def _dump(self, file, protocol=2):
    pass  # [NSGD] 函数体被裁剪

def _dumps(self, protocol=2):
    pass  # [NSGD] 函数体被裁剪
