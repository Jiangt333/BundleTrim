import platform
import pytest

import numpy as np
from numpy import uint16, float16, float32, 
from numpy.testing import assert_, assert_equal, IS_WASM


def assert_raises_fpe(strmatch, callable, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪

class TestHalf:
    pass  # [NSGD] 类体被裁剪
