import os
from distutils.msvc9compiler import MSVCCompiler as _MSVCCompiler
pass  # [NSGD] 闲置引用被裁剪


def _merge(old, new):
    pass  # [NSGD] 函数体被裁剪


class MSVCCompiler(_MSVCCompiler):
    pass  # [NSGD] 类体被裁剪
