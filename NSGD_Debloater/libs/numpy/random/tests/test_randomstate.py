import hashlib
import pickle
import sys
import warnings

import numpy as np
import pytest
from numpy.testing import (
        IS_WASM
        )
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

INT_FUNCS = {'binomial': (100.0, 0.6),
             'geometric': (.5,),
             'hypergeometric': (20, 20, 10),
             'logseries': (.5,),
             'multinomial': (20, np.ones(6) / 6.0),
             'negative_binomial': (100, .5),
             'poisson': (10.0,),
             'zipf': (2,),
             }
pass  # [NSGD] 未执行If逻辑


@pytest.fixture(scope='module', params=INT_FUNCS)
def int_func(request):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture
def restore_singleton_bitgen():
    pass  # [NSGD] 函数体被裁剪


def assert_mt19937_state_equal(a, b):
    pass  # [NSGD] 函数体被裁剪


class TestSeed:
    pass  # [NSGD] 类体被裁剪


class TestBinomial:
    pass  # [NSGD] 类体被裁剪


class TestMultinomial:
    pass  # [NSGD] 类体被裁剪


class TestSetState:
    pass  # [NSGD] 类体被裁剪


class TestRandint:
    pass  # [NSGD] 类体被裁剪


class TestRandomDist:
    pass  # [NSGD] 类体被裁剪


class TestBroadcast:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(IS_WASM, reason="can't start thread")
class TestThread:
    pass  # [NSGD] 类体被裁剪


# See Issue #4263
class TestSingleEltArrayInput:
    pass  # [NSGD] 类体被裁剪


# Ensure returned array dtype is correct for platform
def test_integer_dtype(int_func):
    pass  # [NSGD] 函数体被裁剪


def test_integer_repeat(int_func):
    pass  # [NSGD] 函数体被裁剪


def test_broadcast_size_error():
    pass  # [NSGD] 函数体被裁剪


def test_randomstate_ctor_old_style_pickle():
    pass  # [NSGD] 函数体被裁剪

def test_hot_swap(restore_singleton_bitgen):
    pass  # [NSGD] 函数体被裁剪


def test_seed_alt_bit_gen(restore_singleton_bitgen):
    pass  # [NSGD] 函数体被裁剪


def test_state_error_alt_bit_gen(restore_singleton_bitgen):
    pass  # [NSGD] 函数体被裁剪


def test_swap_worked(restore_singleton_bitgen):
    pass  # [NSGD] 函数体被裁剪


def test_swapped_singleton_against_direct(restore_singleton_bitgen):
    pass  # [NSGD] 函数体被裁剪
