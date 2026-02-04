import sys
import itertools

import pytest
import numpy as np
from numpy.testing import IS_PYPY

# This is the structure of the table used for plain objects:
#
# +-+-+-+
# |x|y|z|
# +-+-+-+

# Structure of a plain array description:
Pdescr = [
    ('x', 'i4', (2,)),
    ('y', 'f8', (2, 2)),
    ('z', 'u1')]

# A plain list of tuples with values for testing:
PbufferT = [
    # x     y                  z
    ([3, 2], [[6., 4.], [6., 4.]], 8),
    ([4, 3], [[7., 5.], [7., 5.]], 9),
    ]


# This is the structure of the table used for nested objects (DON'T PANIC!):
#
# +-+---------------------------------+-----+----------+-+-+
# |x|Info                             |color|info      |y|z|
# | +-----+--+----------------+----+--+     +----+-----+ | |
# | |value|y2|Info2           |name|z2|     |Name|Value| | |
# | |     |  +----+-----+--+--+    |  |     |    |     | | |
# | |     |  |name|value|y3|z3|    |  |     |    |     | | |
# +-+-----+--+----+-----+--+--+----+--+-----+----+-----+-+-+
#

# The corresponding nested array description:
Ndescr = [
    ('x', 'i4', (2,)),
    ('Info', [
        ('value', 'c16'),
        ('y2', 'f8'),
        ('Info2', [
            ('name', 'S2'),
            ('value', 'c16', (2,)),
            ('y3', 'f8', (2,)),
            ('z3', 'u4', (2,))]),
        ('name', 'S2'),
        ('z2', 'b1')]),
    ('color', 'S2'),
    ('info', [
        ('Name', 'U8'),
        ('Value', 'c16')]),
    ('y', 'f8', (2, 2)),
    ('z', 'u1')]

NbufferT = [
    # x     Info                                                color info        y                  z
    #       value y2 Info2                            name z2         Name Value
    #                name   value    y3       z3
    ([3, 2], (6j, 6., (b'nn', [6j, 4j], [6., 4.], [1, 2]), b'NN', True),
     b'cc', ('NN', 6j), [[6., 4.], [6., 4.]], 8),
    ([4, 3], (7j, 7., (b'oo', [7j, 5j], [7., 5.], [2, 1]), b'OO', False),
     b'dd', ('OO', 7j), [[7., 5.], [7., 5.]], 9),
    ]


byteorder = {'little':'<', 'big':'>'}[sys.byteorder]

def normalize_descr(descr):
    pass  # [NSGD] 函数体被裁剪


############################################################
#    Creation tests
############################################################

class CreateZeros:
    pass  # [NSGD] 类体被裁剪


class TestCreateZerosPlain(CreateZeros):
    pass  # [NSGD] 类体被裁剪

class TestCreateZerosNested(CreateZeros):
    pass  # [NSGD] 类体被裁剪


class CreateValues:
    pass  # [NSGD] 类体被裁剪


class TestCreateValuesPlainSingle(CreateValues):
    pass  # [NSGD] 类体被裁剪

class TestCreateValuesPlainMultiple(CreateValues):
    pass  # [NSGD] 类体被裁剪

class TestCreateValuesNestedSingle(CreateValues):
    pass  # [NSGD] 类体被裁剪

class TestCreateValuesNestedMultiple(CreateValues):
    pass  # [NSGD] 类体被裁剪


############################################################
#    Reading tests
############################################################

class ReadValuesPlain:
    pass  # [NSGD] 类体被裁剪


class TestReadValuesPlainSingle(ReadValuesPlain):
    pass  # [NSGD] 类体被裁剪

class TestReadValuesPlainMultiple(ReadValuesPlain):
    pass  # [NSGD] 类体被裁剪

class ReadValuesNested:
    pass  # [NSGD] 类体被裁剪


class TestReadValuesNestedSingle(ReadValuesNested):
    pass  # [NSGD] 类体被裁剪

class TestReadValuesNestedMultiple(ReadValuesNested):
    pass  # [NSGD] 类体被裁剪

class TestEmptyField:
    pass  # [NSGD] 类体被裁剪

class TestCommonType:
    pass  # [NSGD] 类体被裁剪

class TestMultipleFields:
    pass  # [NSGD] 类体被裁剪


class TestIsSubDType:
    pass  # [NSGD] 类体被裁剪


class TestSctypeDict:
    pass  # [NSGD] 类体被裁剪

class TestBitName:
    pass  # [NSGD] 类体被裁剪


class TestMaximumSctype:
    pass  # [NSGD] 类体被裁剪


class Test_sctype2char:
    pass  # [NSGD] 类体被裁剪

@pytest.mark.parametrize("rep, expected", [
    (np.int32, True),
    (list, False),
    (1.1, False),
    (str, True),
    (np.dtype(np.float64), True),
    (np.dtype((np.int16, (3, 4))), True),
    (np.dtype([('a', np.int8)]), True),
    ])
def test_issctype(rep, expected):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(sys.flags.optimize > 1,
                    reason="no docstrings present to inspect when PYTHONOPTIMIZE/Py_OptimizeFlag > 1")
@pytest.mark.xfail(IS_PYPY,
                   reason="PyPy cannot modify tp_doc after PyType_Ready")
class TestDocStrings:
    pass  # [NSGD] 类体被裁剪


class TestScalarTypeNames:
    pass  # [NSGD] 类体被裁剪
