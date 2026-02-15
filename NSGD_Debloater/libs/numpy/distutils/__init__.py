import warnings
warnings.warn('\n\n  `numpy.distutils` is deprecated since NumPy 1.23.0, as a result\n  of the deprecation of `distutils` itself. It will be removed for\n  Python >= 3.12. For older Python versions it will remain present.\n  It is recommended to use `setuptools < 60.0` for those Python versions.\n  For more details, see:\n    https://numpy.org/devdocs/reference/distutils_status_migration.html \n\n', DeprecationWarning, stacklevel=2)
del warnings

def customized_fcompiler(plat=None, compiler=None):
    pass

def customized_ccompiler(plat=None, compiler=None, verbose=1):
    pass