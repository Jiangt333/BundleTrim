import functools

import numpy as np
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


__all__ = [
    'ediff1d', 'intersect1d', 'setxor1d', 'union1d', 'setdiff1d', 'unique',
    'in1d', 'isin'
    ]


def _ediff1d_dispatcher(ary, to_end=None, to_begin=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_ediff1d_dispatcher)
def ediff1d(ary, to_end=None, to_begin=None):
    pass  # [NSGD] 函数体被裁剪


def _unpack_tuple(x):
    pass  # [NSGD] 函数体被裁剪


def _unique_dispatcher(ar, return_index=None, return_inverse=None,
                       return_counts=None, axis=None, *, equal_nan=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unique_dispatcher)
def unique(ar, return_index=False, return_inverse=False,
           return_counts=False, axis=None, *, equal_nan=True):
    pass  # [NSGD] 函数体被裁剪


def _unique1d(ar, return_index=False, return_inverse=False,
              return_counts=False, *, equal_nan=True):
    pass  # [NSGD] 函数体被裁剪


def _intersect1d_dispatcher(
        ar1, ar2, assume_unique=None, return_indices=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_intersect1d_dispatcher)
def intersect1d(ar1, ar2, assume_unique=False, return_indices=False):
    pass  # [NSGD] 函数体被裁剪


def _setxor1d_dispatcher(ar1, ar2, assume_unique=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_setxor1d_dispatcher)
def setxor1d(ar1, ar2, assume_unique=False):
    pass  # [NSGD] 函数体被裁剪


def _in1d_dispatcher(ar1, ar2, assume_unique=None, invert=None, *,
                     kind=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_in1d_dispatcher)
def in1d(ar1, ar2, assume_unique=False, invert=False, *, kind=None):
    pass  # [NSGD] 函数体被裁剪


def _isin_dispatcher(element, test_elements, assume_unique=None, invert=None,
                     *, kind=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_isin_dispatcher)
def isin(element, test_elements, assume_unique=False, invert=False, *,
         kind=None):
    pass  # [NSGD] 函数体被裁剪


def _union1d_dispatcher(ar1, ar2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_union1d_dispatcher)
def union1d(ar1, ar2):
    pass  # [NSGD] 函数体被裁剪


def _setdiff1d_dispatcher(ar1, ar2, assume_unique=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_setdiff1d_dispatcher)
def setdiff1d(ar1, ar2, assume_unique=False):
    pass  # [NSGD] 函数体被裁剪
