import inspect
import sys
import os
import tempfile
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import (
    array_function_dispatch,
    )
pass  # [NSGD] 闲置引用被裁剪
import pytest


requires_array_function = pytest.mark.skipif(
    not ARRAY_FUNCTION_ENABLED,
    reason="__array_function__ dispatch not enabled.")


def _return_not_implemented(self, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


# need to define this at the top level to test pickling
@array_function_dispatch(lambda array: (array,))
def dispatched_one_arg(array):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(lambda array1, array2: (array1, array2))
def dispatched_two_arg(array1, array2):
    pass  # [NSGD] 函数体被裁剪


class TestGetImplementingArgs:
    pass  # [NSGD] 类体被裁剪


class TestNDArrayArrayFunction:
    pass  # [NSGD] 类体被裁剪


@requires_array_function
class TestArrayFunctionDispatch:
    pass  # [NSGD] 类体被裁剪


@requires_array_function
class TestVerifyMatchingSignatures:
    pass  # [NSGD] 类体被裁剪


def _new_duck_type_and_implements():
    pass  # [NSGD] 函数体被裁剪


@requires_array_function
class TestArrayFunctionImplementation:
    pass  # [NSGD] 类体被裁剪


class TestNDArrayMethods:
    pass  # [NSGD] 类体被裁剪


class TestNumPyFunctions:
    pass  # [NSGD] 类体被裁剪


class TestArrayLike:
    pass  # [NSGD] 类体被裁剪
