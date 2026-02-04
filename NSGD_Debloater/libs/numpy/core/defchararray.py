import functools
pass  # [NSGD] 闲置引用被裁剪
from .numeric import ndarray, 
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import numpy

__all__ = [
    'equal', 'not_equal', 'greater_equal', 'less_equal',
    'greater', 'less', 'str_len', 'add', 'multiply', 'mod', 'capitalize',
    'center', 'count', 'decode', 'encode', 'endswith', 'expandtabs',
    'find', 'index', 'isalnum', 'isalpha', 'isdigit', 'islower', 'isspace',
    'istitle', 'isupper', 'join', 'ljust', 'lower', 'lstrip', 'partition',
    'replace', 'rfind', 'rindex', 'rjust', 'rpartition', 'rsplit',
    'rstrip', 'split', 'splitlines', 'startswith', 'strip', 'swapcase',
    'title', 'translate', 'upper', 'zfill', 'isnumeric', 'isdecimal',
    'array', 'asarray'
    ]


_globalvar = 0

array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy.char')


def _use_unicode(*args):
    pass  # [NSGD] 函数体被裁剪

def _to_string_or_unicode_array(result):
    pass  # [NSGD] 函数体被裁剪

def _clean_args(*args):
    pass  # [NSGD] 函数体被裁剪

def _get_num_chars(a):
    pass  # [NSGD] 函数体被裁剪


def _binary_op_dispatcher(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def equal(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def not_equal(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def greater_equal(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def less_equal(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def greater(x1, x2):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def less(x1, x2):
    pass  # [NSGD] 函数体被裁剪


def _unary_op_dispatcher(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def str_len(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_binary_op_dispatcher)
def add(x1, x2):
    pass  # [NSGD] 函数体被裁剪


def _multiply_dispatcher(a, i):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_multiply_dispatcher)
def multiply(a, i):
    pass  # [NSGD] 函数体被裁剪


def _mod_dispatcher(a, values):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_mod_dispatcher)
def mod(a, values):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def capitalize(a):
    pass  # [NSGD] 函数体被裁剪


def _center_dispatcher(a, width, fillchar=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_center_dispatcher)
def center(a, width, fillchar=' '):
    pass  # [NSGD] 函数体被裁剪


def _count_dispatcher(a, sub, start=None, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_dispatcher)
def count(a, sub, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


def _code_dispatcher(a, encoding=None, errors=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_code_dispatcher)
def decode(a, encoding=None, errors=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_code_dispatcher)
def encode(a, encoding=None, errors=None):
    pass  # [NSGD] 函数体被裁剪


def _endswith_dispatcher(a, suffix, start=None, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_endswith_dispatcher)
def endswith(a, suffix, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


def _expandtabs_dispatcher(a, tabsize=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_expandtabs_dispatcher)
def expandtabs(a, tabsize=8):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_dispatcher)
def find(a, sub, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_dispatcher)
def index(a, sub, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isalnum(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isalpha(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isdigit(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def islower(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isspace(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def istitle(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isupper(a):
    pass  # [NSGD] 函数体被裁剪


def _join_dispatcher(sep, seq):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_join_dispatcher)
def join(sep, seq):
    pass  # [NSGD] 函数体被裁剪



def _just_dispatcher(a, width, fillchar=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_just_dispatcher)
def ljust(a, width, fillchar=' '):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def lower(a):
    pass  # [NSGD] 函数体被裁剪


def _strip_dispatcher(a, chars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_strip_dispatcher)
def lstrip(a, chars=None):
    pass  # [NSGD] 函数体被裁剪


def _partition_dispatcher(a, sep):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_partition_dispatcher)
def partition(a, sep):
    pass  # [NSGD] 函数体被裁剪


def _replace_dispatcher(a, old, new, count=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_replace_dispatcher)
def replace(a, old, new, count=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_dispatcher)
def rfind(a, sub, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_count_dispatcher)
def rindex(a, sub, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_just_dispatcher)
def rjust(a, width, fillchar=' '):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_partition_dispatcher)
def rpartition(a, sep):
    pass  # [NSGD] 函数体被裁剪


def _split_dispatcher(a, sep=None, maxsplit=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_split_dispatcher)
def rsplit(a, sep=None, maxsplit=None):
    pass  # [NSGD] 函数体被裁剪


def _strip_dispatcher(a, chars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_strip_dispatcher)
def rstrip(a, chars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_split_dispatcher)
def split(a, sep=None, maxsplit=None):
    pass  # [NSGD] 函数体被裁剪


def _splitlines_dispatcher(a, keepends=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_splitlines_dispatcher)
def splitlines(a, keepends=None):
    pass  # [NSGD] 函数体被裁剪


def _startswith_dispatcher(a, prefix, start=None, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_startswith_dispatcher)
def startswith(a, prefix, start=0, end=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_strip_dispatcher)
def strip(a, chars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def swapcase(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def title(a):
    pass  # [NSGD] 函数体被裁剪


def _translate_dispatcher(a, table, deletechars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_translate_dispatcher)
def translate(a, table, deletechars=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def upper(a):
    pass  # [NSGD] 函数体被裁剪


def _zfill_dispatcher(a, width):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_zfill_dispatcher)
def zfill(a, width):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isnumeric(a):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_unary_op_dispatcher)
def isdecimal(a):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
class chararray(ndarray):
    pass  # [NSGD] 类体被裁剪


@set_module("numpy.char")
def array(obj, itemsize=None, copy=True, unicode=None, order=None):
    pass  # [NSGD] 函数体被裁剪


@set_module("numpy.char")
def asarray(obj, itemsize=None, unicode=None, order=None):
    pass  # [NSGD] 函数体被裁剪
