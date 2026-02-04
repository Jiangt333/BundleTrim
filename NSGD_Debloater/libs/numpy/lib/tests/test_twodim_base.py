pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪


import pytest


def get_mat(n):
    pass  # [NSGD] 函数体被裁剪


class TestEye:
    pass  # [NSGD] 类体被裁剪


class TestDiag:
    pass  # [NSGD] 类体被裁剪


class TestFliplr:
    pass  # [NSGD] 类体被裁剪


class TestFlipud:
    pass  # [NSGD] 类体被裁剪


class TestHistogram2d:
    pass  # [NSGD] 类体被裁剪


class TestTri:
    pass  # [NSGD] 类体被裁剪


def test_tril_triu_ndim2():
    pass  # [NSGD] 函数体被裁剪


def test_tril_triu_ndim3():
    pass  # [NSGD] 函数体被裁剪


def test_tril_triu_with_inf():
    pass  # [NSGD] 函数体被裁剪


def test_tril_triu_dtype():
    pass  # [NSGD] 函数体被裁剪


def test_mask_indices():
    pass  # [NSGD] 函数体被裁剪


def test_tril_indices():
    pass  # [NSGD] 函数体被裁剪


class TestTriuIndices:
    pass  # [NSGD] 类体被裁剪


class TestTrilIndicesFrom:
    pass  # [NSGD] 类体被裁剪


class TestTriuIndicesFrom:
    pass  # [NSGD] 类体被裁剪


class TestVander:
    pass  # [NSGD] 类体被裁剪
