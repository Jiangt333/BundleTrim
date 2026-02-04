
import pickle

import pytest
import numpy as np

_ArrayMemoryError = np.core._exceptions._ArrayMemoryError
_UFuncNoLoopError = np.core._exceptions._UFuncNoLoopError

class TestArrayMemoryError:
    pass  # [NSGD] 类体被裁剪


class TestUFuncNoLoopError:
    pass  # [NSGD] 类体被裁剪


@pytest.mark.parametrize("args", [
    (2, 1, None),
    (2, 1, "test_prefix"),
    ("test message",),
])
class TestAxisError:
    pass  # [NSGD] 类体被裁剪
