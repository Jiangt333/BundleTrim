import functools
import operator
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_array_function_like_doc, set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


__all__ = [
    'diag', 'diagflat', 'eye', 'fliplr', 'flipud', 'tri', 'triu',
    'tril', 'vander', 'histogram2d', 'mask_indices', 'tril_indices',
    'tril_indices_from', 'triu_indices', 'triu_indices_from', ]


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


i1 = iinfo(int8)
i2 = iinfo(int16)
i4 = iinfo(int32)


def _min_int(low, high):
    pass  # [NSGD] 函数体被裁剪


def _flip_dispatcher(m):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_flip_dispatcher)
def fliplr(m):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_flip_dispatcher)
def flipud(m):
    pass  # [NSGD] 函数体被裁剪


def _eye_dispatcher(N, M=None, k=None, dtype=None, order=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def eye(N, M=None, k=0, dtype=float, order='C', *, like=None):
    pass  # [NSGD] 函数体被裁剪


_eye_with_like = array_function_dispatch(
    _eye_dispatcher, use_like=True
)(eye)


def _diag_dispatcher(v, k=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_diag_dispatcher)
def diag(v, k=0):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_diag_dispatcher)
def diagflat(v, k=0):
    pass  # [NSGD] 函数体被裁剪


def _tri_dispatcher(N, M=None, k=None, dtype=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def tri(N, M=None, k=0, dtype=float, *, like=None):
    pass  # [NSGD] 函数体被裁剪


_tri_with_like = array_function_dispatch(
    _tri_dispatcher, use_like=True
)(tri)


def _trilu_dispatcher(m, k=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trilu_dispatcher)
def tril(m, k=0):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trilu_dispatcher)
def triu(m, k=0):
    pass  # [NSGD] 函数体被裁剪


def _vander_dispatcher(x, N=None, increasing=None):
    pass  # [NSGD] 函数体被裁剪


# Originally borrowed from John Hunter and matplotlib
@array_function_dispatch(_vander_dispatcher)
def vander(x, N=None, increasing=False):
    pass  # [NSGD] 函数体被裁剪


def _histogram2d_dispatcher(x, y, bins=None, range=None, density=None,
                            weights=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_histogram2d_dispatcher)
def histogram2d(x, y, bins=10, range=None, density=None, weights=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def mask_indices(n, mask_func, k=0):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def tril_indices(n, k=0, m=None):
    pass  # [NSGD] 函数体被裁剪


def _trilu_indices_form_dispatcher(arr, k=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trilu_indices_form_dispatcher)
def tril_indices_from(arr, k=0):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def triu_indices(n, k=0, m=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trilu_indices_form_dispatcher)
def triu_indices_from(arr, k=0):
    pass  # [NSGD] 函数体被裁剪
