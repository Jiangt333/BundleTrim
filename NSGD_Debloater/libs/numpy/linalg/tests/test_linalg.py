import os
import sys
import itertools
import traceback
import textwrap
import subprocess
import pytest

import numpy as np
from numpy import array, single, double, csingle, cdouble, 
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import (
    HAS_LAPACK64, IS_WASM
    )


def consistent_subclass(out, in_):
    pass  # [NSGD] 函数体被裁剪


old_assert_almost_equal = assert_almost_equal


def assert_almost_equal(a, b, single_decimal=6, double_decimal=12, **kw):
    pass  # [NSGD] 函数体被裁剪


def get_real_dtype(dtype):
    pass  # [NSGD] 函数体被裁剪


def get_complex_dtype(dtype):
    pass  # [NSGD] 函数体被裁剪


def get_rtol(dtype):
    pass  # [NSGD] 函数体被裁剪


# used to categorize tests
all_tags = {
  'square', 'nonsquare', 'hermitian',  # mutually exclusive
  'generalized', 'size-0', 'strided' # optional additions
}


class LinalgCase:
    pass  # [NSGD] 类体被裁剪


def apply_tag(tag, cases):
    pass  # [NSGD] 函数体被裁剪


#
# Base test cases
#

np.random.seed(1234)

CASES = []

