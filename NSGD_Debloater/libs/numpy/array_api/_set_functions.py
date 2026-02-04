pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array

from typing import NamedTuple

import numpy as np

# Note: np.unique() is split into four functions in the array API:
# unique_all, unique_counts, unique_inverse, and unique_values (this is done
# to remove polymorphic return types).

# Note: The various unique() functions are supposed to return multiple NaNs.
# This does not match the NumPy behavior, however, this is currently left as a
# TODO in this implementation as this behavior may be reverted in np.unique().
# See https://github.com/numpy/numpy/issues/20326.

# Note: The functions here return a namedtuple (np.unique() returns a normal
# tuple).

class UniqueAllResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪


class UniqueCountsResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪


class UniqueInverseResult(NamedTuple):
    pass  # [NSGD] 类体被裁剪


def unique_all(x: Array, /) -> UniqueAllResult:
    pass  # [NSGD] 函数体被裁剪


def unique_counts(x: Array, /) -> UniqueCountsResult:
    pass  # [NSGD] 函数体被裁剪


def unique_inverse(x: Array, /) -> UniqueInverseResult:
    pass  # [NSGD] 函数体被裁剪


def unique_values(x: Array, /) -> Array:
    pass  # [NSGD] 函数体被裁剪
