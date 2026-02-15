import sys
import warnings
try:
    __NUMPY_SETUP__
except NameError:
    __NUMPY_SETUP__ = False
if __NUMPY_SETUP__:
    sys.stderr.write('Running from numpy source directory.\n')
else:
    try:
    except ImportError as e:
        raise ImportError(msg) from e
    __all__ = ['ModuleDeprecationWarning', 'VisibleDeprecationWarning']
    __deprecated_attrs__ = {}
    from . import core
    from .core import *
    from . import lib
    from .lib import *
    from . import matrixlib as _mat
    from .matrixlib import *
    import builtins as _builtins
    _msg = "module 'numpy' has no attribute '{n}'.\n`np.{n}` was a deprecated alias for the builtin `{n}`. To avoid this error in existing code, use `{n}` by itself. Doing this will not modify any behavior and is safe. {extended_msg}\nThe aliases was originally deprecated in NumPy 1.20; for more details and guidance see the original release note at:\n    https://numpy.org/devdocs/release/1.20.0-notes.html#deprecations"
    _specific_msg = 'If you specifically wanted the numpy scalar type, use `np.{}` here.'
    _int_extended_msg = 'When replacing `np.{}`, you may wish to use e.g. `np.int64` or `np.int32` to specify the precision. If you wish to review your current use, check the release note link for additional information.'
    _type_info = [('object', ''), ('bool', _specific_msg.format('bool_')), ('float', _specific_msg.format('float64')), ('complex', _specific_msg.format('complex128')), ('str', _specific_msg.format('str_')), ('int', _int_extended_msg.format('int'))]
    __former_attrs__ = {n: _msg.format(n=n, extended_msg=extended_msg) for (n, extended_msg) in _type_info}
    _msg = '`np.{n}` is a deprecated alias for `{an}`.  (Deprecated NumPy 1.24)'
    _type_info = [('bool8', bool_, 'np.bool_'), ('int0', intp, 'np.intp'), ('uint0', uintp, 'np.uintp'), ('str0', str_, 'np.str_'), ('bytes0', bytes_, 'np.bytes_'), ('void0', void, 'np.void'), ('object0', object_, '`np.object0` is a deprecated alias for `np.object_`. `object` can be used instead.  (Deprecated NumPy 1.24)')]
    __future_scalars__ = {'bool', 'long', 'ulong', 'str', 'bytes', 'object'}
    __deprecated_attrs__.update({n: (alias, _msg.format(n=n, an=an)) for (n, alias, an) in _type_info})
    del _msg, _type_info
    from .core import abs
    core.getlimits._register_known_types()
    __all__.extend(['__version__', 'show_config'])
    __all__.extend(core.__all__)
    __all__.extend(_mat.__all__)
    __all__.extend(lib.__all__)
    __all__.extend(['linalg', 'fft', 'random', 'ctypeslib', 'ma'])
    __all__.remove('issubdtype')
    del long, unicode
    __all__.remove('long')
    __all__.remove('unicode')
    __all__.remove('Arrayterator')
    del Arrayterator
    _financial_names = ['fv', 'ipmt', 'irr', 'mirr', 'nper', 'npv', 'pmt', 'ppmt', 'pv', 'rate']
    __expired_functions__ = {name: f'In accordance with NEP 32, the function {name} was removed from NumPy version 1.20.  A replacement for this function is available in the numpy_financial library: https://pypi.org/project/numpy-financial' for name in _financial_names}
    warnings.filterwarnings('ignore', message='numpy.dtype size changed')
    warnings.filterwarnings('ignore', message='numpy.ufunc size changed')
    warnings.filterwarnings('ignore', message='numpy.ndarray size changed')

    def __getattr__(attr):
        import warnings
        raise AttributeError('module {!r} has no attribute {!r}'.format(__name__, attr))

    def __dir__():
        public_symbols -= {'core', 'matrixlib'}
        return list(public_symbols)
    from numpy._pytesttester import PytestTester
    del PytestTester

    def _sanity_check():
        try:
            x = ones(2, dtype=float32)
            if not abs(x.dot(x) - float32(2.0)) < 1e-05:
                raise AssertionError()
        except AssertionError:
            raise RuntimeError(msg.format(__file__)) from None
    _sanity_check()
    del _sanity_check

    def _mac_os_check():
        pass
    if sys.platform == 'darwin':
        with warnings.catch_warnings(record=True) as w:
            _mac_os_check()
    del _mac_os_check
    import os
    use_hugepage = os.environ.get('NUMPY_MADVISE_HUGEPAGE', None)
    if sys.platform == 'linux' and use_hugepage is None:
        try:
            use_hugepage = 1
            kernel_version = os.uname().release.split('.')[:2]
            kernel_version = tuple((int(v) for v in kernel_version))
            if kernel_version < (4, 6):
        except ValueError:
    core.multiarray._set_madvise_hugepage(use_hugepage)
    core.multiarray._multiarray_umath._reload_guard()
    core._set_promotion_state(os.environ.get('NPY_PROMOTION_STATE', 'legacy'))

    def _pyinstaller_hooks_dir():
        return [str(Path(__file__).with_name('_pyinstaller').resolve())]
    del os
from .version import __version__, git_revision as __git_version__
del sys, warnings