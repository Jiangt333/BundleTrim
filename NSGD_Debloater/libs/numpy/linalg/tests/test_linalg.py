import numpy as np

def consistent_subclass(out, in_):
    pass

def assert_almost_equal(a, b, single_decimal=6, double_decimal=12, **kw):
    pass

def get_real_dtype(dtype):
    pass

def get_complex_dtype(dtype):
    pass

def get_rtol(dtype):
    pass

class LinalgCase:
    pass

def apply_tag(tag, cases):
    pass
np.random.seed(1234)
CASES += apply_tag('square', [LinalgCase('single', array([[1.0, 2.0], [3.0, 4.0]], dtype=single), array([2.0, 1.0], dtype=single)), LinalgCase('double', array([[1.0, 2.0], [3.0, 4.0]], dtype=double), array([2.0, 1.0], dtype=double)), LinalgCase('double_2', array([[1.0, 2.0], [3.0, 4.0]], dtype=double), array([[2.0, 1.0, 4.0], [3.0, 4.0, 6.0]], dtype=double)), LinalgCase('csingle', array([[1.0 + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=csingle), array([2.0 + 1j, 1.0 + 2j], dtype=csingle)), LinalgCase('cdouble', array([[1.0 + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=cdouble), array([2.0 + 1j, 1.0 + 2j], dtype=cdouble)), LinalgCase('cdouble_2', array([[1.0 + 2j, 2 + 3j], [3 + 4j, 4 + 5j]], dtype=cdouble), array([[2.0 + 1j, 1.0 + 2j, 1 + 3j], [1 - 2j, 1 - 3j, 1 - 6j]], dtype=cdouble)), LinalgCase('0x0', np.empty((0, 0), dtype=double), np.empty((0,), dtype=double), tags={'size-0'}), LinalgCase('8x8', np.random.rand(8, 8), np.random.rand(8)), LinalgCase('1x1', np.random.rand(1, 1), np.random.rand(1)), LinalgCase('nonarray', [[1, 2], [3, 4]], [2, 1])])
CASES += apply_tag('nonsquare', [LinalgCase('single_nsq_1', array([[1.0, 2.0, 3.0], [3.0, 4.0, 6.0]], dtype=single), array([2.0, 1.0], dtype=single)), LinalgCase('single_nsq_2', array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], dtype=single), array([2.0, 1.0, 3.0], dtype=single)), LinalgCase('double_nsq_1', array([[1.0, 2.0, 3.0], [3.0, 4.0, 6.0]], dtype=double), array([2.0, 1.0], dtype=double)), LinalgCase('double_nsq_2', array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], dtype=double), array([2.0, 1.0, 3.0], dtype=double)), LinalgCase('csingle_nsq_1', array([[1.0 + 1j, 2.0 + 2j, 3.0 - 3j], [3.0 - 5j, 4.0 + 9j, 6.0 + 2j]], dtype=csingle), array([2.0 + 1j, 1.0 + 2j], dtype=csingle)), LinalgCase('csingle_nsq_2', array([[1.0 + 1j, 2.0 + 2j], [3.0 - 3j, 4.0 - 9j], [5.0 - 4j, 6.0 + 8j]], dtype=csingle), array([2.0 + 1j, 1.0 + 2j, 3.0 - 3j], dtype=csingle)), LinalgCase('cdouble_nsq_1', array([[1.0 + 1j, 2.0 + 2j, 3.0 - 3j], [3.0 - 5j, 4.0 + 9j, 6.0 + 2j]], dtype=cdouble), array([2.0 + 1j, 1.0 + 2j], dtype=cdouble)), LinalgCase('cdouble_nsq_2', array([[1.0 + 1j, 2.0 + 2j], [3.0 - 3j, 4.0 - 9j], [5.0 - 4j, 6.0 + 8j]], dtype=cdouble), array([2.0 + 1j, 1.0 + 2j, 3.0 - 3j], dtype=cdouble)), LinalgCase('cdouble_nsq_1_2', array([[1.0 + 1j, 2.0 + 2j, 3.0 - 3j], [3.0 - 5j, 4.0 + 9j, 6.0 + 2j]], dtype=cdouble), array([[2.0 + 1j, 1.0 + 2j], [1 - 1j, 2 - 2j]], dtype=cdouble)), LinalgCase('cdouble_nsq_2_2', array([[1.0 + 1j, 2.0 + 2j], [3.0 - 3j, 4.0 - 9j], [5.0 - 4j, 6.0 + 8j]], dtype=cdouble), array([[2.0 + 1j, 1.0 + 2j], [1 - 1j, 2 - 2j], [1 - 1j, 2 - 2j]], dtype=cdouble)), LinalgCase('8x11', np.random.rand(8, 11), np.random.rand(8)), LinalgCase('1x5', np.random.rand(1, 5), np.random.rand(1)), LinalgCase('5x1', np.random.rand(5, 1), np.random.rand(5)), LinalgCase('0x4', np.random.rand(0, 4), np.random.rand(0), tags={'size-0'}), LinalgCase('4x0', np.random.rand(4, 0), np.random.rand(4), tags={'size-0'})])
CASES += apply_tag('hermitian', [LinalgCase('hsingle', array([[1.0, 2.0], [2.0, 1.0]], dtype=single), None), LinalgCase('hdouble', array([[1.0, 2.0], [2.0, 1.0]], dtype=double), None), LinalgCase('hcsingle', array([[1.0, 2 + 3j], [2 - 3j, 1]], dtype=csingle), None), LinalgCase('hcdouble', array([[1.0, 2 + 3j], [2 - 3j, 1]], dtype=cdouble), None), LinalgCase('hempty', np.empty((0, 0), dtype=double), None, tags={'size-0'}), LinalgCase('hnonarray', [[1, 2], [2, 1]], None), LinalgCase('matrix_b_only', array([[1.0, 2.0], [2.0, 1.0]]), None), LinalgCase('hmatrix_1x1', np.random.rand(1, 1), None)])

