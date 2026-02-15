import os
for envkey in ['OPENBLAS_MAIN_FREE', 'GOTOBLAS_MAIN_FREE']:
del envkey
del env_added
del os
multiarray.set_typeDict(nt.sctypeDict)
del nt
__all__ += numeric.__all__
__all__ += ['record', 'recarray', 'format_parser']
__all__ += ['chararray']
__all__ += function_base.__all__
__all__ += getlimits.__all__
__all__ += shape_base.__all__
__all__ += einsumfunc.__all__

def _ufunc_reconstruct(module, name):
    pass

def _ufunc_reduce(func):
    pass

def _DType_reconstruct(scalar_type):
    pass

def _DType_reduce(DType):
    pass

def __getattr__(name):
    pass
import copyreg
copyreg.pickle(ufunc, _ufunc_reduce)
copyreg.pickle(type(dtype), _DType_reduce, _DType_reconstruct)
del copyreg
del _ufunc_reduce
del _DType_reduce
del PytestTester