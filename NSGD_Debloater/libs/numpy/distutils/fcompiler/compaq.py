
#http://www.compaq.com/fortran/docs/
import os
import sys

from numpy.distutils.fcompiler import FCompiler
pass  # [NSGD] 闲置引用被裁剪

compilers = ['CompaqFCompiler']
pass  # [NSGD] 未执行If逻辑

class CompaqFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪

class CompaqVisualFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
