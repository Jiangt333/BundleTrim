class Language(Enum):
    pass

class Op(Enum):
    pass

class RelOp(Enum):
    pass

class ArithOp(Enum):
    pass

class OpError(Exception):
    pass

class Precedence(Enum):
    pass

def _pairs_add(d, k, v):
    pass

class ExprWarning(UserWarning):
    pass

def ewarn(message):
    pass

class Expr:
    pass

def normalize(obj):
    pass

def as_expr(obj):
    pass

def as_symbol(obj):
    pass

def as_number(obj, kind=4):
    pass

def as_integer(obj, kind=4):
    pass

def as_real(obj, kind=4):
    pass

def as_string(obj, kind=1):
    pass

def as_array(obj):
    pass

def as_complex(real, imag=0):
    pass

def as_apply(func, *args, **kwargs):
    pass

def as_ternary(cond, expr1, expr2):
    pass

def as_ref(expr):
    pass

def as_deref(expr):
    pass

def as_eq(left, right):
    pass

def as_ne(left, right):
    pass

def as_lt(left, right):
    pass

def as_le(left, right):
    pass

def as_gt(left, right):
    pass

def as_ge(left, right):
    pass

def as_terms(obj):
    pass

def as_factors(obj):
    pass

def as_term_coeff(obj):
    pass

def as_numer_denom(obj):
    pass

def _counter():
    pass

def eliminate_quotes(s):
    pass

def insert_quotes(s, d):
    pass

def replace_parenthesis(s):
    pass

def _get_parenthesis_kind(s):
    pass

def unreplace_parenthesis(s, d):
    pass

def fromstring(s, language=Language.C):
    pass

class _Pair:
    pass

class _FromStringWorker:
    pass