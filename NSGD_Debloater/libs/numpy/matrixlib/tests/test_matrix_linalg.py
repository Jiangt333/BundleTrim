import numpy as np
CASES += apply_tag('square', [LinalgCase('0x0_matrix', np.empty((0, 0), dtype=np.double).view(np.matrix), np.empty((0, 1), dtype=np.double).view(np.matrix), tags={'size-0'}), LinalgCase('matrix_b_only', np.array([[1.0, 2.0], [3.0, 4.0]]), np.matrix([2.0, 1.0]).T), LinalgCase('matrix_a_and_b', np.matrix([[1.0, 2.0], [3.0, 4.0]]), np.matrix([2.0, 1.0]).T)])
CASES += apply_tag('hermitian', [LinalgCase('hmatrix_a_and_b', np.matrix([[1.0, 2.0], [2.0, 1.0]]), None)])

class MatrixTestCase(LinalgTestCase):
    pass

class TestSolveMatrix(SolveCases, MatrixTestCase):
    pass

class TestInvMatrix(InvCases, MatrixTestCase):
    pass

class TestEigvalsMatrix(EigvalsCases, MatrixTestCase):
    pass

class TestEigMatrix(EigCases, MatrixTestCase):
    pass

class TestSVDMatrix(SVDCases, MatrixTestCase):
    pass

class TestCondMatrix(CondCases, MatrixTestCase):
    pass

class TestPinvMatrix(PinvCases, MatrixTestCase):
    pass

class TestDetMatrix(DetCases, MatrixTestCase):
    pass

class TestLstsqMatrix(LstsqCases, MatrixTestCase):
    pass

class _TestNorm2DMatrix(_TestNorm2D):
    pass

class TestNormDoubleMatrix(_TestNorm2DMatrix, _TestNormDoubleBase):
    pass

class TestNormSingleMatrix(_TestNorm2DMatrix, _TestNormSingleBase):
    pass

class TestNormInt64Matrix(_TestNorm2DMatrix, _TestNormInt64Base):
    pass

class TestQRMatrix(_TestQR):
    pass