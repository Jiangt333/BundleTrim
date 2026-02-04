import os

from numpy.distutils.fcompiler.gnu import GnuFCompiler

compilers = ['VastFCompiler']

class VastFCompiler(GnuFCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