# square test cases
CASES += apply_tag('square', [
    LinalgCase("single",
               array([[1., 2.], [3., 4.]], dtype=single),
               array([2., 1.], dtype=single)),
    LinalgCase("double",
               array([[1., 2.], [3., 4.]], dtype=double),
               array([2., 1.], dtype=double)),
    LinalgCase("double_2",
               array([[1., 2.], [3., 4.]], dtype=double),
               array([[2., 1., 4.], [3., 4., 6.]], dtype=double)),
    LinalgCase("csingle",
               array([[1. + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=csingle),
               array([2. + 1j, 1. + 2j], dtype=csingle)),
    LinalgCase("cdouble",
               array([[1. + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=cdouble),
               array([2. + 1j, 1. + 2j], dtype=cdouble)),
    LinalgCase("cdouble_2",
               array([[1. + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=cdouble),
               array([[2. + 1j, 1. + 2j, 1 + 3j], [1 - 2j, 1 - 3j, 1 - 6j]], dtype=cdouble)),
    LinalgCase("0x0",
               np.empty((0, 0), dtype=double),
               np.empty((0,), dtype=double),
               tags={'size-0'}),
    LinalgCase("8x8",
               np.random.rand(8, 8),
               np.random.rand(8)),
    LinalgCase("1x1",
               np.random.rand(1, 1),
               np.random.rand(1)),
    LinalgCase("nonarray",
               [[1, 2], [3, 4]],
               [2, 1]),
])

# non-square test-cases
CASES += apply_tag('nonsquare', [
    LinalgCase("single_nsq_1",
               array([[1., 2., 3.], [3., 4., 6.]], dtype=single),
               array([2., 1.], dtype=single)),
    LinalgCase("single_nsq_2",
               array([[1., 2.], [3., 4.], [5., 6.]], dtype=single),
               array([2., 1., 3.], dtype=single)),
    LinalgCase("double_nsq_1",
               array([[1., 2., 3.], [3., 4., 6.]], dtype=double),
               array([2., 1.], dtype=double)),
    LinalgCase("double_nsq_2",
               array([[1., 2.], [3., 4.], [5., 6.]], dtype=double),
               array([2., 1., 3.], dtype=double)),
    LinalgCase("csingle_nsq_1",
               array(
                   [[1. + 1j, 2. + 2j, 3. - 3j], [3. - 5j, 4. + 9j, 6. + 2j]], dtype=csingle),
               array([2. + 1j, 1. + 2j], dtype=csingle)),
    LinalgCase("csingle_nsq_2",
               array(
                   [[1. + 1j, 2. + 2j], [3. - 3j, 4. - 9j], [5. - 4j, 6. + 8j]], dtype=csingle),
               array([2. + 1j, 1. + 2j, 3. - 3j], dtype=csingle)),
    LinalgCase("cdouble_nsq_1",
               array(
                   [[1. + 1j, 2. + 2j, 3. - 3j], [3. - 5j, 4. + 9j, 6. + 2j]], dtype=cdouble),
               array([2. + 1j, 1. + 2j], dtype=cdouble)),
    LinalgCase("cdouble_nsq_2",
               array(
                   [[1. + 1j, 2. + 2j], [3. - 3j, 4. - 9j], [5. - 4j, 6. + 8j]], dtype=cdouble),
               array([2. + 1j, 1. + 2j, 3. - 3j], dtype=cdouble)),
    LinalgCase("cdouble_nsq_1_2",
               array(
                   [[1. + 1j, 2. + 2j, 3. - 3j], [3. - 5j, 4. + 9j, 6. + 2j]], dtype=cdouble),
               array([[2. + 1j, 1. + 2j], [1 - 1j, 2 - 2j]], dtype=cdouble)),
    LinalgCase("cdouble_nsq_2_2",
               array(
                   [[1. + 1j, 2. + 2j], [3. - 3j, 4. - 9j], [5. - 4j, 6. + 8j]], dtype=cdouble),
               array([[2. + 1j, 1. + 2j], [1 - 1j, 2 - 2j], [1 - 1j, 2 - 2j]], dtype=cdouble)),
    LinalgCase("8x11",
               np.random.rand(8, 11),
               np.random.rand(8)),
    LinalgCase("1x5",
               np.random.rand(1, 5),
               np.random.rand(1)),
    LinalgCase("5x1",
               np.random.rand(5, 1),
               np.random.rand(5)),
    LinalgCase("0x4",
               np.random.rand(0, 4),
               np.random.rand(0),
               tags={'size-0'}),
    LinalgCase("4x0",
               np.random.rand(4, 0),
               np.random.rand(4),
               tags={'size-0'}),
])

# hermitian test-cases
CASES += apply_tag('hermitian', [
    LinalgCase("hsingle",
               array([[1., 2.], [2., 1.]], dtype=single),
               None),
    LinalgCase("hdouble",
               array([[1., 2.], [2., 1.]], dtype=double),
               None),
    LinalgCase("hcsingle",
               array([[1., 2 + 3j], [2 - 3j, 1]], dtype=csingle),
               None),
    LinalgCase("hcdouble",
               array([[1., 2 + 3j], [2 - 3j, 1]], dtype=cdouble),
               None),
    LinalgCase("hempty",
               np.empty((0, 0), dtype=double),
               None,
               tags={'size-0'}),
    LinalgCase("hnonarray",
               [[1, 2], [2, 1]],
               None),
    LinalgCase("matrix_b_only",
               array([[1., 2.], [2., 1.]]),
               None),
    LinalgCase("hmatrix_1x1",
               np.random.rand(1, 1),
               None),
])


#
# Gufunc test cases
#
def _make_generalized_cases():
    pass  # [NSGD] 函数体被裁剪


CASES += _make_generalized_cases()


#
# Generate stride combination variations of the above
#
def _stride_comb_iter(x):
    pass  # [NSGD] 函数体被裁剪


def _make_strided_cases():
    pass  # [NSGD] 函数体被裁剪


CASES += _make_strided_cases()


#
# Test different routines against the above cases
#
class LinalgTestCase:
    pass  # [NSGD] 类体被裁剪


class LinalgSquareTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class LinalgNonsquareTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class HermitianTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class LinalgGeneralizedSquareTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class LinalgGeneralizedNonsquareTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class HermitianGeneralizedTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


def dot_generalized(a, b):
    pass  # [NSGD] 函数体被裁剪


def identity_like_generalized(a):
    pass  # [NSGD] 函数体被裁剪


class SolveCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestSolve(SolveCases):
    pass  # [NSGD] 类体被裁剪


class InvCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestInv(InvCases):
    pass  # [NSGD] 类体被裁剪


class EigvalsCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEigvals(EigvalsCases):
    pass  # [NSGD] 类体被裁剪


class EigCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEig(EigCases):
    pass  # [NSGD] 类体被裁剪


class SVDBaseTests:
    pass  # [NSGD] 类体被裁剪


class SVDCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestSVD(SVDCases, SVDBaseTests):
    pass  # [NSGD] 类体被裁剪


class SVDHermitianCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass  # [NSGD] 类体被裁剪


class TestSVDHermitian(SVDHermitianCases, SVDBaseTests):
    pass  # [NSGD] 类体被裁剪


class CondCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestCond(CondCases):
    pass  # [NSGD] 类体被裁剪


class PinvCases(LinalgSquareTestCase,
                LinalgNonsquareTestCase,
                LinalgGeneralizedSquareTestCase,
                LinalgGeneralizedNonsquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestPinv(PinvCases):
    pass  # [NSGD] 类体被裁剪


class PinvHermitianCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass  # [NSGD] 类体被裁剪


class TestPinvHermitian(PinvHermitianCases):
    pass  # [NSGD] 类体被裁剪


class DetCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestDet(DetCases):
    pass  # [NSGD] 类体被裁剪


class LstsqCases(LinalgSquareTestCase, LinalgNonsquareTestCase):
    pass  # [NSGD] 类体被裁剪


class TestLstsq(LstsqCases):
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize('dt', [np.dtype(c) for c in '?bBhHiIqQefdgFDGO'])
class TestMatrixPower:
    pass  # [NSGD] 类体被裁剪


class TestEigvalshCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEigvalsh:
    pass  # [NSGD] 类体被裁剪


class TestEighCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEigh:
    pass  # [NSGD] 类体被裁剪


class _TestNormBase:
    pass  # [NSGD] 类体被裁剪


class _TestNormGeneral(_TestNormBase):
    pass  # [NSGD] 类体被裁剪


class _TestNorm2D(_TestNormBase):
    pass  # [NSGD] 类体被裁剪


class _TestNorm(_TestNorm2D, _TestNormGeneral):
    pass  # [NSGD] 类体被裁剪


class TestNorm_NonSystematic:
    pass  # [NSGD] 类体被裁剪


# Separate definitions so we can use them for matrix tests.
class _TestNormDoubleBase(_TestNormBase):
    pass  # [NSGD] 类体被裁剪


class _TestNormSingleBase(_TestNormBase):
    pass  # [NSGD] 类体被裁剪


class _TestNormInt64Base(_TestNormBase):
    pass  # [NSGD] 类体被裁剪


class TestNormDouble(_TestNorm, _TestNormDoubleBase):
    pass  # [NSGD] 类体被裁剪


class TestNormSingle(_TestNorm, _TestNormSingleBase):
    pass  # [NSGD] 类体被裁剪


class TestNormInt64(_TestNorm, _TestNormInt64Base):
    pass  # [NSGD] 类体被裁剪


class TestMatrixRank:
    pass  # [NSGD] 类体被裁剪


def test_reduced_rank():
    pass  # [NSGD] 函数体被裁剪


class TestQR:
    pass  # [NSGD] 类体被裁剪


class TestCholesky:
    pass  # [NSGD] 类体被裁剪


def test_byteorder_check():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="fp errors don't work in wasm")
def test_generalized_raise_multiloop():
    pass  # [NSGD] 函数体被裁剪


def test_xerbla_override():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="Cannot start subprocess")
@pytest.mark.slow
def test_sdot_bug_8577():
    pass  # [NSGD] 函数体被裁剪


class TestMultiDot:
    pass  # [NSGD] 类体被裁剪


class TestTensorinv:
    pass  # [NSGD] 类体被裁剪


class TestTensorsolve:
    pass  # [NSGD] 类体被裁剪


def test_unsupported_commontype():
    pass  # [NSGD] 函数体被裁剪


#@pytest.mark.slow
#@pytest.mark.xfail(not HAS_LAPACK64, run=False,
#                   reason="Numpy not compiled with 64-bit BLAS/LAPACK")
#@requires_memory(free_bytes=16e9)
@pytest.mark.skip(reason="Bad memory reports lead to OOM in ci testing")
def test_blas64_dot():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.xfail(not HAS_LAPACK64,
                   reason="Numpy not compiled with 64-bit BLAS/LAPACK")
def test_blas64_geqrf_lwork_smoketest():
    pass  # [NSGD] 函数体被裁剪
