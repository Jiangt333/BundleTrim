import re
import inspect
import warnings
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

_param = namedtuple("param", "args kwargs")

class param(_param):
    pass  # [NSGD] 类体被裁剪


def parameterized_argument_value_pairs(func, p):
    pass  # [NSGD] 函数体被裁剪

def short_repr(x, n=64):
    pass  # [NSGD] 函数体被裁剪

def default_doc_func(func, num, p):
    pass  # [NSGD] 函数体被裁剪

def default_name_func(func, num, p):
    pass  # [NSGD] 函数体被裁剪


# force nose for numpy purposes.
_test_runner_override = 'nose'
_test_runner_guess = False
_test_runners = set(["unittest", "unittest2", "nose", "nose2", "pytest"])
_test_runner_aliases = {
    "_pytest": "pytest",
}

def set_test_runner(name):
    pass  # [NSGD] 函数体被裁剪

def detect_runner():
    pass  # [NSGD] 函数体被裁剪

class parameterized:
    pass  # [NSGD] 类体被裁剪
