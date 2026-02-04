pass  # [NSGD] 闲置引用被裁剪

from typing import (
    Protocol,
    runtime_checkable,
)

__all__ = ["_NestedSequence"]

_T_co = TypeVar("_T_co", covariant=True)


@runtime_checkable
class _NestedSequence(Protocol[_T_co]):
    pass  # [NSGD] 类体被裁剪
