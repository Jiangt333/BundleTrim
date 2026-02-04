import sys
import pytest
import weakref
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行Try块


@pytest.mark.skipif(ctypes is None,
                    reason="ctypes not available in this python")
@pytest.mark.skipif(sys.platform == 'cygwin',
                    reason="Known to fail on cygwin")
class TestLoadLibrary:
    pass  # [NSGD] 类体被裁剪


class TestNdpointer:
    pass  # [NSGD] 类体被裁剪

@pytest.mark.skipif(ctypes is None,
                    reason="ctypes not available on this python installation")
class TestNdpointerCFunc:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(ctypes is None,
                    reason="ctypes not available on this python installation")
class TestAsArray:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.skipif(ctypes is None,
                    reason="ctypes not available on this python installation")
class TestAsCtypesType:
    pass  # [NSGD] 类体被裁剪
