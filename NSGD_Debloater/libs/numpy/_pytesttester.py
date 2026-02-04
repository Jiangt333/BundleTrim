import sys
import os

__all__ = ['PytestTester']


def _show_numpy_info():
    pass  # [NSGD] 函数体被裁剪


class PytestTester:
    def __init__(self, module_name):
        self.module_name = module_name

    def __call__(self, label='fast', verbose=1, extra_argv=None,
                 doctests=False, coverage=False, durations=-1, tests=None):
        pass  # [NSGD] 函数体被裁剪
