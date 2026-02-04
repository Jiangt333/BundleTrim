import os
import shutil
import subprocess
import sys
import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行Try块

pytestmark = pytest.mark.skipif(cython is None, reason="requires cython")


@pytest.fixture
def install_temp(request, tmp_path):
    pass  # [NSGD] 函数体被裁剪


def test_is_timedelta64_object(install_temp):
    pass  # [NSGD] 函数体被裁剪


def test_is_datetime64_object(install_temp):
    pass  # [NSGD] 函数体被裁剪


def test_get_datetime64_value(install_temp):
    pass  # [NSGD] 函数体被裁剪


def test_get_timedelta64_value(install_temp):
    pass  # [NSGD] 函数体被裁剪


def test_get_datetime64_unit(install_temp):
    pass  # [NSGD] 函数体被裁剪


def test_abstract_scalars(install_temp):
    pass  # [NSGD] 函数体被裁剪
