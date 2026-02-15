import numpy as np

class EighResult(NamedTuple):
    pass

class QRResult(NamedTuple):
    pass

class SlogdetResult(NamedTuple):
    pass

class SVDResult(NamedTuple):
    pass

def cholesky(x: Array, /, *, upper: bool=False) -> Array:
    pass

def cross(x1: Array, x2: Array, /, *, axis: int=-1) -> Array:
    pass

def det(x: Array, /) -> Array:
    pass

def diagonal(x: Array, /, *, offset: int=0) -> Array:
    pass

def eigh(x: Array, /) -> EighResult:
    pass

def eigvalsh(x: Array, /) -> Array:
    pass

def inv(x: Array, /) -> Array:
    pass

def matmul(x1: Array, x2: Array, /) -> Array:
    pass

def matrix_norm(x: Array, /, *, keepdims: bool=False, ord: Optional[Union[int, float, Literal['fro', 'nuc']]]='fro') -> Array:
    pass

def matrix_power(x: Array, n: int, /) -> Array:
    pass

def matrix_rank(x: Array, /, *, rtol: Optional[Union[float, Array]]=None) -> Array:
    pass

def matrix_transpose(x: Array, /) -> Array:
    pass

def outer(x1: Array, x2: Array, /) -> Array:
    pass

def pinv(x: Array, /, *, rtol: Optional[Union[float, Array]]=None) -> Array:
    pass

def qr(x: Array, /, *, mode: Literal['reduced', 'complete']='reduced') -> QRResult:
    pass

def slogdet(x: Array, /) -> SlogdetResult:
    pass

def _solve(a, b):
    pass

def solve(x1: Array, x2: Array, /) -> Array:
    pass

def svd(x: Array, /, *, full_matrices: bool=True) -> SVDResult:
    pass

def svdvals(x: Array, /) -> Union[Array, Tuple[Array, ...]]:
    pass

def tensordot(x1: Array, x2: Array, /, *, axes: Union[int, Tuple[Sequence[int], Sequence[int]]]=2) -> Array:
    pass

def trace(x: Array, /, *, offset: int=0) -> Array:
    pass

def vecdot(x1: Array, x2: Array, /, *, axis: int=-1) -> Array:
    pass

def vector_norm(x: Array, /, *, axis: Optional[Union[int, Tuple[int, ...]]]=None, keepdims: bool=False, ord: Optional[Union[int, float]]=2) -> Array:
    pass