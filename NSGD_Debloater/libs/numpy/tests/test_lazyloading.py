import sys
import importlib
pass  # [NSGD] 闲置引用被裁剪
import pytest


# Warning raised by _reload_guard() in numpy/__init__.py
@pytest.mark.filterwarnings("ignore:The NumPy module was reloaded")
def test_lazy_load():
    pass  # [NSGD] 函数体被裁剪
