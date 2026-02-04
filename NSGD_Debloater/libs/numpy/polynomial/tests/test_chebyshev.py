pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import numpy.polynomial.chebyshev as cheb
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


def trim(x):
    pass  # [NSGD] 函数体被裁剪

T0 = [1]
T1 = [0, 1]
T2 = [-1, 0, 2]
T3 = [0, -3, 0, 4]
T4 = [1, 0, -8, 0, 8]
T5 = [0, 5, 0, -20, 0, 16]
T6 = [-1, 0, 18, 0, -48, 0, 32]
T7 = [0, -7, 0, 56, 0, -112, 0, 64]
T8 = [1, 0, -32, 0, 160, 0, -256, 0, 128]
T9 = [0, 9, 0, -120, 0, 432, 0, -576, 0, 256]

Tlist = [T0, T1, T2, T3, T4, T5, T6, T7, T8, T9]


class TestPrivate:
    pass  # [NSGD] 类体被裁剪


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


class TestInterpolate:
    pass  # [NSGD] 类体被裁剪


class TestCompanion:
    pass  # [NSGD] 类体被裁剪


class TestGauss:
    pass  # [NSGD] 类体被裁剪


class TestMisc:
    pass  # [NSGD] 类体被裁剪
