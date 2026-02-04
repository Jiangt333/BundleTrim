pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from ._array_object import Array
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行If逻辑

from typing import NamedTuple

import numpy.linalg
import numpy as np

class EighResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪

class QRResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪

class SlogdetResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪

class SVDResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪

# Note: the inclusion of the upper keyword is different from
# np.linalg.cholesky, which does not have it.
def cholesky(x: Array, /, *, upper: bool = False) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: cross is the numpy top-level namespace, not np.linalg
def cross(x1: Array, x2: Array, /, *, axis: int = -1) -> Array:
    pass  # [NSGD] 函数体被裁剪

def det(x: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: diagonal is the numpy top-level namespace, not np.linalg
def diagonal(x: Array, /, *, offset: int = 0) -> Array:
    pass  # [NSGD] 函数体被裁剪


def eigh(x: Array, /) -> EighResult:
    pass  # [NSGD] 函数体被裁剪


def eigvalsh(x: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

def inv(x: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: matmul is the numpy top-level namespace but not in np.linalg
def matmul(x1: Array, x2: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: the name here is different from norm(). The array API norm is split
# into matrix_norm and vector_norm().

# The type for ord should be Optional[Union[int, float, Literal[np.inf,
# -np.inf, 'fro', 'nuc']]], but Literal does not support floating-point
# literals.
def matrix_norm(x: Array, /, *, keepdims: bool = False, ord: Optional[Union[int, float, Literal['fro', 'nuc']]] = 'fro') -> Array:
    pass  # [NSGD] 函数体被裁剪


def matrix_power(x: Array, n: int, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: the keyword argument name rtol is different from np.linalg.matrix_rank
def matrix_rank(x: Array, /, *, rtol: Optional[Union[float, Array]] = None) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: this function is new in the array API spec. Unlike transpose, it only
# transposes the last two axes.
def matrix_transpose(x: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: outer is the numpy top-level namespace, not np.linalg
def outer(x1: Array, x2: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: the keyword argument name rtol is different from np.linalg.pinv
def pinv(x: Array, /, *, rtol: Optional[Union[float, Array]] = None) -> Array:
    pass  # [NSGD] 函数体被裁剪

def qr(x: Array, /, *, mode: Literal['reduced', 'complete'] = 'reduced') -> QRResult:
    pass  # [NSGD] 函数体被裁剪

def slogdet(x: Array, /) -> SlogdetResult:
    pass  # [NSGD] 函数体被裁剪

# Note: unlike np.linalg.solve, the array API solve() only accepts x2 as a
# vector when it is exactly 1-dimensional. All other cases treat x2 as a stack
# of matrices. The np.linalg.solve behavior of allowing stacks of both
# matrices and vectors is ambiguous c.f.
# https://github.com/numpy/numpy/issues/15349 and
# https://github.com/data-apis/array-api/issues/285.

# To workaround this, the below is the code from np.linalg.solve except
# only calling solve1 in the exactly 1D case.
def _solve(a, b):
    pass  # [NSGD] 函数体被裁剪

def solve(x1: Array, x2: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪

def svd(x: Array, /, *, full_matrices: bool = True) -> SVDResult:
    pass  # [NSGD] 函数体被裁剪

# Note: svdvals is not in NumPy (but it is in SciPy). It is equivalent to
# np.linalg.svd(compute_uv=False).
def svdvals(x: Array, /) -> Union[Array, Tuple[Array, ...]]:
    pass  # [NSGD] 函数体被裁剪

# Note: tensordot is the numpy top-level namespace but not in np.linalg

# Note: axes must be a tuple, unlike np.tensordot where it can be an array or array-like.
def tensordot(x1: Array, x2: Array, /, *, axes: Union[int, Tuple[Sequence[int], Sequence[int]]] = 2) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: trace is the numpy top-level namespace, not np.linalg
def trace(x: Array, /, *, offset: int = 0) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: vecdot is not in NumPy
def vecdot(x1: Array, x2: Array, /, *, axis: int = -1) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: the name here is different from norm(). The array API norm is split
# into matrix_norm and vector_norm().

# The type for ord should be Optional[Union[int, float, Literal[np.inf,
# -np.inf]]] but Literal does not support floating-point literals.
def vector_norm(x: Array, /, *, axis: Optional[Union[int, Tuple[int, ...]]] = None, keepdims: bool = False, ord: Optional[Union[int, float]] = 2) -> Array:
    pass  # [NSGD] 函数体被裁剪

__all__ = ['cholesky', 'cross', 'det', 'diagonal', 'eigh', 'eigvalsh', 'inv', 'matmul', 'matrix_norm', 'matrix_power', 'matrix_rank', 'matrix_transpose', 'outer', 'pinv', 'qr', 'slogdet', 'solve', 'svd', 'svdvals', 'tensordot', 'trace', 'vecdot', 'vector_norm']
