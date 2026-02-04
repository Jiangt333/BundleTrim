import collections.abc
import functools
import re
import sys
import warnings

import numpy as np
import numpy.core.numeric as _nx
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.umath import (
    pi, 
    )
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import builtins
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


__all__ = [
    'select', 'piecewise', 'trim_zeros', 'copy', 'iterable', 'percentile',
    'diff', 'gradient', 'angle', 'unwrap', 'sort_complex', 'disp', 'flip',
    'rot90', 'extract', 'place', 'vectorize', 'asarray_chkfinite', 'average',
    'bincount', 'digitize', 'cov', 'corrcoef',
    'msort', 'median', 'sinc', 'hamming', 'hanning', 'bartlett',
    'blackman', 'kaiser', 'trapz', 'i0', 'add_newdoc', 'add_docstring',
    'meshgrid', 'delete', 'insert', 'append', 'interp', 'add_newdoc_ufunc',
    'quantile'
    ]

# _QuantileMethods is a dictionary listing all the supported methods to
# compute quantile/percentile.
#
# Below virtual_index refer to the index of the element where the percentile
# would be found in the sorted sample.
# When the sample contains exactly the percentile wanted, the virtual_index is
# an integer to the index of this element.
# When the percentile wanted is in between two elements, the virtual_index
# is made of a integer part (a.k.a 'i' or 'left') and a fractional part
# (a.k.a 'g' or 'gamma')
#
# Each method in _QuantileMethods has two properties
# get_virtual_index : Callable
#   The function used to compute the virtual_index.
# fix_gamma : Callable
#   A function used for discret methods to force the index to a specific value.
_QuantileMethods = dict(
    # --- HYNDMAN and FAN METHODS
    # Discrete methods
    inverted_cdf=dict(
        get_virtual_index=lambda n, quantiles: _inverted_cdf(n, quantiles),
        fix_gamma=lambda gamma, _: gamma,  # should never be called
    ),
    averaged_inverted_cdf=dict(
        get_virtual_index=lambda n, quantiles: (n * quantiles) - 1,
        fix_gamma=lambda gamma, _: _get_gamma_mask(
            shape=gamma.shape,
            default_value=1.,
            conditioned_value=0.5,
            where=gamma == 0),
    ),
    closest_observation=dict(
        get_virtual_index=lambda n, quantiles: _closest_observation(n,
                                                                    quantiles),
        fix_gamma=lambda gamma, _: gamma,  # should never be called
    ),
    # Continuous methods
    interpolated_inverted_cdf=dict(
        get_virtual_index=lambda n, quantiles:
        _compute_virtual_index(n, quantiles, 0, 1),
        fix_gamma=lambda gamma, _: gamma,
    ),
    hazen=dict(
        get_virtual_index=lambda n, quantiles:
        _compute_virtual_index(n, quantiles, 0.5, 0.5),
        fix_gamma=lambda gamma, _: gamma,
    ),
    weibull=dict(
        get_virtual_index=lambda n, quantiles:
        _compute_virtual_index(n, quantiles, 0, 0),
        fix_gamma=lambda gamma, _: gamma,
    ),
    # Default method.
    # To avoid some rounding issues, `(n-1) * quantiles` is preferred to
    # `_compute_virtual_index(n, quantiles, 1, 1)`.
    # They are mathematically equivalent.
    linear=dict(
        get_virtual_index=lambda n, quantiles: (n - 1) * quantiles,
        fix_gamma=lambda gamma, _: gamma,
    ),
    median_unbiased=dict(
        get_virtual_index=lambda n, quantiles:
        _compute_virtual_index(n, quantiles, 1 / 3.0, 1 / 3.0),
        fix_gamma=lambda gamma, _: gamma,
    ),
    normal_unbiased=dict(
        get_virtual_index=lambda n, quantiles:
        _compute_virtual_index(n, quantiles, 3 / 8.0, 3 / 8.0),
        fix_gamma=lambda gamma, _: gamma,
    ),
    # --- OTHER METHODS
    lower=dict(
        get_virtual_index=lambda n, quantiles: np.floor(
            (n - 1) * quantiles).astype(np.intp),
        fix_gamma=lambda gamma, _: gamma,
        # should never be called, index dtype is int
    ),
    higher=dict(
        get_virtual_index=lambda n, quantiles: np.ceil(
            (n - 1) * quantiles).astype(np.intp),
        fix_gamma=lambda gamma, _: gamma,
        # should never be called, index dtype is int
    ),
    midpoint=dict(
        get_virtual_index=lambda n, quantiles: 0.5 * (
                np.floor((n - 1) * quantiles)
                + np.ceil((n - 1) * quantiles)),
        fix_gamma=lambda gamma, index: _get_gamma_mask(
            shape=gamma.shape,
            default_value=0.5,
            conditioned_value=0.,
            where=index % 1 == 0),
    ),
    nearest=dict(
        get_virtual_index=lambda n, quantiles: np.around(
            (n - 1) * quantiles).astype(np.intp),
        fix_gamma=lambda gamma, _: gamma,
        # should never be called, index dtype is int
    ))


