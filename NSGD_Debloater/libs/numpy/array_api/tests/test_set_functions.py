import pytest
from hypothesis import given
pass  # [NSGD] 闲置引用被裁剪

from numpy import array_api as xp

xps = make_strategies_namespace(xp)


@pytest.mark.parametrize("func", [xp.unique_all, xp.unique_inverse])
@given(xps.arrays(dtype=xps.scalar_dtypes(), shape=xps.array_shapes()))
def test_inverse_indices_shape(func, x):
    pass  # [NSGD] 函数体被裁剪
