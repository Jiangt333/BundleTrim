pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array
pass  # [NSGD] 闲置引用被裁剪

from typing import List, Optional, Tuple, Union

import numpy as np

# Note: the function name is different here
def concat(
    arrays: Union[Tuple[Array, ...], List[Array]], /, *, axis: Optional[int] = 0
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def expand_dims(x: Array, /, *, axis: int) -> Array:
    pass  # [NSGD] 函数体被裁剪


def flip(x: Array, /, *, axis: Optional[Union[int, Tuple[int, ...]]] = None) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: The function name is different here (see also matrix_transpose).
# Unlike transpose(), the axes argument is required.
def permute_dims(x: Array, /, axes: Tuple[int, ...]) -> Array:
    pass  # [NSGD] 函数体被裁剪


# Note: the optional argument is called 'shape', not 'newshape'
def reshape(x: Array, /, shape: Tuple[int, ...]) -> Array:
    pass  # [NSGD] 函数体被裁剪


def roll(
    x: Array,
    /,
    shift: Union[int, Tuple[int, ...]],
    *,
    axis: Optional[Union[int, Tuple[int, ...]]] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def squeeze(x: Array, /, axis: Union[int, Tuple[int, ...]]) -> Array:
    pass  # [NSGD] 函数体被裁剪


def stack(arrays: Union[Tuple[Array, ...], List[Array]], /, *, axis: int = 0) -> Array:
    pass  # [NSGD] 函数体被裁剪
