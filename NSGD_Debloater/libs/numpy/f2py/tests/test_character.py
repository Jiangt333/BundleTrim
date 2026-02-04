import pytest
import textwrap
pass  # [NSGD] 闲置引用被裁剪
import numpy as np
from numpy.f2py.tests import util


class TestCharacterString(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestCharacter(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestMiscCharacter(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestStringScalarArr(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
