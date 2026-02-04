
__all__ = ['matrix_power', 'solve', 'tensorsolve', 'tensorinv', 'inv',
           'cholesky', 'eigvals', 'eigvalsh', 'pinv', 'slogdet', 'det',
           'svd', 'eig', 'eigh', 'lstsq', 'norm', 'qr', 'cond', 'matrix_rank',
           'LinAlgError', 'multi_dot']

import functools
import operator
import warnings

from numpy.core import (
    double,
    cdouble, )
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy.linalg')


fortran_int = intc


@set_module('numpy.linalg')
class LinAlgError(Exception):
    pass  # [NSGD] 类体被裁剪


def _determine_error_states():
    pass  # [NSGD] 函数体被裁剪

# Dealing with errors in _umath_linalg
_linalg_error_extobj = _determine_error_states()
del _determine_error_states

def _raise_linalgerror_singular(err, flag):
    pass  # [NSGD] 函数体被裁剪

def _raise_linalgerror_nonposdef(err, flag):
    pass  # [NSGD] 函数体被裁剪

def _raise_linalgerror_eigenvalues_nonconvergence(err, flag):
    pass  # [NSGD] 函数体被裁剪

def _raise_linalgerror_svd_nonconvergence(err, flag):
    pass  # [NSGD] 函数体被裁剪

def _raise_linalgerror_lstsq(err, flag):
    pass  # [NSGD] 函数体被裁剪

def _raise_linalgerror_qr(err, flag):
    pass  # [NSGD] 函数体被裁剪

def get_linalg_error_extobj(callback):
    pass  # [NSGD] 函数体被裁剪

def _makearray(a):
    pass  # [NSGD] 函数体被裁剪

def isComplexType(t):
    pass  # [NSGD] 函数体被裁剪

_real_types_map = {single : single,
                   double : double,
                   csingle : single,
                   cdouble : double}

_complex_types_map = {single : csingle,
                      double : cdouble,
                      csingle : csingle,
                      cdouble : cdouble}

def _realType(t, default=double):
    pass  # [NSGD] 函数体被裁剪

def _complexType(t, default=cdouble):
    pass  # [NSGD] 函数体被裁剪

def _commonType(*arrays):
    pass  # [NSGD] 函数体被裁剪


def _to_native_byte_order(*arrays):
    pass  # [NSGD] 函数体被裁剪


def _assert_2d(*arrays):
    pass  # [NSGD] 函数体被裁剪

def _assert_stacked_2d(*arrays):
    pass  # [NSGD] 函数体被裁剪

def _assert_stacked_square(*arrays):
    pass  # [NSGD] 函数体被裁剪

def _assert_finite(*arrays):
    pass  # [NSGD] 函数体被裁剪

def _is_empty_2d(arr):
    pass  # [NSGD] 函数体被裁剪


def transpose(a):
    pass  # [NSGD] 函数体被裁剪

# Linear equations

def _tensorsolve_dispatcher(a, b, axes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_tensorsolve_dispatcher)
def tensorsolve(a, b, axes=None):
    pass  # [NSGD] 函数体被裁剪


def _solve_dispatcher(a, b):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_solve_dispatcher)
def solve(a, b):
    pass  # [NSGD] 函数体被裁剪


def _tensorinv_dispatcher(a, ind=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_tensorinv_dispatcher)
def tensorinv(a, ind=2):
    pass  # [NSGD] 函数体被裁剪


# Matrix inversion

def _unary_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def inv(a):
    pass  # [NSGD] 函数体被裁剪


def _matrix_power_dispatcher(a, n):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_matrix_power_dispatcher)
def matrix_power(a, n):
    pass  # [NSGD] 函数体被裁剪


# Cholesky decomposition


@array_function_dispatch(_unary_dispatcher)
def cholesky(a):
    pass  # [NSGD] 函数体被裁剪


# QR decomposition

def _qr_dispatcher(a, mode=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_qr_dispatcher)
def qr(a, mode='reduced'):
    pass  # [NSGD] 函数体被裁剪

# Eigenvalues


@array_function_dispatch(_unary_dispatcher)
def eigvals(a):
    pass  # [NSGD] 函数体被裁剪


def _eigvalsh_dispatcher(a, UPLO=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_eigvalsh_dispatcher)
def eigvalsh(a, UPLO='L'):
    pass  # [NSGD] 函数体被裁剪

def _convertarray(a):
    pass  # [NSGD] 函数体被裁剪


# Eigenvectors


@array_function_dispatch(_unary_dispatcher)
def eig(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_eigvalsh_dispatcher)
def eigh(a, UPLO='L'):
    pass  # [NSGD] 函数体被裁剪


# Singular value decomposition

def _svd_dispatcher(a, full_matrices=None, compute_uv=None, hermitian=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_svd_dispatcher)
def svd(a, full_matrices=True, compute_uv=True, hermitian=False):
    pass  # [NSGD] 函数体被裁剪


def _cond_dispatcher(x, p=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_cond_dispatcher)
def cond(x, p=None):
    pass  # [NSGD] 函数体被裁剪


def _matrix_rank_dispatcher(A, tol=None, hermitian=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_matrix_rank_dispatcher)
def matrix_rank(A, tol=None, hermitian=False):
    pass  # [NSGD] 函数体被裁剪


# Generalized inverse

def _pinv_dispatcher(a, rcond=None, hermitian=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_pinv_dispatcher)
def pinv(a, rcond=1e-15, hermitian=False):
    pass  # [NSGD] 函数体被裁剪


# Determinant


@array_function_dispatch(_unary_dispatcher)
def slogdet(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_dispatcher)
def det(a):
    pass  # [NSGD] 函数体被裁剪


# Linear Least Squares

def _lstsq_dispatcher(a, b, rcond=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_lstsq_dispatcher)
def lstsq(a, b, rcond="warn"):
    pass  # [NSGD] 函数体被裁剪


def _multi_svd_norm(x, row_axis, col_axis, op):
    pass  # [NSGD] 函数体被裁剪


def _norm_dispatcher(x, ord=None, axis=None, keepdims=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_norm_dispatcher)
def norm(x, ord=None, axis=None, keepdims=False):
    pass  # [NSGD] 函数体被裁剪


# multi_dot

def _multidot_dispatcher(arrays, *, out=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_multidot_dispatcher)
def multi_dot(arrays, *, out=None):
    pass  # [NSGD] 函数体被裁剪


def _multi_dot_three(A, B, C, out=None):
    pass  # [NSGD] 函数体被裁剪


def _multi_dot_matrix_chain_order(arrays, return_costs=False):
    pass  # [NSGD] 函数体被裁剪


def _multi_dot(arrays, order, i, j, out=None):
    pass  # [NSGD] 函数体被裁剪
