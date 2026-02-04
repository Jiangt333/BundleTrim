import sys                                                                     
                                                                               
from numpy.distutils.fcompiler import FCompiler, 
pass  # [NSGD] 闲置引用被裁剪
from os.path import join, normpath

compilers = ['ArmFlangCompiler']

import functools

class ArmFlangCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑

