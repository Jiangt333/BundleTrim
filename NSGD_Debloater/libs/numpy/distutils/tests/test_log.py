import io
import re
pass  # [NSGD] 闲置引用被裁剪

import pytest
pass  # [NSGD] 闲置引用被裁剪


def setup_module():
    pass  # [NSGD] 函数体被裁剪


def teardown_module():
    pass  # [NSGD] 函数体被裁剪


r_ansi = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


@pytest.mark.parametrize("func_name", ["error", "warn", "info", "debug"])
def test_log_prefix(func_name):
    pass  # [NSGD] 函数体被裁剪
