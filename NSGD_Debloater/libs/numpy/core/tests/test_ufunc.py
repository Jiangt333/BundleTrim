import warnings
import itertools
import sys
import ctypes as ct

import pytest
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import numpy.core._umath_tests as umt
import numpy.linalg._umath_linalg as uml
import numpy.core._operand_flag_tests as opflag_tests
import numpy.core._rational_tests as _rational_tests
from numpy.testing import (
    HAS_REFCOUNT, IS_WASM
    )
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


UNARY_UFUNCS = [obj for obj in np.core.umath.__dict__.values()
                    if isinstance(obj, np.ufunc)]
UNARY_OBJECT_UFUNCS = [uf for uf in UNARY_UFUNCS if "O->O" in uf.types]


class TestUfuncKwargs:
    pass  # [NSGD] 类体被裁剪


class TestUfuncGenericLoops:
    pass  # [NSGD] 类体被裁剪


def _pickleable_module_global():
    pass  # [NSGD] 函数体被裁剪


class TestUfunc:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize('ufunc', [getattr(np, x) for x in dir(np)
                                if isinstance(getattr(np, x), np.ufunc)])
def test_ufunc_types(ufunc):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize('ufunc', [getattr(np, x) for x in dir(np)
                                if isinstance(getattr(np, x), np.ufunc)])
@np._no_nep50_warning()
def test_ufunc_noncontiguous(ufunc):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('ufunc', [np.sign, np.equal])
def test_ufunc_warn_with_nan(ufunc):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
def test_ufunc_out_casterrors():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("bad_offset", [0, int(np.BUFSIZE * 1.5)])
def test_ufunc_input_casterrors(bad_offset):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="fp errors don't work in wasm")
@pytest.mark.parametrize("bad_offset", [0, int(np.BUFSIZE * 1.5)])
def test_ufunc_input_floatingpoint_error(bad_offset):
    pass  # [NSGD] 函数体被裁剪


def test_trivial_loop_invalid_cast():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
@pytest.mark.parametrize("offset",
        [0, np.BUFSIZE//2, int(1.5*np.BUFSIZE)])
def test_reduce_casterrors(offset):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="fp errors don't work in wasm")
@pytest.mark.parametrize("method",
        [np.add.accumulate, np.add.reduce,
         pytest.param(lambda x: np.add.reduceat(x, [0]), id="reduceat"),
         pytest.param(lambda x: np.log.at(x, [2]), id="at")])
def test_ufunc_methods_floaterrors(method):
    pass  # [NSGD] 函数体被裁剪


def _check_neg_zero(value):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dtype", np.typecodes["AllFloat"])
def test_addition_negative_zero(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["AllFloat"])
@pytest.mark.parametrize("use_initial", [True, False])
def test_addition_reduce_negative_zero(dtype, use_initial):
    pass  # [NSGD] 函数体被裁剪

class TestLowlevelAPIAccess:
    pass  # [NSGD] 类体被裁剪
