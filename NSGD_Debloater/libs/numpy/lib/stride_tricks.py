import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import array_function_dispatch, set_module

__all__ = ['broadcast_to', 'broadcast_arrays', 'broadcast_shapes']


class DummyArray:

    def __init__(self, interface, base=None):
        pass  # [NSGD] 函数体被裁剪


def _maybe_view_as_subclass(original_array, new_array):
    pass  # [NSGD] 函数体被裁剪


def as_strided(x, shape=None, strides=None, subok=False, writeable=True):
    pass  # [NSGD] 函数体被裁剪


def _sliding_window_view_dispatcher(x, window_shape, axis=None, *,
                                    subok=None, writeable=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_sliding_window_view_dispatcher)
def sliding_window_view(x, window_shape, axis=None, *,
                        subok=False, writeable=False):
    pass  # [NSGD] 函数体被裁剪


def _broadcast_to(array, shape, subok, readonly):
    pass  # [NSGD] 函数体被裁剪


def _broadcast_to_dispatcher(array, shape, subok=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_broadcast_to_dispatcher, module='numpy')
def broadcast_to(array, shape, subok=False):
    pass  # [NSGD] 函数体被裁剪


def _broadcast_shape(*args):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def broadcast_shapes(*args):
    pass  # [NSGD] 函数体被裁剪


def _broadcast_arrays_dispatcher(*args, subok=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_broadcast_arrays_dispatcher, module='numpy')
def broadcast_arrays(*args, subok=False):
    pass  # [NSGD] 函数体被裁剪
