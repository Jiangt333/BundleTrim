pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array

import numpy as np


# Note: the descending keyword argument is new in this function
def argsort(
    x: Array, /, *, axis: int = -1, descending: bool = False, stable: bool = True
) -> Array:
    pass  # [NSGD] 函数体被裁剪

# Note: the descending keyword argument is new in this function
def sort(
    x: Array, /, *, axis: int = -1, descending: bool = False, stable: bool = True
) -> Array:
    pass  # [NSGD] 函数体被裁剪
