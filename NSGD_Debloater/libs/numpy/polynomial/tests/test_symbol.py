
import pytest
import numpy.polynomial as poly
from numpy.core import array
pass  # [NSGD] 闲置引用被裁剪


class TestInit:
    pass  # [NSGD] 类体被裁剪


class TestUnaryOperators:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize(
    'rhs',
    (
        poly.Polynomial([4, 5, 6], symbol='z'),
        array([4, 5, 6]),
    ),
)
class TestBinaryOperatorsSameSymbol:
    pass  # [NSGD] 类体被裁剪


class TestBinaryOperatorsDifferentSymbol:
    pass  # [NSGD] 类体被裁剪


class TestEquality:
    pass  # [NSGD] 类体被裁剪


class TestExtraMethods:
    pass  # [NSGD] 类体被裁剪


def test_composition():
    pass  # [NSGD] 函数体被裁剪


#
# Class methods that result in new polynomial class instances
#


def test_fit():
    pass  # [NSGD] 函数体被裁剪


def test_froomroots():
    pass  # [NSGD] 函数体被裁剪


def test_identity():
    pass  # [NSGD] 函数体被裁剪


def test_basis():
    pass  # [NSGD] 函数体被裁剪
