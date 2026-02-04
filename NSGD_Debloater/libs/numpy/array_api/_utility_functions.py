pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array

from typing import Optional, Tuple, Union

import numpy as np


def all(
    x: Array,
    /,
    *,
    axis: Optional[Union[int, Tuple[int, ...]]] = None,
    keepdims: bool = False,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def any(
    x: Array,
    /,
    *,
    axis: Optional[Union[int, Tuple[int, ...]]] = None,
    keepdims: bool = False,
) -> Array:
    pass  # [NSGD] 函数体被裁剪
