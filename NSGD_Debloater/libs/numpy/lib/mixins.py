pass  # [NSGD] 闲置引用被裁剪


__all__ = ['NDArrayOperatorsMixin']


def _disables_array_ufunc(obj):
    pass  # [NSGD] 函数体被裁剪


def _binary_method(ufunc, name):
    pass  # [NSGD] 函数体被裁剪


def _reflected_binary_method(ufunc, name):
    pass  # [NSGD] 函数体被裁剪


def _inplace_binary_method(ufunc, name):
    pass  # [NSGD] 函数体被裁剪


def _numeric_methods(ufunc, name):
    pass  # [NSGD] 函数体被裁剪


def _unary_method(ufunc, name):
    pass  # [NSGD] 函数体被裁剪


class NDArrayOperatorsMixin:
    pass  # [NSGD] 类体被裁剪