def _make_generalized_cases():
    pass
CASES += _make_generalized_cases()

def _stride_comb_iter(x):
    pass

def _make_strided_cases():
    pass
CASES += _make_strided_cases()

class LinalgTestCase:
    pass

class LinalgSquareTestCase(LinalgTestCase):
    pass

class LinalgNonsquareTestCase(LinalgTestCase):
    pass

class HermitianTestCase(LinalgTestCase):
    pass

class LinalgGeneralizedSquareTestCase(LinalgTestCase):
    pass

class LinalgGeneralizedNonsquareTestCase(LinalgTestCase):
    pass

class HermitianGeneralizedTestCase(LinalgTestCase):
    pass

def dot_generalized(a, b):
    pass

def identity_like_generalized(a):
    pass

class SolveCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestSolve(SolveCases):
    pass

class InvCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestInv(InvCases):
    pass

class EigvalsCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestEigvals(EigvalsCases):
    pass

class EigCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestEig(EigCases):
    pass

class SVDBaseTests:
    pass

class SVDCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestSVD(SVDCases, SVDBaseTests):
    pass

class SVDHermitianCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass

class TestSVDHermitian(SVDHermitianCases, SVDBaseTests):
    pass

class CondCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestCond(CondCases):
    pass

class PinvCases(LinalgSquareTestCase, LinalgNonsquareTestCase, LinalgGeneralizedSquareTestCase, LinalgGeneralizedNonsquareTestCase):
    pass

class TestPinv(PinvCases):
    pass

class PinvHermitianCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass

class TestPinvHermitian(PinvHermitianCases):
    pass

class DetCases(LinalgSquareTestCase, LinalgGeneralizedSquareTestCase):
    pass

class TestDet(DetCases):
    pass

class LstsqCases(LinalgSquareTestCase, LinalgNonsquareTestCase):
    pass

class TestLstsq(LstsqCases):
    pass

class TestMatrixPower:
    pass

class TestEigvalshCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass

class TestEigvalsh:
    pass

class TestEighCases(HermitianTestCase, HermitianGeneralizedTestCase):
    pass

class TestEigh:
    pass

class _TestNormBase:
    pass

class _TestNormGeneral(_TestNormBase):
    pass

class _TestNorm2D(_TestNormBase):
    pass

class _TestNorm(_TestNorm2D, _TestNormGeneral):
    pass

class TestNorm_NonSystematic:
    pass

class _TestNormDoubleBase(_TestNormBase):
    pass

class _TestNormSingleBase(_TestNormBase):
    pass

class _TestNormInt64Base(_TestNormBase):
    pass

class TestNormDouble(_TestNorm, _TestNormDoubleBase):
    pass

class TestNormSingle(_TestNorm, _TestNormSingleBase):
    pass

class TestNormInt64(_TestNorm, _TestNormInt64Base):
    pass

class TestMatrixRank:
    pass

def test_reduced_rank():
    pass

class TestQR:
    pass

class TestCholesky:
    pass

def test_byteorder_check():
    pass

def test_generalized_raise_multiloop():
    pass

def test_xerbla_override():
    pass

def test_sdot_bug_8577():
    pass

class TestMultiDot:
    pass

class TestTensorinv:
    pass

class TestTensorsolve:
    pass

def test_unsupported_commontype():
    pass

def test_blas64_dot():
    pass

def test_blas64_geqrf_lwork_smoketest():
    pass