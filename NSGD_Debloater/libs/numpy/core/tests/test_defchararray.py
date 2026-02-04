import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

kw_unicode_true = {'unicode': True}  # make 2to3 work properly
kw_unicode_false = {'unicode': False}

class TestBasic:
    pass  # [NSGD] 类体被裁剪

class TestVecString:
    pass  # [NSGD] 类体被裁剪


class TestWhitespace:
    pass  # [NSGD] 类体被裁剪

class TestChar:
    pass  # [NSGD] 类体被裁剪

class TestComparisons:
    pass  # [NSGD] 类体被裁剪

class TestComparisonsMixed1(TestComparisons):
    pass  # [NSGD] 类体被裁剪

class TestComparisonsMixed2(TestComparisons):
    pass  # [NSGD] 类体被裁剪

class TestInformation:
    pass  # [NSGD] 类体被裁剪


class TestMethods:
    pass  # [NSGD] 类体被裁剪


class TestOperations:
    pass  # [NSGD] 类体被裁剪


def test_empty_indexing():
    pass  # [NSGD] 函数体被裁剪
