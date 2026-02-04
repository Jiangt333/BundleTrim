import os
from distutils.msvccompiler import MSVCCompiler as _MSVCCompiler
pass  # [NSGD] 闲置引用被裁剪


def _merge(old, new):
    pass  # [NSGD] 函数体被裁剪


class MSVCCompiler(_MSVCCompiler):
    pass  # [NSGD] 类体被裁剪


def lib_opts_if_msvc(build_cmd):
    pass  # [NSGD] 函数体被裁剪
