import pytest
pass  # [NSGD] 闲置引用被裁剪


@pytest.mark.parametrize(
    "obj, axis, expected",
    [
        ([0, 0], -1, [0, 1]),
        ([0, 1, 0], -1, [1, 0, 2]),
        ([[0, 1], [1, 1]], 0, [[1, 0], [0, 1]]),
        ([[0, 1], [1, 1]], 1, [[1, 0], [0, 1]]),
    ],
)
def test_stable_desc_argsort(obj, axis, expected):
    pass  # [NSGD] 函数体被裁剪
