import sys
import os
import pytest
pass  # [NSGD] 闲置引用被裁剪
import subprocess

import numpy as np
from numpy.testing import IS_WASM

is_inplace = isfile(pathjoin(dirname(np.__file__),  '..', 'setup.py'))


def find_f2py_commands():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(is_inplace, reason="Cannot test f2py command inplace")
@pytest.mark.xfail(reason="Test is unreliable")
@pytest.mark.parametrize('f2py_cmd', find_f2py_commands())
def test_f2py(f2py_cmd):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_WASM, reason="Cannot start subprocess")
def test_pep338():
    pass  # [NSGD] 函数体被裁剪
