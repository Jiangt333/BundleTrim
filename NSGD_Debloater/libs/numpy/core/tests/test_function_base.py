from numpy import (
    ndarray, 
    )
pass  # [NSGD] 闲置引用被裁剪


class PhysicalQuantity(float):
    pass  # [NSGD] 类体被裁剪


class PhysicalQuantity2(ndarray):
    pass  # [NSGD] 类体被裁剪


class TestLogspace:
    pass  # [NSGD] 类体被裁剪


class TestGeomspace:
    pass  # [NSGD] 类体被裁剪


class TestLinspace:
    pass  # [NSGD] 类体被裁剪
