
# To analyze Fortran expressions to solve dimensions specifications,
# for instances, we implement a minimal symbolic engine for parsing
# expressions into a tree of expression instances. As a first
# instance, we care only about arithmetic expressions involving
# integers and operations like addition (+), subtraction (-),
# multiplication (*), division (Fortran / is Python //, Fortran // is
# concatenate), and exponentiation (**).  In addition, .pyf files may
# contain C expressions that support here is implemented as well.
#
# TODO: support logical constants (Op.BOOLEAN)
# TODO: support logical operators (.AND., ...)
# TODO: support defined operators (.MYOP., ...)
#
__all__ = ['Expr']


import re
import warnings
from enum import Enum
pass  # [NSGD] 闲置引用被裁剪


class Language(Enum):
    pass  # [NSGD] 类体被裁剪


class Op(Enum):
    pass  # [NSGD] 类体被裁剪


class RelOp(Enum):
    pass  # [NSGD] 类体被裁剪


class ArithOp(Enum):
    pass  # [NSGD] 类体被裁剪


class OpError(Exception):
    pass  # [NSGD] 类体被裁剪


class Precedence(Enum):
    pass  # [NSGD] 类体被裁剪


integer_types = (int,)
number_types = (int, float)


def _pairs_add(d, k, v):
    pass  # [NSGD] 函数体被裁剪


class ExprWarning(UserWarning):
    pass  # [NSGD] 类体被裁剪


def ewarn(message):
    pass  # [NSGD] 函数体被裁剪


class Expr:
    pass  # [NSGD] 类体被裁剪


def normalize(obj):
    pass  # [NSGD] 函数体被裁剪


def as_expr(obj):
    pass  # [NSGD] 函数体被裁剪


def as_symbol(obj):
    pass  # [NSGD] 函数体被裁剪


def as_number(obj, kind=4):
    pass  # [NSGD] 函数体被裁剪


def as_integer(obj, kind=4):
    pass  # [NSGD] 函数体被裁剪


def as_real(obj, kind=4):
    pass  # [NSGD] 函数体被裁剪


def as_string(obj, kind=1):
    pass  # [NSGD] 函数体被裁剪


def as_array(obj):
    pass  # [NSGD] 函数体被裁剪


def as_complex(real, imag=0):
    pass  # [NSGD] 函数体被裁剪


def as_apply(func, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def as_ternary(cond, expr1, expr2):
    pass  # [NSGD] 函数体被裁剪


def as_ref(expr):
    pass  # [NSGD] 函数体被裁剪


def as_deref(expr):
    pass  # [NSGD] 函数体被裁剪


def as_eq(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_ne(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_lt(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_le(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_gt(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_ge(left, right):
    pass  # [NSGD] 函数体被裁剪


def as_terms(obj):
    pass  # [NSGD] 函数体被裁剪


def as_factors(obj):
    pass  # [NSGD] 函数体被裁剪


def as_term_coeff(obj):
    pass  # [NSGD] 函数体被裁剪


def as_numer_denom(obj):
    pass  # [NSGD] 函数体被裁剪


def _counter():
    pass  # [NSGD] 函数体被裁剪


COUNTER = _counter()


def eliminate_quotes(s):
    pass  # [NSGD] 函数体被裁剪


def insert_quotes(s, d):
    pass  # [NSGD] 函数体被裁剪


def replace_parenthesis(s):
    pass  # [NSGD] 函数体被裁剪


def _get_parenthesis_kind(s):
    pass  # [NSGD] 函数体被裁剪


def unreplace_parenthesis(s, d):
    pass  # [NSGD] 函数体被裁剪


def fromstring(s, language=Language.C):
    pass  # [NSGD] 函数体被裁剪


class _Pair:
    pass  # [NSGD] 类体被裁剪


class _FromStringWorker:
    pass  # [NSGD] 类体被裁剪
