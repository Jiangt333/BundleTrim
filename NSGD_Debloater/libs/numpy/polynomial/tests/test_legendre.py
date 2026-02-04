pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import numpy.polynomial.legendre as leg
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

L0 = np.array([1])
L1 = np.array([0, 1])
L2 = np.array([-1, 0, 3])/2
L3 = np.array([0, -3, 0, 5])/2
L4 = np.array([3, 0, -30, 0, 35])/8
L5 = np.array([0, 15, 0, -70, 0, 63])/8
L6 = np.array([-5, 0, 105, 0, -315, 0, 231])/16
L7 = np.array([0, -35, 0, 315, 0, -693, 0, 429])/16
L8 = np.array([35, 0, -1260, 0, 6930, 0, -12012, 0, 6435])/128
L9 = np.array([0, 315, 0, -4620, 0, 18018, 0, -25740, 0, 12155])/128

Llist = [L0, L1, L2, L3, L4, L5, L6, L7, L8, L9]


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
