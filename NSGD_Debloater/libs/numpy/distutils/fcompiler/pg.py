# http://www.pgroup.com
import sys

from numpy.distutils.fcompiler import FCompiler
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

compilers = ['PGroupFCompiler', 'PGroupFlangCompiler']


class PGroupFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪


import functools

class PGroupFlangCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
