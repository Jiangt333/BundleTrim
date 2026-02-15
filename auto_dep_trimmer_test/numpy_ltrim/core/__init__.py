"""
Contains the core of NumPy: ndarray, ufuncs, dtypes, etc.

Please note that this module is private.  All functions and objects
are available in the main ``numpy`` namespace - use that instead.

"""
from numpy.version import version as __version__
import os
pass
env_added = []
for envkey in ['OPENBLAS_MAIN_FREE', 'GOTOBLAS_MAIN_FREE']:
    if envkey not in os.environ:
        os.environ[envkey] = '1'
        env_added.append(envkey)
try:
    from . import multiarray
except ImportError as exc:
    import sys
    msg = '\n\nIMPORTANT: PLEASE READ THIS FOR ADVICE ON HOW TO SOLVE THIS ISSUE!\n\nImporting the numpy C-extensions failed. This error can happen for\nmany reasons, often due to issues with your setup or how NumPy was\ninstalled.\n\nWe have compiled some common reasons and troubleshooting tips at:\n\n    https://numpy.org/devdocs/user/troubleshooting-importerror.html\n\nPlease note and check the following:\n\n  * The Python version is: Python%d.%d from "%s"\n  * The NumPy version is: "%s"\n\nand make sure that they are the versions you expect.\nPlease carefully study the documentation linked above for further help.\n\nOriginal error was: %s\n' % (sys.version_info[0], sys.version_info[1], sys.executable, __version__, exc)
    raise ImportError(msg)
finally:
    for envkey in env_added:
        del os.environ[envkey]
del envkey
del env_added
del os
from . import umath
if not (hasattr(multiarray, '_multiarray_umath') and hasattr(umath, '_multiarray_umath')):
    import sys
    path = sys.modules['numpy'].__path__
    msg = 'Something is wrong with the numpy installation. While importing we detected an older version of numpy in {}. One method of fixing this is to repeatedly uninstall numpy until none is found, then reinstall this version.'
    raise ImportError(msg.format(path))
from . import numerictypes as nt
multiarray.set_typeDict(nt.sctypeDict)
pass
from .numeric import *
pass
from .fromnumeric import *
pass
pass
pass
from .records import record, recarray, format_parser
from .memmap import *
from .defchararray import chararray
pass
from .function_base import *
pass
from ._machar import *
pass
from .getlimits import *
pass
from .shape_base import *
pass
from .einsumfunc import *
del nt
pass
from .numeric import absolute as abs
pass
pass
pass
pass
pass
pass
__all__ = []
__all__ += numeric.__all__
__all__ += ['record', 'recarray', 'format_parser']
__all__ += ['chararray']
__all__ += function_base.__all__
__all__ += getlimits.__all__
__all__ += shape_base.__all__
__all__ += einsumfunc.__all__
pass

def _ufunc_reduce(func):
    return func.__name__

def _DType_reconstruct(scalar_type):
    return type(dtype(scalar_type))

def _DType_reduce(DType):
    if DType is dtype:
        return 'dtype'
    scalar_type = DType.type
    return (_DType_reconstruct, (scalar_type,))
pass
import copyreg
copyreg.pickle(ufunc, _ufunc_reduce)
copyreg.pickle(type(dtype), _DType_reduce, _DType_reconstruct)
del copyreg
del _ufunc_reduce
del _DType_reduce
from numpy._pytesttester import PytestTester
pass
del PytestTester
# Debloated
