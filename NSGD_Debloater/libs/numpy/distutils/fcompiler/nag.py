import sys
import re
from numpy.distutils.fcompiler import FCompiler

compilers = ['NAGFCompiler', 'NAGFORCompiler']

class BaseNAGFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪

class NAGFCompiler(BaseNAGFCompiler):
    pass  # [NSGD] 类体被裁剪

class NAGFORCompiler(BaseNAGFCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
