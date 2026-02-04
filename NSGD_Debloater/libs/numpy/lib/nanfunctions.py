import functools
import warnings
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


__all__ = [
    'nansum', 'nanmax', 'nanmin', 'nanargmax', 'nanargmin', 'nanmean',
    'nanmedian', 'nanpercentile', 'nanvar', 'nanstd', 'nanprod',
    'nancumsum', 'nancumprod', 'nanquantile'
    ]


def _nan_mask(a, out=None):
    pass  # [NSGD] 函数体被裁剪

def _replace_nan(a, val):
    pass  # [NSGD] 函数体被裁剪


def _copyto(a, val, mask):
    pass  # [NSGD] 函数体被裁剪


def _remove_nan_1d(arr1d, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def _divide_by_count(a, b, out=None):
    pass  # [NSGD] 函数体被裁剪


def _nanmin_dispatcher(a, axis=None, out=None, keepdims=None,
                       initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanmin_dispatcher)
def nanmin(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue,
           where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanmax_dispatcher(a, axis=None, out=None, keepdims=None,
                       initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanmax_dispatcher)
def nanmax(a, axis=None, out=None, keepdims=np._NoValue, initial=np._NoValue,
           where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanargmin_dispatcher(a, axis=None, out=None, *, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanargmin_dispatcher)
def nanargmin(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanargmax_dispatcher(a, axis=None, out=None, *, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanargmax_dispatcher)
def nanargmax(a, axis=None, out=None, *, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nansum_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None,
                       initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nansum_dispatcher)
def nansum(a, axis=None, dtype=None, out=None, keepdims=np._NoValue,
           initial=np._NoValue, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanprod_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None,
                        initial=None, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanprod_dispatcher)
def nanprod(a, axis=None, dtype=None, out=None, keepdims=np._NoValue,
            initial=np._NoValue, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nancumsum_dispatcher(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nancumsum_dispatcher)
def nancumsum(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _nancumprod_dispatcher(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nancumprod_dispatcher)
def nancumprod(a, axis=None, dtype=None, out=None):
    pass  # [NSGD] 函数体被裁剪


def _nanmean_dispatcher(a, axis=None, dtype=None, out=None, keepdims=None,
                        *, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanmean_dispatcher)
def nanmean(a, axis=None, dtype=None, out=None, keepdims=np._NoValue,
            *, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanmedian1d(arr1d, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def _nanmedian(a, axis=None, out=None, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def _nanmedian_small(a, axis=None, out=None, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def _nanmedian_dispatcher(
        a, axis=None, out=None, overwrite_input=None, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanmedian_dispatcher)
def nanmedian(a, axis=None, out=None, overwrite_input=False, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanpercentile_dispatcher(
        a, q, axis=None, out=None, overwrite_input=None,
        method=None, keepdims=None, *, interpolation=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanpercentile_dispatcher)
def nanpercentile(
        a,
        q,
        axis=None,
        out=None,
        overwrite_input=False,
        method="linear",
        keepdims=np._NoValue,
        *,
        interpolation=None,
):
    pass  # [NSGD] 函数体被裁剪


def _nanquantile_dispatcher(a, q, axis=None, out=None, overwrite_input=None,
                            method=None, keepdims=None, *, interpolation=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanquantile_dispatcher)
def nanquantile(
        a,
        q,
        axis=None,
        out=None,
        overwrite_input=False,
        method="linear",
        keepdims=np._NoValue,
        *,
        interpolation=None,
):
    pass  # [NSGD] 函数体被裁剪


def _nanquantile_unchecked(
        a,
        q,
        axis=None,
        out=None,
        overwrite_input=False,
        method="linear",
        keepdims=np._NoValue,
):
    pass  # [NSGD] 函数体被裁剪


def _nanquantile_ureduce_func(a, q, axis=None, out=None, overwrite_input=False,
                              method="linear"):
    pass  # [NSGD] 函数体被裁剪


def _nanquantile_1d(arr1d, q, overwrite_input=False, method="linear"):
    pass  # [NSGD] 函数体被裁剪


def _nanvar_dispatcher(a, axis=None, dtype=None, out=None, ddof=None,
                       keepdims=None, *, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanvar_dispatcher)
def nanvar(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue,
           *, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _nanstd_dispatcher(a, axis=None, dtype=None, out=None, ddof=None,
                       keepdims=None, *, where=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_nanstd_dispatcher)
def nanstd(a, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue,
           *, where=np._NoValue):
    pass  # [NSGD] 函数体被裁剪
