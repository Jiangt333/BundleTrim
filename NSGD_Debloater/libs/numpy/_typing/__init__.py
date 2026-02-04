pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
from typing import final


@final  # Disallow the creation of arbitrary `NBitBase` subclasses
@set_module("numpy.typing")
class NBitBase:
    pass  # [NSGD] 类体被裁剪


# Silence errors about subclassing a `@final`-decorated class
class _256Bit(NBitBase):
    pass  # [NSGD] 类体被裁剪

class _128Bit(_256Bit):
    pass  # [NSGD] 类体被裁剪

class _96Bit(_128Bit):
    pass  # [NSGD] 类体被裁剪

class _80Bit(_96Bit):
    pass  # [NSGD] 类体被裁剪

class _64Bit(_80Bit):
    pass  # [NSGD] 类体被裁剪

class _32Bit(_64Bit):
    pass  # [NSGD] 类体被裁剪

class _16Bit(_32Bit):
    pass  # [NSGD] 类体被裁剪

class _8Bit(_16Bit):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行If逻辑
