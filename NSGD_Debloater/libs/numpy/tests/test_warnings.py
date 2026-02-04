import pytest
pass  # [NSGD] 闲置引用被裁剪
import ast
import tokenize
import numpy

class ParseCall(ast.NodeVisitor):
    pass  # [NSGD] 类体被裁剪


class FindFuncs(ast.NodeVisitor):
    pass  # [NSGD] 类体被裁剪


@pytest.mark.slow
def test_warning_calls():
    pass  # [NSGD] 函数体被裁剪
