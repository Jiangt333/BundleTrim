import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪

class TestFromString:
    pass  # [NSGD] 类体被裁剪


class TestExtraArgs:
    pass  # [NSGD] 类体被裁剪


class TestFromInt:
    pass  # [NSGD] 类体被裁剪


int_types = [np.byte, np.short, np.intc, np.int_, np.longlong]
uint_types = [np.ubyte, np.ushort, np.uintc, np.uint, np.ulonglong]
float_types = [np.half, np.single, np.double, np.longdouble]
cfloat_types = [np.csingle, np.cdouble, np.clongdouble]


class TestArrayFromScalar:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize("length",
        [5, np.int8(5), np.array(5, dtype=np.uint16)])
def test_void_via_length(length):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("bytes_",
        [b"spam", np.array(567.)])
def test_void_from_byteslike(bytes_):
    pass  # [NSGD] 函数体被裁剪

def test_void_arraylike_trumps_byteslike():
    pass  # [NSGD] 函数体被裁剪

def test_void_dtype_arg():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("data",
        [5, np.int8(5), np.array(5, dtype=np.uint16)])
def test_void_from_integer_with_dtype(data):
    pass  # [NSGD] 函数体被裁剪

def test_void_from_structure():
    pass  # [NSGD] 函数体被裁剪

def test_void_bad_dtype():
    pass  # [NSGD] 函数体被裁剪
