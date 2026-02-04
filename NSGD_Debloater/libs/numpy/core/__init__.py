pass  # [NSGD] 闲置引用被裁剪

import os
import warnings

# disables OpenBLAS affinity setting of the main thread that limits
# python threads or processes to one core
env_added = []
for envkey in ['OPENBLAS_MAIN_FREE', 'GOTOBLAS_MAIN_FREE']:
    pass  # [NSGD] 未执行If逻辑
pass  # [NSGD] 未执行Try块
del envkey
del env_added
del os
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行If逻辑

from . import numerictypes as nt
multiarray.set_typeDict(nt.sctypeDict)
from . import numeric
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from . import function_base
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from . import getlimits
pass  # [NSGD] 闲置引用被裁剪
from . import shape_base
pass  # [NSGD] 闲置引用被裁剪
from . import einsumfunc
pass  # [NSGD] 闲置引用被裁剪
del nt
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = ['char', 'rec', 'memmap']
__all__ += numeric.__all__
__all__ += ['record', 'recarray', 'format_parser']
__all__ += ['chararray']
__all__ += function_base.__all__
__all__ += getlimits.__all__
__all__ += shape_base.__all__
__all__ += einsumfunc.__all__

# We used to use `np.core._ufunc_reconstruct` to unpickle. This is unnecessary,
# but old pickles saved before 1.20 will be using it, and there is no reason
# to break loading them.
def _ufunc_reconstruct(module, name):
    pass  # [NSGD] 函数体被裁剪


def _ufunc_reduce(func):
    pass  # [NSGD] 函数体被裁剪


def _DType_reconstruct(scalar_type):
    pass  # [NSGD] 函数体被裁剪


def _DType_reduce(DType):
    pass  # [NSGD] 函数体被裁剪


def __getattr__(name):
    pass  # [NSGD] 函数体被裁剪


import copyreg

copyreg.pickle(ufunc, _ufunc_reduce)
copyreg.pickle(type(dtype), _DType_reduce, _DType_reconstruct)

# Unclutter namespace (must keep _*_reconstruct for unpickling)
del copyreg
del _ufunc_reduce
del _DType_reduce
pass  # [NSGD] 闲置引用被裁剪
test = PytestTester(__name__)
del PytestTester