def _rot90_dispatcher(m, k=None, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rot90_dispatcher)
def rot90(m, k=1, axes=(0, 1)):
    pass  # [NSGD] 函数体被裁剪


def _flip_dispatcher(m, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_flip_dispatcher)
def flip(m, axis=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def iterable(y):
    pass  # [NSGD] 函数体被裁剪


def _average_dispatcher(a, axis=None, weights=None, returned=None, *,
                        keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_average_dispatcher)
def average(a, axis=None, weights=None, returned=False, *,
            keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def asarray_chkfinite(a, dtype=None, order=None):
    pass  # [NSGD] 函数体被裁剪


def _piecewise_dispatcher(x, condlist, funclist, *args, **kw):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_piecewise_dispatcher)
def piecewise(x, condlist, funclist, *args, **kw):
    pass  # [NSGD] 函数体被裁剪


def _select_dispatcher(condlist, choicelist, default=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_select_dispatcher)
def select(condlist, choicelist, default=0):
    pass  # [NSGD] 函数体被裁剪


def _copy_dispatcher(a, order=None, subok=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_copy_dispatcher)
def copy(a, order='K', subok=False):
    pass  # [NSGD] 函数体被裁剪

# Basic operations


def _gradient_dispatcher(f, *varargs, axis=None, edge_order=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_gradient_dispatcher)
def gradient(f, *varargs, axis=None, edge_order=1):
    pass  # [NSGD] 函数体被裁剪


def _diff_dispatcher(a, n=None, axis=None, prepend=None, append=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_diff_dispatcher)
def diff(a, n=1, axis=-1, prepend=np._NoValue, append=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def _interp_dispatcher(x, xp, fp, left=None, right=None, period=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_interp_dispatcher)
def interp(x, xp, fp, left=None, right=None, period=None):
    pass  # [NSGD] 函数体被裁剪


def _angle_dispatcher(z, deg=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_angle_dispatcher)
def angle(z, deg=False):
    pass  # [NSGD] 函数体被裁剪


def _unwrap_dispatcher(p, discont=None, axis=None, *, period=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unwrap_dispatcher)
def unwrap(p, discont=None, axis=-1, *, period=2*pi):
    pass  # [NSGD] 函数体被裁剪


def _sort_complex(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_sort_complex)
def sort_complex(a):
    pass  # [NSGD] 函数体被裁剪


def _trim_zeros(filt, trim=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trim_zeros)
def trim_zeros(filt, trim='fb'):
    pass  # [NSGD] 函数体被裁剪


def _extract_dispatcher(condition, arr):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_extract_dispatcher)
def extract(condition, arr):
    pass  # [NSGD] 函数体被裁剪


def _place_dispatcher(arr, mask, vals):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_place_dispatcher)
def place(arr, mask, vals):
    pass  # [NSGD] 函数体被裁剪


def disp(mesg, device=None, linefeed=True):
    pass  # [NSGD] 函数体被裁剪


# See https://docs.scipy.org/doc/numpy/reference/c-api.generalized-ufuncs.html
_DIMENSION_NAME = r'\w+'
_CORE_DIMENSION_LIST = '(?:{0:}(?:,{0:})*)?'.format(_DIMENSION_NAME)
_ARGUMENT = r'\({}\)'.format(_CORE_DIMENSION_LIST)
_ARGUMENT_LIST = '{0:}(?:,{0:})*'.format(_ARGUMENT)
_SIGNATURE = '^{0:}->{0:}$'.format(_ARGUMENT_LIST)


