import numbers
import operator

import numpy as np
pass  # [NSGD] 闲置引用被裁剪


# NOTE: This class should be kept as an exact copy of the example from the
# docstring for NDArrayOperatorsMixin.

class ArrayLike(np.lib.mixins.NDArrayOperatorsMixin):
    pass  # [NSGD] 类体被裁剪


def wrap_array_like(result):
    pass  # [NSGD] 函数体被裁剪


def _assert_equal_type_and_value(result, expected, err_msg=None):
    pass  # [NSGD] 函数体被裁剪


_ALL_BINARY_OPERATORS = [
    operator.lt,
    operator.le,
    operator.eq,
    operator.ne,
    operator.gt,
    operator.ge,
    operator.add,
    operator.sub,
    operator.mul,
    operator.truediv,
    operator.floordiv,
    operator.mod,
    divmod,
    pow,
    operator.lshift,
    operator.rshift,
    operator.and_,
    operator.xor,
    operator.or_,
]


class TestNDArrayOperatorsMixin:
    pass  # [NSGD] 类体被裁剪
