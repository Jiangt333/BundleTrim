import sys
import hashlib

import pytest

import numpy as np
from numpy.linalg import LinAlgError
from numpy.testing import (
    assert_, assert_raises, assert_equal, assert_allclose,
    assert_warns, assert_no_warnings, assert_array_equal,
    assert_array_almost_equal, suppress_warnings, IS_WASM)

from numpy.random import Generator, MT19937, 

random = Generator(MT19937())

JUMP_TEST_DATA = [
    {
        "seed": 0,
        "steps": 10,
        "initial": {"key_sha256": "bb1636883c2707b51c5b7fc26c6927af4430f2e0785a8c7bc886337f919f9edf", "pos": 9},
        "jumped": {"key_sha256": "ff682ac12bb140f2d72fba8d3506cf4e46817a0db27aae1683867629031d8d55", "pos": 598},
    },
    {
        "seed":384908324,
        "steps":312,
        "initial": {"key_sha256": "16b791a1e04886ccbbb4d448d6ff791267dc458ae599475d08d5cced29d11614", "pos": 311},
        "jumped": {"key_sha256": "a0110a2cf23b56be0feaed8f787a7fc84bef0cb5623003d75b26bdfa1c18002c", "pos": 276},
    },
    {
        "seed": [839438204, 980239840, 859048019, 821],
        "steps": 511,
        "initial": {"key_sha256": "d306cf01314d51bd37892d874308200951a35265ede54d200f1e065004c3e9ea", "pos": 510},
        "jumped": {"key_sha256": "0e00ab449f01a5195a83b4aee0dfbc2ce8d46466a640b92e33977d2e42f777f8", "pos": 475},
    },
]

@pytest.fixture(scope='module', params=[True, False])
def endpoint(request):
    pass  # [NSGD] 函数体被裁剪


class TestSeed:
    pass  # [NSGD] 类体被裁剪


class TestBinomial:
    pass  # [NSGD] 类体被裁剪


class TestMultinomial:
    pass  # [NSGD] 类体被裁剪

class TestMultivariateHypergeometric:
    pass  # [NSGD] 类体被裁剪


class TestSetState:
    pass  # [NSGD] 类体被裁剪


class TestIntegers:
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


@pytest.mark.parametrize("config", JUMP_TEST_DATA)
def test_jumped(config):
    pass  # [NSGD] 函数体被裁剪


def test_broadcast_size_error():
    pass  # [NSGD] 函数体被裁剪


def test_broadcast_size_scalar():
    pass  # [NSGD] 函数体被裁剪


def test_ragged_shuffle():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("high", [-2, [-2]])
@pytest.mark.parametrize("endpoint", [True, False])
def test_single_arg_integer_exception(high, endpoint):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", ["f4", "f8"])
def test_c_contig_req_out(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", ["f4", "f8"])
@pytest.mark.parametrize("order", ["F", "C"])
@pytest.mark.parametrize("dist", [random.standard_normal, random.random])
def test_contig_req_out(dist, order, dtype):
    pass  # [NSGD] 函数体被裁剪


def test_generator_ctor_old_style_pickle():
    pass  # [NSGD] 函数体被裁剪
