# pylint: disable-msg=W0611, W0612, W0511,R0201
import numpy as np
from numpy.lib.mixins import NDArrayOperatorsMixin
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.ma.core import (
    MaskedArray, 
    )
# from numpy.ma.core import (

def assert_startswith(a, b):
    pass  # [NSGD] 函数体被裁剪

class SubArray(np.ndarray):
    pass  # [NSGD] 类体被裁剪


subarray = SubArray


class SubMaskedArray(MaskedArray):
    pass  # [NSGD] 类体被裁剪


class MSubArray(SubArray, MaskedArray):
    pass  # [NSGD] 类体被裁剪

msubarray = MSubArray


# Also a subclass that overrides __str__, __repr__ and __setitem__, disallowing
# setting to non-class values (and thus np.ma.core.masked_print_option)
# and overrides __array_wrap__, updating the info dict, to check that this
# doesn't get destroyed by MaskedArray._update_from.  But this one also needs
# its own iterator...
class CSAIterator:
    pass  # [NSGD] 类体被裁剪


class ComplicatedSubArray(SubArray):
    pass  # [NSGD] 类体被裁剪


class WrappedArray(NDArrayOperatorsMixin):
    pass  # [NSGD] 类体被裁剪


class TestSubclassing:
    pass  # [NSGD] 类体被裁剪


class ArrayNoInheritance:
    pass  # [NSGD] 类体被裁剪


def test_array_no_inheritance():
    pass  # [NSGD] 函数体被裁剪


class TestClassWrapping:
    pass  # [NSGD] 类体被裁剪
