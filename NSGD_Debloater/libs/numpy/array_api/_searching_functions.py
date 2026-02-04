pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array
pass  # [NSGD] 闲置引用被裁剪

from typing import Optional, Tuple

import numpy as np


def argmax(x: Array, /, *, axis: Optional[int] = None, keepdims: bool = False) -> Array:
    pass  # [NSGD] 函数体被裁剪


def argmin(x: Array, /, *, axis: Optional[int] = None, keepdims: bool = False) -> Array:
    pass  # [NSGD] 函数体被裁剪


def nonzero(x: Array, /) -> Tuple[Array, ...]:
    pass  # [NSGD] 函数体被裁剪


def where(condition: Array, x1: Array, x2: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪
