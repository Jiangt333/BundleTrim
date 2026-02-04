import numpy as np
import functools
import sys
import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


IS_64BIT = sys.maxsize > 2**32


def _add_keepdims(func):
    pass  # [NSGD] 函数体被裁剪


class TestTakeAlongAxis:
    pass  # [NSGD] 类体被裁剪


class TestPutAlongAxis:
    pass  # [NSGD] 类体被裁剪


class TestApplyAlongAxis:
    pass  # [NSGD] 类体被裁剪


class TestApplyOverAxes:
    pass  # [NSGD] 类体被裁剪


class TestExpandDims:
    pass  # [NSGD] 类体被裁剪


class TestArraySplit:
    pass  # [NSGD] 类体被裁剪


class TestSplit:
    pass  # [NSGD] 类体被裁剪


class TestColumnStack:
    pass  # [NSGD] 类体被裁剪


class TestDstack:
    pass  # [NSGD] 类体被裁剪


# array_split has more comprehensive test of splitting.
# only do simple test on hsplit, vsplit, and dsplit
class TestHsplit:
    pass  # [NSGD] 类体被裁剪


class TestVsplit:
    pass  # [NSGD] 类体被裁剪


class TestDsplit:
    pass  # [NSGD] 类体被裁剪


class TestSqueeze:
    pass  # [NSGD] 类体被裁剪


class TestKron:
    pass  # [NSGD] 类体被裁剪


class TestTile:
    pass  # [NSGD] 类体被裁剪


class TestMayShareMemory:
    pass  # [NSGD] 类体被裁剪


# Utility
def compare_results(res, desired):
    pass  # [NSGD] 函数体被裁剪
