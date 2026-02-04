import warnings

import pytest

import numpy as np
from numpy.testing import (
        IS_WASM
        )
pass  # [NSGD] 闲置引用被裁剪
import sys


class TestSeed:
    pass  # [NSGD] 类体被裁剪


class TestBinomial:
    pass  # [NSGD] 类体被裁剪


class TestMultinomial:
    pass  # [NSGD] 类体被裁剪


class TestSetState:
    pass  # [NSGD] 类体被裁剪


class TestRandint:
    pass  # [NSGD] 类体被裁剪


class TestRandomDist:
    pass  # [NSGD] 类体被裁剪


class TestBroadcast:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(IS_WASM, reason="can't start thread")
class TestThread:
    pass  # [NSGD] 类体被裁剪


# See Issue #4263
class TestSingleEltArrayInput:
    pass  # [NSGD] 类体被裁剪
