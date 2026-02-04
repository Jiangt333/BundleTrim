import warnings

# 2018-05-29, PendingDeprecationWarning added to matrix.__new__
# 2020-01-23, numpy 1.19.0 PendingDeprecatonWarning
warnings.warn("Importing from numpy.matlib is deprecated since 1.19.0. "
              "The matrix subclass is not the recommended way to represent "
              "matrices or deal with linear algebra (see "
              "https://docs.scipy.org/doc/numpy/user/numpy-for-matlab-users.html). "
              "Please adjust your code to use regular ndarray. ",
              PendingDeprecationWarning, stacklevel=2)

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__version__ = np.__version__

__all__ = np.__all__[:] # copy numpy namespace
__all__ += ['rand', 'randn', 'repmat']

def empty(shape, dtype=None, order='C'):
    pass  # [NSGD] 函数体被裁剪

def ones(shape, dtype=None, order='C'):
    pass  # [NSGD] 函数体被裁剪

def zeros(shape, dtype=None, order='C'):
    pass  # [NSGD] 函数体被裁剪

def identity(n,dtype=None):
    pass  # [NSGD] 函数体被裁剪

def eye(n,M=None, k=0, dtype=float, order='C'):
    pass  # [NSGD] 函数体被裁剪

def rand(*args):
    pass  # [NSGD] 函数体被裁剪

def randn(*args):
    pass  # [NSGD] 函数体被裁剪

def repmat(a, m, n):
    pass  # [NSGD] 函数体被裁剪
