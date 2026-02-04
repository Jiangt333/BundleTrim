from numpy.testing import (
    IS_WASM,
)
pass  # [NSGD] 闲置引用被裁剪

import pytest
import sys
import subprocess
import textwrap
pass  # [NSGD] 闲置引用被裁剪


def test_numpy_reloading():
    pass  # [NSGD] 函数体被裁剪

def test_novalue():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="can't start subprocess")
def test_full_reimport():
    pass  # [NSGD] 函数体被裁剪
