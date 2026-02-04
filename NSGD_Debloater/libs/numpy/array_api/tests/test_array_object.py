import operator
pass  # [NSGD] 闲置引用被裁剪
import numpy as np
import pytest

from .. import asarray, 
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


def test_validate_index():
    pass  # [NSGD] 函数体被裁剪

def test_operators():
    pass  # [NSGD] 函数体被裁剪


def test_python_scalar_construtors():
    pass  # [NSGD] 函数体被裁剪


def test_device_property():
    pass  # [NSGD] 函数体被裁剪

def test_array_properties():
    pass  # [NSGD] 函数体被裁剪

def test___array__():
    pass  # [NSGD] 函数体被裁剪

def test_allow_newaxis():
    pass  # [NSGD] 函数体被裁剪

def test_disallow_flat_indexing_with_newaxis():
    pass  # [NSGD] 函数体被裁剪

def test_disallow_mask_with_newaxis():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("shape", [(), (5,), (3, 3, 3)])
@pytest.mark.parametrize("index", ["string", False, True])
def test_error_on_invalid_index(shape, index):
    pass  # [NSGD] 函数体被裁剪

def test_mask_0d_array_without_errors():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize(
    "i", [slice(5), slice(5, 0), asarray(True), asarray([0, 1])]
)
def test_error_on_invalid_index_with_ellipsis(i):
    pass  # [NSGD] 函数体被裁剪

def test_array_keys_use_private_array():
    pass  # [NSGD] 函数体被裁剪
