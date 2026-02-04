import os
import shutil
import subprocess
import sys
import sysconfig
import pytest

from numpy.testing import IS_WASM


@pytest.mark.skipif(IS_WASM, reason="Can't start subprocess")
@pytest.mark.xfail(
    sysconfig.get_config_var("Py_DEBUG"),
    reason=(
        "Py_LIMITED_API is incompatible with Py_DEBUG, Py_TRACE_REFS, "
        "and Py_REF_DEBUG"
    ),
)
def test_limited_api(tmp_path):
    pass  # [NSGD] 函数体被裁剪
