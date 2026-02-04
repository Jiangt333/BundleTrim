import numpy.core.numeric as nx
import numpy.core.numerictypes as nt
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import array_function_dispatch
pass  # [NSGD] 闲置引用被裁剪


__all__ = [
    'sqrt', 'log', 'log2', 'logn', 'log10', 'power', 'arccos', 'arcsin',
    'arctanh'
    ]


_ln2 = nx.log(2.0)


def _tocomplex(arr):
    pass  # [NSGD] 函数体被裁剪


def _fix_real_lt_zero(x):
    pass  # [NSGD] 函数体被裁剪


def _fix_int_lt_zero(x):
    pass  # [NSGD] 函数体被裁剪


def _fix_real_abs_gt_1(x):
    pass  # [NSGD] 函数体被裁剪


def _unary_dispatcher(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def sqrt(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def log(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def log10(x):
    pass  # [NSGD] 函数体被裁剪


def _logn_dispatcher(n, x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_logn_dispatcher)
def logn(n, x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def log2(x):
    pass  # [NSGD] 函数体被裁剪


def _power_dispatcher(x, p):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_power_dispatcher)
def power(x, p):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def arccos(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def arcsin(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def arctanh(x):
    pass  # [NSGD] 函数体被裁剪
