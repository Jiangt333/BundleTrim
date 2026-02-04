import operator
import warnings
import sys
import decimal
pass  # [NSGD] 闲置引用被裁剪
import math
import pytest
import hypothesis
pass  # [NSGD] 闲置引用被裁剪
import hypothesis.strategies as st


import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import numpy.lib.function_base as nfb
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


def get_mat(n):
    pass  # [NSGD] 函数体被裁剪


def _make_complex(real, imag):
    pass  # [NSGD] 函数体被裁剪


class TestRot90:
    pass  # [NSGD] 类体被裁剪


class TestFlip:
    pass  # [NSGD] 类体被裁剪


class TestAny:
    pass  # [NSGD] 类体被裁剪


class TestAll:
    pass  # [NSGD] 类体被裁剪


class TestCopy:
    pass  # [NSGD] 类体被裁剪


class TestAverage:
    pass  # [NSGD] 类体被裁剪

class TestSelect:
    pass  # [NSGD] 类体被裁剪


class TestInsert:
    pass  # [NSGD] 类体被裁剪


class TestAmax:
    pass  # [NSGD] 类体被裁剪


class TestAmin:
    pass  # [NSGD] 类体被裁剪


class TestPtp:
    pass  # [NSGD] 类体被裁剪


class TestCumsum:
    pass  # [NSGD] 类体被裁剪


class TestProd:
    pass  # [NSGD] 类体被裁剪


class TestCumprod:
    pass  # [NSGD] 类体被裁剪


class TestDiff:
    pass  # [NSGD] 类体被裁剪


class TestDelete:
    pass  # [NSGD] 类体被裁剪


class TestGradient:
    pass  # [NSGD] 类体被裁剪


class TestAngle:
    pass  # [NSGD] 类体被裁剪


class TestTrimZeros:
    pass  # [NSGD] 类体被裁剪


class TestExtins:
    pass  # [NSGD] 类体被裁剪


# _foo1 and _foo2 are used in some tests in TestVectorize.

def _foo1(x, y=1.0):
    pass  # [NSGD] 函数体被裁剪


def _foo2(x, y=1.0, z=0.0):
    pass  # [NSGD] 函数体被裁剪


class TestVectorize:
    pass  # [NSGD] 类体被裁剪


class TestLeaks:
    pass  # [NSGD] 类体被裁剪


class TestDigitize:
    pass  # [NSGD] 类体被裁剪


class TestUnwrap:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize(
    "dtype", "O" + np.typecodes["AllInteger"] + np.typecodes["Float"]
)
@pytest.mark.parametrize("M", [0, 1, 10])
class TestFilterwindows:
    pass  # [NSGD] 类体被裁剪


class TestTrapz:
    pass  # [NSGD] 类体被裁剪


class TestSinc:
    pass  # [NSGD] 类体被裁剪


class TestUnique:
    pass  # [NSGD] 类体被裁剪


class TestCheckFinite:
    pass  # [NSGD] 类体被裁剪


class TestCorrCoef:
    pass  # [NSGD] 类体被裁剪


class TestCov:
    pass  # [NSGD] 类体被裁剪


class Test_I0:
    pass  # [NSGD] 类体被裁剪


class TestKaiser:
    pass  # [NSGD] 类体被裁剪


class TestMsort:
    pass  # [NSGD] 类体被裁剪


class TestMeshgrid:
    pass  # [NSGD] 类体被裁剪


class TestPiecewise:
    pass  # [NSGD] 类体被裁剪


class TestBincount:
    pass  # [NSGD] 类体被裁剪


class TestInterp:
    pass  # [NSGD] 类体被裁剪


class TestPercentile:
    pass  # [NSGD] 类体被裁剪


class TestQuantile:
    pass  # [NSGD] 类体被裁剪


class TestLerp:
    pass  # [NSGD] 类体被裁剪


class TestMedian:
    pass  # [NSGD] 类体被裁剪


class TestAdd_newdoc_ufunc:
    pass  # [NSGD] 类体被裁剪


class TestAdd_newdoc:
    pass  # [NSGD] 类体被裁剪


class TestAddDocstring():
    pass  # [NSGD] 类体被裁剪


class TestSortComplex:
    pass  # [NSGD] 类体被裁剪
