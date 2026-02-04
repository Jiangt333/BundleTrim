import operator as op
pass  # [NSGD] 闲置引用被裁剪

import pytest
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

#
# fixtures
#

classes = (
    Polynomial, Legendre, Chebyshev, Laguerre,
    Hermite, HermiteE
    )
classids = tuple(cls.__name__ for cls in classes)

@pytest.fixture(params=classes, ids=classids)
def Poly(request):
    pass  # [NSGD] 函数体被裁剪

#
# helper functions
#
random = np.random.random


def assert_poly_almost_equal(p1, p2, msg=""):
    pass  # [NSGD] 函数体被裁剪


#
# Test conversion methods that depend on combinations of two classes.
#

Poly1 = Poly
Poly2 = Poly


def test_conversion(Poly1, Poly2):
    pass  # [NSGD] 函数体被裁剪


def test_cast(Poly1, Poly2):
    pass  # [NSGD] 函数体被裁剪


#
# test methods that depend on one class
#


def test_identity(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_basis(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_fromroots(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_bad_conditioned_fit(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_fit(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_equal(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_not_equal(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_add(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_sub(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_mul(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_floordiv(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_truediv(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_mod(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_divmod(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_roots(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_degree(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_copy(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_integ(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_deriv(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_linspace(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_pow(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_call(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_cutdeg(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_truncate(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_trim(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_mapparms(Poly):
    pass  # [NSGD] 函数体被裁剪


def test_ufunc_override(Poly):
    pass  # [NSGD] 函数体被裁剪


#
# Test class method that only exists for some classes
#


class TestInterpolate:
    pass  # [NSGD] 类体被裁剪
