pass  # [NSGD] 闲置引用被裁剪

import sys
import types
pass  # [NSGD] 闲置引用被裁剪

import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪


class TestResolveDescriptors:
    pass  # [NSGD] 类体被裁剪


class TestSimpleStridedCall:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(sys.version_info < (3, 9), reason="Requires python 3.9")
@pytest.mark.parametrize(
    "cls", [np.ndarray, np.recarray, np.chararray, np.matrix, np.memmap]
)
class TestClassGetItem:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(sys.version_info >= (3, 9), reason="Requires python 3.8")
def test_class_getitem_38() -> None:
    pass  # [NSGD] 函数体被裁剪
