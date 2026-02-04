import numpy as np

from numpy.linalg.tests.test_linalg import (
    LinalgCase, apply_tag, TestQR as _TestQR, LinalgTestCase,
    _TestNorm2D, _TestNormDoubleBase, _TestNormSingleBase, _TestNormInt64Base,
    SolveCases, InvCases, EigvalsCases, EigCases, SVDCases, CondCases,
    PinvCases, DetCases, LstsqCases)


CASES = []

# square test cases
CASES += apply_tag('square', [
    LinalgCase("0x0_matrix",
               np.empty((0, 0), dtype=np.double).view(np.matrix),
               np.empty((0, 1), dtype=np.double).view(np.matrix),
               tags={'size-0'}),
    LinalgCase("matrix_b_only",
               np.array([[1., 2.], [3., 4.]]),
               np.matrix([2., 1.]).T),
    LinalgCase("matrix_a_and_b",
               np.matrix([[1., 2.], [3., 4.]]),
               np.matrix([2., 1.]).T),
])

# hermitian test-cases
CASES += apply_tag('hermitian', [
    LinalgCase("hmatrix_a_and_b",
               np.matrix([[1., 2.], [2., 1.]]),
               None),
])
# No need to make generalized or strided cases for matrices.


class MatrixTestCase(LinalgTestCase):
    pass  # [NSGD] 类体被裁剪


class TestSolveMatrix(SolveCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestInvMatrix(InvCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEigvalsMatrix(EigvalsCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestEigMatrix(EigCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestSVDMatrix(SVDCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestCondMatrix(CondCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestPinvMatrix(PinvCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestDetMatrix(DetCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class TestLstsqMatrix(LstsqCases, MatrixTestCase):
    pass  # [NSGD] 类体被裁剪


class _TestNorm2DMatrix(_TestNorm2D):
    pass  # [NSGD] 类体被裁剪


class TestNormDoubleMatrix(_TestNorm2DMatrix, _TestNormDoubleBase):
    pass  # [NSGD] 类体被裁剪


class TestNormSingleMatrix(_TestNorm2DMatrix, _TestNormSingleBase):
    pass  # [NSGD] 类体被裁剪


class TestNormInt64Matrix(_TestNorm2DMatrix, _TestNormInt64Base):
    pass  # [NSGD] 类体被裁剪


class TestQRMatrix(_TestQR):
    pass  # [NSGD] 类体被裁剪
