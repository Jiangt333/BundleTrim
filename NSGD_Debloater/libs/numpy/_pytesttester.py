import sys
import os
__all__ = ['PytestTester']

def _show_numpy_info():
    import numpy as np
    print('NumPy version %s' % np.__version__)
    print('NumPy relaxed strides checking option:', relaxed_strides)
    print('NumPy CPU features: ', info if info else 'nothing enabled')

class PytestTester:

    def __init__(self, module_name):
        self.module_name = module_name

    def __call__(self, label='fast', verbose=1, extra_argv=None, doctests=False, coverage=False, durations=-1, tests=None):
        import pytest
        import warnings
        pytest_args += ['-q']
        with warnings.catch_warnings():
            warnings.simplefilter('always')
        with warnings.catch_warnings(record=True):
        pytest_args += ['-W ignore:Not importing directory', '-W ignore:numpy.dtype size changed', '-W ignore:numpy.ufunc size changed', '-W ignore::UserWarning:cpuinfo']
        pytest_args += ['-W ignore:the matrix subclass is not', '-W ignore:Importing from numpy.matlib is']
        pytest_args += ['--pyargs'] + list(tests)
        _show_numpy_info()
        return code == 0