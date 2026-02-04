
import operator

import numpy as np

import pytest
from numpy.testing import IS_WASM


@pytest.fixture(scope="module", autouse=True)
def _weak_promotion_enabled():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="wasm doesn't have support for fp errors")
def test_nep50_examples():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["AllInteger"])
def test_nep50_weak_integers(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["AllFloat"])
def test_nep50_weak_integers_with_inexact(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("op", [operator.add, operator.pow, operator.eq])
def test_weak_promotion_scalar_path(op):
    pass  # [NSGD] 函数体被裁剪


def test_nep50_complex_promotion():
    pass  # [NSGD] 函数体被裁剪


def test_nep50_integer_conversion_errors():
    pass  # [NSGD] 函数体被裁剪


def test_nep50_integer_regression():
    pass  # [NSGD] 函数体被裁剪
