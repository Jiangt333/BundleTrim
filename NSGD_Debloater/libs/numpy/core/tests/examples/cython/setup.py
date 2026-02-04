
import numpy as np
from distutils.core import setup
from Cython.Build import cythonize
pass  # [NSGD] 闲置引用被裁剪
import os

macros = [("NPY_NO_DEPRECATED_API", 0)]

checks = Extension(
    "checks",
    sources=[os.path.join('.', "checks.pyx")],
    include_dirs=[np.get_include()],
    define_macros=macros,
)

extensions = [checks]

setup(
    ext_modules=cythonize(extensions)
)
