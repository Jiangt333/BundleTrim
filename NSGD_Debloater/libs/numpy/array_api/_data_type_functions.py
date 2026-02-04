pass  # [NSGD] 闲置引用被裁剪

from ._array_object import Array
from ._dtypes import _all_dtypes, 

from dataclasses import dataclass
from typing import TYPE_CHECKING, List, Tuple, Union
pass  # [NSGD] 未执行If逻辑

import numpy as np


# Note: astype is a function, not an array method as in NumPy.
def astype(x: Array, dtype: Dtype, /, *, copy: bool = True) -> Array:
    pass  # [NSGD] 函数体被裁剪


def broadcast_arrays(*arrays: Array) -> List[Array]:
    pass  # [NSGD] 函数体被裁剪


def broadcast_to(x: Array, /, shape: Tuple[int, ...]) -> Array:
    pass  # [NSGD] 函数体被裁剪


def can_cast(from_: Union[Dtype, Array], to: Dtype, /) -> bool:
    pass  # [NSGD] 函数体被裁剪


# These are internal objects for the return types of finfo and iinfo, since
# the NumPy versions contain extra data that isn't part of the spec.
@dataclass
class finfo_object:
    pass  # [NSGD] 类体被裁剪


@dataclass
class iinfo_object:
    pass  # [NSGD] 类体被裁剪


def finfo(type: Union[Dtype, Array], /) -> finfo_object:
    pass  # [NSGD] 函数体被裁剪


def iinfo(type: Union[Dtype, Array], /) -> iinfo_object:
    pass  # [NSGD] 函数体被裁剪


def result_type(*arrays_and_dtypes: Union[Array, Dtype]) -> Dtype:
    pass  # [NSGD] 函数体被裁剪
