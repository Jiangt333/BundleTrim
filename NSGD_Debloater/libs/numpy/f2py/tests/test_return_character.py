import pytest
pass  # [NSGD] 闲置引用被裁剪
from . import util
import platform

IS_S390X = platform.machine() == "s390x"


class TestReturnCharacter(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestFReturnCharacter(TestReturnCharacter):
    pass  # [NSGD] 类体被裁剪