def _parse_gufunc_signature(signature):
    pass  # [NSGD] 函数体被裁剪


def _update_dim_sizes(dim_sizes, arg, core_dims):
    pass  # [NSGD] 函数体被裁剪


def _parse_input_dimensions(args, input_core_dims):
    pass  # [NSGD] 函数体被裁剪


def _calculate_shapes(broadcast_shape, dim_sizes, list_of_core_dims):
    pass  # [NSGD] 函数体被裁剪


def _create_arrays(broadcast_shape, dim_sizes, list_of_core_dims, dtypes,
                   results=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
class vectorize:
    pass  # [NSGD] 类体被裁剪


def _cov_dispatcher(m, y=None, rowvar=None, bias=None, ddof=None,
                    fweights=None, aweights=None, *, dtype=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cov_dispatcher)
def cov(m, y=None, rowvar=True, bias=False, ddof=None, fweights=None,
        aweights=None, *, dtype=None):
    pass  # [NSGD] 函数体被裁剪


def _corrcoef_dispatcher(x, y=None, rowvar=None, bias=None, ddof=None, *,
                         dtype=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_corrcoef_dispatcher)
def corrcoef(x, y=None, rowvar=True, bias=np._NoValue, ddof=np._NoValue, *,
             dtype=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def blackman(M):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def bartlett(M):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def hanning(M):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def hamming(M):
    pass  # [NSGD] 函数体被裁剪


## Code from cephes for i0

_i0A = [
    -4.41534164647933937950E-18,
    3.33079451882223809783E-17,
    -2.43127984654795469359E-16,
    1.71539128555513303061E-15,
    -1.16853328779934516808E-14,
    7.67618549860493561688E-14,
    -4.85644678311192946090E-13,
    2.95505266312963983461E-12,
    -1.72682629144155570723E-11,
    9.67580903537323691224E-11,
    -5.18979560163526290666E-10,
    2.65982372468238665035E-9,
    -1.30002500998624804212E-8,
    6.04699502254191894932E-8,
    -2.67079385394061173391E-7,
    1.11738753912010371815E-6,
    -4.41673835845875056359E-6,
    1.64484480707288970893E-5,
    -5.75419501008210370398E-5,
    1.88502885095841655729E-4,
    -5.76375574538582365885E-4,
    1.63947561694133579842E-3,
    -4.32430999505057594430E-3,
    1.05464603945949983183E-2,
    -2.37374148058994688156E-2,
    4.93052842396707084878E-2,
    -9.49010970480476444210E-2,
    1.71620901522208775349E-1,
    -3.04682672343198398683E-1,
    6.76795274409476084995E-1
    ]

_i0B = [
    -7.23318048787475395456E-18,
    -4.83050448594418207126E-18,
    4.46562142029675999901E-17,
    3.46122286769746109310E-17,
    -2.82762398051658348494E-16,
    -3.42548561967721913462E-16,
    1.77256013305652638360E-15,
    3.81168066935262242075E-15,
    -9.55484669882830764870E-15,
    -4.15056934728722208663E-14,
    1.54008621752140982691E-14,
    3.85277838274214270114E-13,
    7.18012445138366623367E-13,
    -1.79417853150680611778E-12,
    -1.32158118404477131188E-11,
    -3.14991652796324136454E-11,
    1.18891471078464383424E-11,
    4.94060238822496958910E-10,
    3.39623202570838634515E-9,
    2.26666899049817806459E-8,
    2.04891858946906374183E-7,
    2.89137052083475648297E-6,
    6.88975834691682398426E-5,
    3.36911647825569408990E-3,
    8.04490411014108831608E-1
    ]


def _chbevl(x, vals):
    pass  # [NSGD] 函数体被裁剪


def _i0_1(x):
    pass  # [NSGD] 函数体被裁剪


def _i0_2(x):
    pass  # [NSGD] 函数体被裁剪


def _i0_dispatcher(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_i0_dispatcher)
def i0(x):
    pass  # [NSGD] 函数体被裁剪

## End of cephes code for i0


@set_module('numpy')
def kaiser(M, beta):
    pass  # [NSGD] 函数体被裁剪


def _sinc_dispatcher(x):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_sinc_dispatcher)
def sinc(x):
    pass  # [NSGD] 函数体被裁剪


def _msort_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_msort_dispatcher)
def msort(a):
    pass  # [NSGD] 函数体被裁剪


