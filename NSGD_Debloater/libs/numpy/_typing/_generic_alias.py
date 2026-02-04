pass  # [NSGD] 闲置引用被裁剪

import sys
import types
from collections.abc import Generator, Iterable, Iterator
from typing import (
    Any,
    TypeVar,
    )

import numpy as np

__all__ = ["_GenericAlias", "NDArray"]

_T = TypeVar("_T", bound="_GenericAlias")


def _to_str(obj: object) -> str:
    pass  # [NSGD] 函数体被裁剪


def _parse_parameters(args: Iterable[Any]) -> Generator[TypeVar, None, None]:
    pass  # [NSGD] 函数体被裁剪


def _reconstruct_alias(alias: _T, parameters: Iterator[TypeVar]) -> _T:
    pass  # [NSGD] 函数体被裁剪


class _GenericAlias:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑

ScalarType = TypeVar("ScalarType", bound=np.generic, covariant=True)
pass  # [NSGD] 未执行If逻辑
