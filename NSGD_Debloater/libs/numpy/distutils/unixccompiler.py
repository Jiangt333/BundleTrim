import os
import sys
import subprocess
import shlex
pass  # [NSGD] 闲置引用被裁剪
from distutils.unixccompiler import UnixCCompiler
from numpy.distutils.ccompiler import replace_method
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

# Note that UnixCCompiler._compile appeared in Python 2.3
def UnixCCompiler__compile(self, obj, src, ext, cc_args, extra_postargs, pp_opts):
    pass  # [NSGD] 函数体被裁剪

replace_method(UnixCCompiler, '_compile', UnixCCompiler__compile)


def UnixCCompiler_create_static_lib(self, objects, output_libname,
                                    output_dir=None, debug=0, target_lang=None):
    pass  # [NSGD] 函数体被裁剪

replace_method(UnixCCompiler, 'create_static_lib',
               UnixCCompiler_create_static_lib)
