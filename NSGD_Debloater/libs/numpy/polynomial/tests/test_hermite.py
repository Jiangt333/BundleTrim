pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import numpy.polynomial.hermite as herm
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

H0 = np.array([1])
H1 = np.array([0, 2])
H2 = np.array([-2, 0, 4])
H3 = np.array([0, -12, 0, 8])
H4 = np.array([12, 0, -48, 0, 16])
H5 = np.array([0, 120, 0, -160, 0, 32])
H6 = np.array([-120, 0, 720, 0, -480, 0, 64])
H7 = np.array([0, -1680, 0, 3360, 0, -1344, 0, 128])
H8 = np.array([1680, 0, -13440, 0, 13440, 0, -3584, 0, 256])
H9 = np.array([0, 30240, 0, -80640, 0, 48384, 0, -9216, 0, 512])

Hlist = [H0, H1, H2, H3, H4, H5, H6, H7, H8, H9]


def trim(x):
    pass  # [NSGD] 函数体被裁剪


class TestConstants:
    pass  # [NSGD] 类体被裁剪


class TestArithmetic:
    pass  # [NSGD] 类体被裁剪


class TestEvaluation:
    pass  # [NSGD] 类体被裁剪


class TestIntegral:
    pass  # [NSGD] 类体被裁剪


class TestDerivative:
    pass  # [NSGD] 类体被裁剪


class TestVander:
    pass  # [NSGD] 类体被裁剪


class TestFitting:
    pass  # [NSGD] 类体被裁剪


class TestCompanion:
    pass  # [NSGD] 类体被裁剪


class TestGauss:
    pass  # [NSGD] 类体被裁剪


class TestMisc:
    pass  # [NSGD] 类体被裁剪
