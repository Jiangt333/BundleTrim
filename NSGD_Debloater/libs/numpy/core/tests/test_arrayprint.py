import sys
import gc
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
import textwrap

class TestArrayRepr:
    pass  # [NSGD] 类体被裁剪


class TestComplexArray:
    pass  # [NSGD] 类体被裁剪

class TestArray2String:
    pass  # [NSGD] 类体被裁剪

class TestPrintOptions:
    pass  # [NSGD] 类体被裁剪

def test_unicode_object_array():
    pass  # [NSGD] 函数体被裁剪


class TestContextManager:
    pass  # [NSGD] 类体被裁剪
