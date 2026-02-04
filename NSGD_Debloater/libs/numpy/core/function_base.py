import functools
import warnings
import operator
import types
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = ['logspace', 'linspace', 'geomspace']


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


def _linspace_dispatcher(start, stop, num=None, endpoint=None, retstep=None,
                         dtype=None, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_linspace_dispatcher)
def linspace(start, stop, num=50, endpoint=True, retstep=False, dtype=None,
             axis=0):
    pass  # [NSGD] 函数体被裁剪


def _logspace_dispatcher(start, stop, num=None, endpoint=None, base=None,
                         dtype=None, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_logspace_dispatcher)
def logspace(start, stop, num=50, endpoint=True, base=10.0, dtype=None,
             axis=0):
    pass  # [NSGD] 函数体被裁剪


def _geomspace_dispatcher(start, stop, num=None, endpoint=None, dtype=None,
                          axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_geomspace_dispatcher)
def geomspace(start, stop, num=50, endpoint=True, dtype=None, axis=0):
    pass  # [NSGD] 函数体被裁剪


def _needs_add_docstring(obj):
    pass  # [NSGD] 函数体被裁剪


def _add_docstring(obj, doc, warn_on_python):
    pass  # [NSGD] 函数体被裁剪


def add_newdoc(place, obj, doc, warn_on_python=True):
    pass  # [NSGD] 函数体被裁剪
