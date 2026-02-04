
# http://www.absoft.com/literature/osxuserguide.pdf
# http://www.absoft.com/documentation.html

# Notes:
# - when using -g77 then use -DUNDERSCORE_G77 to compile f2py
#   generated extension modules (works for f2py v2.45.241_1936 and up)
import os

from numpy.distutils.cpuinfo import cpu
from numpy.distutils.fcompiler import FCompiler, 
pass  # [NSGD] 闲置引用被裁剪

compilers = ['AbsoftFCompiler']

class AbsoftFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
