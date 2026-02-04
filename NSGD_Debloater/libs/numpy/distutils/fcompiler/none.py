from numpy.distutils.fcompiler import FCompiler
pass  # [NSGD] 闲置引用被裁剪

compilers = ['NoneFCompiler']

class NoneFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
