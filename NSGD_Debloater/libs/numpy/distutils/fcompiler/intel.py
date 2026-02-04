# http://developer.intel.com/software/products/compilers/flin/
import sys

from numpy.distutils.ccompiler import simple_version_match
from numpy.distutils.fcompiler import FCompiler, 

compilers = ['IntelFCompiler', 'IntelVisualFCompiler',
             'IntelItaniumFCompiler', 'IntelItaniumVisualFCompiler',
             'IntelEM64VisualFCompiler', 'IntelEM64TFCompiler']


def intel_version_match(type):
    pass  # [NSGD] 函数体被裁剪


class BaseIntelFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelFCompiler(BaseIntelFCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelItaniumFCompiler(IntelFCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelEM64TFCompiler(IntelFCompiler):
    pass  # [NSGD] 类体被裁剪

# Is there no difference in the version string between the above compilers
# and the Visual compilers?


class IntelVisualFCompiler(BaseIntelFCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelItaniumVisualFCompiler(IntelVisualFCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelEM64VisualFCompiler(IntelVisualFCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
