import itertools

import pytest

import numpy as np
pass  # [NSGD] 闲置引用被裁剪

# Setup for optimize einsum
chars = 'abcdefghij'
sizes = np.array([2, 3, 4, 5, 4, 3, 2, 6, 5, 4, 3])
global_size_dict = dict(zip(chars, sizes))


class TestEinsum:
    pass  # [NSGD] 类体被裁剪

class TestEinsumPath:
    pass  # [NSGD] 类体被裁剪

def test_overlap():
    pass  # [NSGD] 函数体被裁剪
