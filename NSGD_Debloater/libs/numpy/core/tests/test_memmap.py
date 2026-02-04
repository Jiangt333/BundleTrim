import sys
import os
import mmap
import pytest
pass  # [NSGD] 闲置引用被裁剪
from tempfile import TemporaryFile

from numpy import (
    memmap, sum, average, product, ndarray, isscalar, add, subtract, multiply)

from numpy import allclose, 
from numpy.testing import (
    assert_, assert_equal, assert_array_equal, suppress_warnings, IS_PYPY,
    break_cycles
    )

class TestMemmap:
    pass  # [NSGD] 类体被裁剪
