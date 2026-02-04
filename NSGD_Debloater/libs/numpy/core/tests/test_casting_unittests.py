
import pytest
import textwrap
import enum
import random
import ctypes

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


# Simple skips object, parametric and long double (unsupported by struct)
simple_dtypes = "?bhilqBHILQefdFD"
pass  # [NSGD] 未执行If逻辑
simple_dtypes = [type(np.dtype(c)) for c in simple_dtypes]


def simple_dtype_instances():
    pass  # [NSGD] 函数体被裁剪


def get_expected_stringlength(dtype):
    pass  # [NSGD] 函数体被裁剪


class Casting(enum.IntEnum):
    pass  # [NSGD] 类体被裁剪


def _get_cancast_table():
    pass  # [NSGD] 函数体被裁剪

CAST_TABLE = _get_cancast_table()


class TestChanges:
    pass  # [NSGD] 类体被裁剪


class TestCasting:
    pass  # [NSGD] 类体被裁剪

