pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import array_function_dispatch, set_module

# Created by Pearu Peterson, September 2002

__all__ = ['fftshift', 'ifftshift', 'fftfreq', 'rfftfreq']

integer_types = (int, integer)


def _fftshift_dispatcher(x, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftshift_dispatcher, module='numpy.fft')
def fftshift(x, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftshift_dispatcher, module='numpy.fft')
def ifftshift(x, axes=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy.fft')
def fftfreq(n, d=1.0):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy.fft')
def rfftfreq(n, d=1.0):
    pass  # [NSGD] 函数体被裁剪
