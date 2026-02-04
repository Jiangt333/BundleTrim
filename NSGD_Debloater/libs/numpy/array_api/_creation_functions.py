pass  # [NSGD] 闲置引用被裁剪


from typing import List, Optional, Tuple, Union
pass  # [NSGD] 未执行If逻辑
pass  # [NSGD] 闲置引用被裁剪

import numpy as np


def _check_valid_dtype(dtype):
    pass  # [NSGD] 函数体被裁剪


def asarray(
    obj: Union[
        Array,
        bool,
        int,
        float,
        NestedSequence[bool | int | float],
        SupportsBufferProtocol,
    ],
    /,
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
    copy: Optional[Union[bool, np._CopyMode]] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def arange(
    start: Union[int, float],
    /,
    stop: Optional[Union[int, float]] = None,
    step: Union[int, float] = 1,
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def empty(
    shape: Union[int, Tuple[int, ...]],
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def empty_like(
    x: Array, /, *, dtype: Optional[Dtype] = None, device: Optional[Device] = None
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def eye(
    n_rows: int,
    n_cols: Optional[int] = None,
    /,
    *,
    k: int = 0,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def from_dlpack(x: object, /) -> Array:
    pass  # [NSGD] 函数体被裁剪


def full(
    shape: Union[int, Tuple[int, ...]],
    fill_value: Union[int, float],
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def full_like(
    x: Array,
    /,
    fill_value: Union[int, float],
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def linspace(
    start: Union[int, float],
    stop: Union[int, float],
    /,
    num: int,
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
    endpoint: bool = True,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def meshgrid(*arrays: Array, indexing: str = "xy") -> List[Array]:
    pass  # [NSGD] 函数体被裁剪


def ones(
    shape: Union[int, Tuple[int, ...]],
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def ones_like(
    x: Array, /, *, dtype: Optional[Dtype] = None, device: Optional[Device] = None
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def tril(x: Array, /, *, k: int = 0) -> Array:
    pass  # [NSGD] 函数体被裁剪


def triu(x: Array, /, *, k: int = 0) -> Array:
    pass  # [NSGD] 函数体被裁剪


def zeros(
    shape: Union[int, Tuple[int, ...]],
    *,
    dtype: Optional[Dtype] = None,
    device: Optional[Device] = None,
) -> Array:
    pass  # [NSGD] 函数体被裁剪


def zeros_like(
    x: Array, /, *, dtype: Optional[Dtype] = None, device: Optional[Device] = None
) -> Array:
    pass  # [NSGD] 函数体被裁剪
