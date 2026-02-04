pass  # [NSGD] 闲置引用被裁剪

__all__ = [
    "Array",
    "Device",
    "Dtype",
    "SupportsDLPack",
    "SupportsBufferProtocol",
    "PyCapsule",
]

import sys
from typing import (
    Protocol,
)
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

_T_co = TypeVar("_T_co", covariant=True)

class NestedSequence(Protocol[_T_co]):
    pass  # [NSGD] 类体被裁剪

Device = Literal["cpu"]
pass  # [NSGD] 未执行If逻辑

SupportsBufferProtocol = Any
PyCapsule = Any

class SupportsDLPack(Protocol):
    pass  # [NSGD] 类体被裁剪
