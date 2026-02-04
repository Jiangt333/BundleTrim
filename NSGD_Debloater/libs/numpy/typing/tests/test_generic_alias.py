pass  # [NSGD] 闲置引用被裁剪

import sys
import copy
import types
import pickle
import weakref
from typing import Any, Union, 

import pytest
import numpy as np
from numpy._typing._generic_alias import _GenericAlias
from typing_extensions import Unpack

ScalarType = TypeVar("ScalarType", bound=np.generic, covariant=True)
T1 = TypeVar("T1")
T2 = TypeVar("T2")
DType = _GenericAlias(np.dtype, (ScalarType,))
NDArray = _GenericAlias(np.ndarray, (Any, DType))
pass  # [NSGD] 未执行If逻辑

GETATTR_NAMES = sorted(set(dir(np.ndarray)) - _GenericAlias._ATTR_EXCEPTIONS)

BUFFER = np.array([1], dtype=np.int64)
BUFFER.setflags(write=False)

def _get_subclass_mro(base: type) -> tuple[type, ...]:
    pass  # [NSGD] 函数体被裁剪


class TestGenericAlias:
    pass  # [NSGD] 类体被裁剪
