pass  # [NSGD] 闲置引用被裁剪
from numpy.distutils.fcompiler import FCompiler

compilers = ['MIPSFCompiler']

class MIPSFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