def _ureduce(a, func, keepdims=False, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def _median_dispatcher(
        a, axis=None, out=None, overwrite_input=None, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_median_dispatcher)
def median(a, axis=None, out=None, overwrite_input=False, keepdims=False):
    pass  # [NSGD] 函数体被裁剪


def _median(a, axis=None, out=None, overwrite_input=False):
    pass  # [NSGD] 函数体被裁剪


def _percentile_dispatcher(a, q, axis=None, out=None, overwrite_input=None,
                           method=None, keepdims=None, *, interpolation=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_percentile_dispatcher)
def percentile(a,
               q,
               axis=None,
               out=None,
               overwrite_input=False,
               method="linear",
               keepdims=False,
               *,
               interpolation=None):
    pass  # [NSGD] 函数体被裁剪


def _quantile_dispatcher(a, q, axis=None, out=None, overwrite_input=None,
                         method=None, keepdims=None, *, interpolation=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_quantile_dispatcher)
def quantile(a,
             q,
             axis=None,
             out=None,
             overwrite_input=False,
             method="linear",
             keepdims=False,
             *,
             interpolation=None):
    pass  # [NSGD] 函数体被裁剪


def _quantile_unchecked(a,
                        q,
                        axis=None,
                        out=None,
                        overwrite_input=False,
                        method="linear",
                        keepdims=False):
    pass  # [NSGD] 函数体被裁剪


def _quantile_is_valid(q):
    pass  # [NSGD] 函数体被裁剪


def _check_interpolation_as_method(method, interpolation, fname):
    pass  # [NSGD] 函数体被裁剪


def _compute_virtual_index(n, quantiles, alpha: float, beta: float):
    pass  # [NSGD] 函数体被裁剪


def _get_gamma(virtual_indexes, previous_indexes, method):
    pass  # [NSGD] 函数体被裁剪


def _lerp(a, b, t, out=None):
    pass  # [NSGD] 函数体被裁剪


def _get_gamma_mask(shape, default_value, conditioned_value, where):
    pass  # [NSGD] 函数体被裁剪


def _discret_interpolation_to_boundaries(index, gamma_condition_fun):
    pass  # [NSGD] 函数体被裁剪


def _closest_observation(n, quantiles):
    pass  # [NSGD] 函数体被裁剪


def _inverted_cdf(n, quantiles):
    pass  # [NSGD] 函数体被裁剪


def _quantile_ureduce_func(
        a: np.array,
        q: np.array,
        axis: int = None,
        out=None,
        overwrite_input: bool = False,
        method="linear",
) -> np.array:
    pass  # [NSGD] 函数体被裁剪


def _get_indexes(arr, virtual_indexes, valid_values_count):
    pass  # [NSGD] 函数体被裁剪


def _quantile(
        arr: np.array,
        quantiles: np.array,
        axis: int = -1,
        method="linear",
        out=None,
):
    pass  # [NSGD] 函数体被裁剪


def _trapz_dispatcher(y, x=None, dx=None, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_trapz_dispatcher)
def trapz(y, x=None, dx=1.0, axis=-1):
    pass  # [NSGD] 函数体被裁剪


def _meshgrid_dispatcher(*xi, copy=None, sparse=None, indexing=None):
    pass  # [NSGD] 函数体被裁剪


# Based on scitools meshgrid
@array_function_dispatch(_meshgrid_dispatcher)
def meshgrid(*xi, copy=True, sparse=False, indexing='xy'):
    pass  # [NSGD] 函数体被裁剪


def _delete_dispatcher(arr, obj, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_delete_dispatcher)
def delete(arr, obj, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _insert_dispatcher(arr, obj, values, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_insert_dispatcher)
def insert(arr, obj, values, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _append_dispatcher(arr, values, axis=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_append_dispatcher)
def append(arr, values, axis=None):
    pass  # [NSGD] 函数体被裁剪


def _digitize_dispatcher(x, bins, right=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_digitize_dispatcher)
def digitize(x, bins, right=False):
    pass  # [NSGD] 函数体被裁剪
