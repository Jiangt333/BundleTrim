import os
import pytest
import sys
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import IS_WASM
pass  # [NSGD] 闲置引用被裁剪

class redirect_stdout:
    pass  # [NSGD] 类体被裁剪

class redirect_stderr:
    pass  # [NSGD] 类体被裁剪

class emulate_nonposix:
    pass  # [NSGD] 类体被裁剪


def test_exec_command_stdout():
    pass  # [NSGD] 函数体被裁剪

def test_exec_command_stderr():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="Cannot start subprocess")
class TestExecCommand:
    pass  # [NSGD] 类体被裁剪
