import importlib
import codecs
import unicodedata
import pytest
import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from . import util
pass  # [NSGD] 闲置引用被裁剪
import textwrap


class TestNoSpace(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestPublicPrivate:
    pass  # [NSGD] 类体被裁剪


class TestModuleProcedure():
    pass  # [NSGD] 类体被裁剪


class TestExternal(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestCrackFortran(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestMarkinnerspaces:
    pass  # [NSGD] 类体被裁剪

class TestDimSpec(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestModuleDeclaration:
    pass  # [NSGD] 类体被裁剪

class TestEval(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestFortranReader(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪

class TestUnicodeComment(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
