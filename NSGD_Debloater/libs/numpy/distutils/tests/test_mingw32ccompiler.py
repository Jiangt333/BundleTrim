import shutil
import subprocess
import sys
import pytest
pass  # [NSGD] 闲置引用被裁剪


@pytest.mark.skipif(sys.platform != 'win32', reason='win32 only test')
def test_build_import():
    pass  # [NSGD] 函数体被裁剪
