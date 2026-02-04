from numpy.distutils.fcompiler import FCompiler

compilers = ['FujitsuFCompiler']

class FujitsuFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
