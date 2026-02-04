import sys

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
import pytest
pass  # [NSGD] 闲置引用被裁剪


def test_array_array():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("array", [True, False])
def test_array_impossible_casts(array):
    pass  # [NSGD] 函数体被裁剪


# TODO: remove when fastCopyAndTranspose deprecation expires
@pytest.mark.parametrize("a",
    (
        np.array(2),  # 0D array
        np.array([3, 2, 7, 0]),  # 1D array
        np.arange(6).reshape(2, 3)  # 2D array
    ),
)
def test_fastCopyAndTranspose(a):
    pass  # [NSGD] 函数体被裁剪


def test_array_astype():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dt", ["S", "U"])
def test_array_astype_to_string_discovery_empty(dt):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dt", ["d", "f", "S13", "U32"])
def test_array_astype_to_void(dt):
    pass  # [NSGD] 函数体被裁剪

def test_object_array_astype_to_void():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("t",
    np.sctypes['uint'] + np.sctypes['int'] + np.sctypes['float']
)
def test_array_astype_warning(t):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize(["dtype", "out_dtype"],
        [(np.bytes_, np.bool_),
         (np.unicode_, np.bool_),
         (np.dtype("S10,S9"), np.dtype("?,?"))])
def test_string_to_boolean_cast(dtype, out_dtype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize(["dtype", "out_dtype"],
        [(np.bytes_, np.bool_),
         (np.unicode_, np.bool_),
         (np.dtype("S10,S9"), np.dtype("?,?"))])
def test_string_to_boolean_cast_errors(dtype, out_dtype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("str_type", [str, bytes, np.str_, np.unicode_])
@pytest.mark.parametrize("scalar_type",
        [np.complex64, np.complex128, np.clongdouble])
def test_string_to_complex_cast(str_type, scalar_type):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dtype", np.typecodes["AllFloat"])
def test_none_to_nan_cast(dtype):
    pass  # [NSGD] 函数体被裁剪

def test_copyto_fromscalar():
    pass  # [NSGD] 函数体被裁剪

def test_copyto():
    pass  # [NSGD] 函数体被裁剪

def test_copyto_permut():
    pass  # [NSGD] 函数体被裁剪

def test_copy_order():
    pass  # [NSGD] 函数体被裁剪

def test_contiguous_flags():
    pass  # [NSGD] 函数体被裁剪

def test_broadcast_arrays():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize(["shape", "fill_value", "expected_output"],
        [((2, 2), [5.0,  6.0], np.array([[5.0, 6.0], [5.0, 6.0]])),
         ((3, 2), [1.0,  2.0], np.array([[1.0, 2.0], [1.0, 2.0], [1.0,  2.0]]))])
def test_full_from_list(shape, fill_value, expected_output):
    pass  # [NSGD] 函数体被裁剪

def test_astype_copyflag():
    pass  # [NSGD] 函数体被裁剪
