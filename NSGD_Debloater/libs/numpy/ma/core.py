# pylint: disable-msg=E1002
import builtins
import inspect
import operator
import warnings
import textwrap
import re
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
import numpy.core.umath as umath
import numpy.core.numerictypes as ntypes
pass  # [NSGD] 闲置引用被裁剪
from numpy import ndarray, _NoValue
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


__all__ = [
    'MAError', 'MaskError', 'MaskType', 'MaskedArray', 'abs', 'absolute',
    'add', 'all', 'allclose', 'allequal', 'alltrue', 'amax', 'amin',
    'angle', 'anom', 'anomalies', 'any', 'append', 'arange', 'arccos',
    'arccosh', 'arcsin', 'arcsinh', 'arctan', 'arctan2', 'arctanh',
    'argmax', 'argmin', 'argsort', 'around', 'array', 'asanyarray',
    'asarray', 'bitwise_and', 'bitwise_or', 'bitwise_xor', 'bool_', 'ceil',
    'choose', 'clip', 'common_fill_value', 'compress', 'compressed',
    'concatenate', 'conjugate', 'convolve', 'copy', 'correlate', 'cos', 'cosh',
    'count', 'cumprod', 'cumsum', 'default_fill_value', 'diag', 'diagonal',
    'diff', 'divide', 'empty', 'empty_like', 'equal', 'exp',
    'expand_dims', 'fabs', 'filled', 'fix_invalid', 'flatten_mask',
    'flatten_structured_array', 'floor', 'floor_divide', 'fmod',
    'frombuffer', 'fromflex', 'fromfunction', 'getdata', 'getmask',
    'getmaskarray', 'greater', 'greater_equal', 'harden_mask', 'hypot',
    'identity', 'ids', 'indices', 'inner', 'innerproduct', 'isMA',
    'isMaskedArray', 'is_mask', 'is_masked', 'isarray', 'left_shift',
    'less', 'less_equal', 'log', 'log10', 'log2',
    'logical_and', 'logical_not', 'logical_or', 'logical_xor', 'make_mask',
    'make_mask_descr', 'make_mask_none', 'mask_or', 'masked',
    'masked_array', 'masked_equal', 'masked_greater',
    'masked_greater_equal', 'masked_inside', 'masked_invalid',
    'masked_less', 'masked_less_equal', 'masked_not_equal',
    'masked_object', 'masked_outside', 'masked_print_option',
    'masked_singleton', 'masked_values', 'masked_where', 'max', 'maximum',
    'maximum_fill_value', 'mean', 'min', 'minimum', 'minimum_fill_value',
    'mod', 'multiply', 'mvoid', 'ndim', 'negative', 'nomask', 'nonzero',
    'not_equal', 'ones', 'ones_like', 'outer', 'outerproduct', 'power', 'prod',
    'product', 'ptp', 'put', 'putmask', 'ravel', 'remainder',
    'repeat', 'reshape', 'resize', 'right_shift', 'round', 'round_',
    'set_fill_value', 'shape', 'sin', 'sinh', 'size', 'soften_mask',
    'sometrue', 'sort', 'sqrt', 'squeeze', 'std', 'subtract', 'sum',
    'swapaxes', 'take', 'tan', 'tanh', 'trace', 'transpose', 'true_divide',
    'var', 'where', 'zeros', 'zeros_like',
    ]

MaskType = np.bool_
nomask = MaskType(0)

class MaskedArrayFutureWarning(FutureWarning):
    pass  # [NSGD] 类体被裁剪

def _deprecate_argsort_axis(arr):
    pass  # [NSGD] 函数体被裁剪


def doc_note(initialdoc, note):
    pass  # [NSGD] 函数体被裁剪


def get_object_signature(obj):
    pass  # [NSGD] 函数体被裁剪


###############################################################################
#                              Exceptions                                     #
###############################################################################


class MAError(Exception):
    pass  # [NSGD] 类体被裁剪


class MaskError(MAError):
    pass  # [NSGD] 类体被裁剪


###############################################################################
#                           Filling options                                   #
###############################################################################


# b: boolean - c: complex - f: floats - i: integer - O: object - S: string
default_filler = {'b': True,
                  'c': 1.e20 + 0.0j,
                  'f': 1.e20,
                  'i': 999999,
                  'O': '?',
                  'S': b'N/A',
                  'u': 999999,
                  'V': b'???',
                  'U': 'N/A'
                  }

# Add datetime64 and timedelta64 types
for v in ["Y", "M", "W", "D", "h", "m", "s", "ms", "us", "ns", "ps",
          "fs", "as"]:
    default_filler["M8[" + v + "]"] = np.datetime64("NaT", v)
    default_filler["m8[" + v + "]"] = np.timedelta64("NaT", v)

float_types_list = [np.half, np.single, np.double, np.longdouble,
                    np.csingle, np.cdouble, np.clongdouble]
max_filler = ntypes._minvals
max_filler.update([(k, -np.inf) for k in float_types_list[:4]])
max_filler.update([(k, complex(-np.inf, -np.inf)) for k in float_types_list[-3:]])

min_filler = ntypes._maxvals
min_filler.update([(k,  +np.inf) for k in float_types_list[:4]])
min_filler.update([(k, complex(+np.inf, +np.inf)) for k in float_types_list[-3:]])

del float_types_list

def _recursive_fill_value(dtype, f):
    pass  # [NSGD] 函数体被裁剪


def _get_dtype_of(obj):
    pass  # [NSGD] 函数体被裁剪


def default_fill_value(obj):
    pass  # [NSGD] 函数体被裁剪


def _extremum_fill_value(obj, extremum, extremum_name):
    pass  # [NSGD] 函数体被裁剪


def minimum_fill_value(obj):
    pass  # [NSGD] 函数体被裁剪


def maximum_fill_value(obj):
    pass  # [NSGD] 函数体被裁剪


def _recursive_set_fill_value(fillvalue, dt):
    pass  # [NSGD] 函数体被裁剪


def _check_fill_value(fill_value, ndtype):
    pass  # [NSGD] 函数体被裁剪


def set_fill_value(a, fill_value):
    pass  # [NSGD] 函数体被裁剪


def get_fill_value(a):
    pass  # [NSGD] 函数体被裁剪


def common_fill_value(a, b):
    pass  # [NSGD] 函数体被裁剪


def filled(a, fill_value=None):
    pass  # [NSGD] 函数体被裁剪


def get_masked_subclass(*arrays):
    pass  # [NSGD] 函数体被裁剪


def getdata(a, subok=True):
    pass  # [NSGD] 函数体被裁剪


get_data = getdata


def fix_invalid(a, mask=nomask, copy=True, fill_value=None):
    pass  # [NSGD] 函数体被裁剪

def is_string_or_list_of_strings(val):
    pass  # [NSGD] 函数体被裁剪

###############################################################################
#                                  Ufuncs                                     #
###############################################################################


ufunc_domain = {}
ufunc_fills = {}


class _DomainCheckInterval:
    pass  # [NSGD] 类体被裁剪


class _DomainTan:
    pass  # [NSGD] 类体被裁剪


class _DomainSafeDivide:
    pass  # [NSGD] 类体被裁剪


class _DomainGreater:
    pass  # [NSGD] 类体被裁剪


class _DomainGreaterEqual:
    pass  # [NSGD] 类体被裁剪


class _MaskedUFunc:
    pass  # [NSGD] 类体被裁剪


class _MaskedUnaryOperation(_MaskedUFunc):
    pass  # [NSGD] 类体被裁剪


class _MaskedBinaryOperation(_MaskedUFunc):
    pass  # [NSGD] 类体被裁剪



class _DomainedBinaryOperation(_MaskedUFunc):
    pass  # [NSGD] 类体被裁剪


# Unary ufuncs
exp = _MaskedUnaryOperation(umath.exp)
conjugate = _MaskedUnaryOperation(umath.conjugate)
sin = _MaskedUnaryOperation(umath.sin)
cos = _MaskedUnaryOperation(umath.cos)
arctan = _MaskedUnaryOperation(umath.arctan)
arcsinh = _MaskedUnaryOperation(umath.arcsinh)
sinh = _MaskedUnaryOperation(umath.sinh)
cosh = _MaskedUnaryOperation(umath.cosh)
tanh = _MaskedUnaryOperation(umath.tanh)
abs = absolute = _MaskedUnaryOperation(umath.absolute)
angle = _MaskedUnaryOperation(angle)  # from numpy.lib.function_base
fabs = _MaskedUnaryOperation(umath.fabs)
negative = _MaskedUnaryOperation(umath.negative)
floor = _MaskedUnaryOperation(umath.floor)
ceil = _MaskedUnaryOperation(umath.ceil)
around = _MaskedUnaryOperation(np.round_)
logical_not = _MaskedUnaryOperation(umath.logical_not)

# Domained unary ufuncs
sqrt = _MaskedUnaryOperation(umath.sqrt, 0.0,
                             _DomainGreaterEqual(0.0))
log = _MaskedUnaryOperation(umath.log, 1.0,
                            _DomainGreater(0.0))
log2 = _MaskedUnaryOperation(umath.log2, 1.0,
                             _DomainGreater(0.0))
log10 = _MaskedUnaryOperation(umath.log10, 1.0,
                              _DomainGreater(0.0))
tan = _MaskedUnaryOperation(umath.tan, 0.0,
                            _DomainTan(1e-35))
arcsin = _MaskedUnaryOperation(umath.arcsin, 0.0,
                               _DomainCheckInterval(-1.0, 1.0))
arccos = _MaskedUnaryOperation(umath.arccos, 0.0,
                               _DomainCheckInterval(-1.0, 1.0))
arccosh = _MaskedUnaryOperation(umath.arccosh, 1.0,
                                _DomainGreaterEqual(1.0))
arctanh = _MaskedUnaryOperation(umath.arctanh, 0.0,
                                _DomainCheckInterval(-1.0 + 1e-15, 1.0 - 1e-15))

# Binary ufuncs
add = _MaskedBinaryOperation(umath.add)
subtract = _MaskedBinaryOperation(umath.subtract)
multiply = _MaskedBinaryOperation(umath.multiply, 1, 1)
arctan2 = _MaskedBinaryOperation(umath.arctan2, 0.0, 1.0)
equal = _MaskedBinaryOperation(umath.equal)
equal.reduce = None
not_equal = _MaskedBinaryOperation(umath.not_equal)
not_equal.reduce = None
less_equal = _MaskedBinaryOperation(umath.less_equal)
less_equal.reduce = None
greater_equal = _MaskedBinaryOperation(umath.greater_equal)
greater_equal.reduce = None
less = _MaskedBinaryOperation(umath.less)
less.reduce = None
greater = _MaskedBinaryOperation(umath.greater)
greater.reduce = None
logical_and = _MaskedBinaryOperation(umath.logical_and)
alltrue = _MaskedBinaryOperation(umath.logical_and, 1, 1).reduce
logical_or = _MaskedBinaryOperation(umath.logical_or)
sometrue = logical_or.reduce
logical_xor = _MaskedBinaryOperation(umath.logical_xor)
bitwise_and = _MaskedBinaryOperation(umath.bitwise_and)
bitwise_or = _MaskedBinaryOperation(umath.bitwise_or)
bitwise_xor = _MaskedBinaryOperation(umath.bitwise_xor)
hypot = _MaskedBinaryOperation(umath.hypot)

# Domained binary ufuncs
divide = _DomainedBinaryOperation(umath.divide, _DomainSafeDivide(), 0, 1)
true_divide = _DomainedBinaryOperation(umath.true_divide,
                                       _DomainSafeDivide(), 0, 1)
floor_divide = _DomainedBinaryOperation(umath.floor_divide,
                                        _DomainSafeDivide(), 0, 1)
remainder = _DomainedBinaryOperation(umath.remainder,
                                     _DomainSafeDivide(), 0, 1)
fmod = _DomainedBinaryOperation(umath.fmod, _DomainSafeDivide(), 0, 1)
mod = _DomainedBinaryOperation(umath.mod, _DomainSafeDivide(), 0, 1)


###############################################################################
#                        Mask creation functions                              #
###############################################################################


def _replace_dtype_fields_recursive(dtype, primitive_dtype):
    pass  # [NSGD] 函数体被裁剪


def _replace_dtype_fields(dtype, primitive_dtype):
    pass  # [NSGD] 函数体被裁剪


def make_mask_descr(ndtype):
    pass  # [NSGD] 函数体被裁剪


def getmask(a):
    pass  # [NSGD] 函数体被裁剪


get_mask = getmask


def getmaskarray(arr):
    pass  # [NSGD] 函数体被裁剪


def is_mask(m):
    pass  # [NSGD] 函数体被裁剪


def _shrink_mask(m):
    pass  # [NSGD] 函数体被裁剪


def make_mask(m, copy=False, shrink=True, dtype=MaskType):
    pass  # [NSGD] 函数体被裁剪


def make_mask_none(newshape, dtype=None):
    pass  # [NSGD] 函数体被裁剪


def _recursive_mask_or(m1, m2, newmask):
    pass  # [NSGD] 函数体被裁剪


def mask_or(m1, m2, copy=False, shrink=True):
    pass  # [NSGD] 函数体被裁剪


def flatten_mask(mask):
    pass  # [NSGD] 函数体被裁剪


def _check_mask_axis(mask, axis, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


###############################################################################
#                             Masking functions                               #
###############################################################################

def masked_where(condition, a, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_greater(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_greater_equal(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_less(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_less_equal(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_not_equal(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_equal(x, value, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_inside(x, v1, v2, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_outside(x, v1, v2, copy=True):
    pass  # [NSGD] 函数体被裁剪


def masked_object(x, value, copy=True, shrink=True):
    pass  # [NSGD] 函数体被裁剪


def masked_values(x, value, rtol=1e-5, atol=1e-8, copy=True, shrink=True):
    pass  # [NSGD] 函数体被裁剪


def masked_invalid(a, copy=True):
    pass  # [NSGD] 函数体被裁剪

###############################################################################
#                            Printing options                                 #
###############################################################################


class _MaskedPrintOption:
    pass  # [NSGD] 类体被裁剪

# if you single index into a masked location you get this object.
masked_print_option = _MaskedPrintOption('--')


def _recursive_printoption(result, mask, printopt):
    pass  # [NSGD] 函数体被裁剪

# For better or worse, these end in a newline
_legacy_print_templates = dict(
    long_std=textwrap.dedent("""\
        masked_%(name)s(data =
         %(data)s,
        %(nlen)s        mask =
         %(mask)s,
        %(nlen)s  fill_value = %(fill)s)
        """),
    long_flx=textwrap.dedent("""\
        masked_%(name)s(data =
         %(data)s,
        %(nlen)s        mask =
         %(mask)s,
        %(nlen)s  fill_value = %(fill)s,
        %(nlen)s       dtype = %(dtype)s)
        """),
    short_std=textwrap.dedent("""\
        masked_%(name)s(data = %(data)s,
        %(nlen)s        mask = %(mask)s,
        %(nlen)s  fill_value = %(fill)s)
        """),
    short_flx=textwrap.dedent("""\
        masked_%(name)s(data = %(data)s,
        %(nlen)s        mask = %(mask)s,
        %(nlen)s  fill_value = %(fill)s,
        %(nlen)s       dtype = %(dtype)s)
        """)
)

###############################################################################
#                          MaskedArray class                                  #
###############################################################################


def _recursive_filled(a, mask, fill_value):
    pass  # [NSGD] 函数体被裁剪


def flatten_structured_array(a):
    pass  # [NSGD] 函数体被裁剪


def _arraymethod(funcname, onmask=True):
    pass  # [NSGD] 函数体被裁剪


class MaskedIterator:
    pass  # [NSGD] 类体被裁剪


class MaskedArray(ndarray):
    pass  # [NSGD] 类体被裁剪


def _mareconstruct(subtype, baseclass, baseshape, basetype,):
    pass  # [NSGD] 函数体被裁剪


class mvoid(MaskedArray):
    pass  # [NSGD] 类体被裁剪


##############################################################################
#                                Shortcuts                                   #
##############################################################################


def isMaskedArray(x):
    pass  # [NSGD] 函数体被裁剪


isarray = isMaskedArray
isMA = isMaskedArray  # backward compatibility


class MaskedConstant(MaskedArray):
    pass  # [NSGD] 类体被裁剪


masked = masked_singleton = MaskedConstant()
masked_array = MaskedArray


def array(data, dtype=None, copy=False, order=None,
          mask=nomask, fill_value=None, keep_mask=True,
          hard_mask=False, shrink=True, subok=True, ndmin=0):
    pass  # [NSGD] 函数体被裁剪
array.__doc__ = masked_array.__doc__


def is_masked(x):
    pass  # [NSGD] 函数体被裁剪


##############################################################################
#                             Extrema functions                              #
##############################################################################


class _extrema_operation(_MaskedUFunc):
    pass  # [NSGD] 类体被裁剪

def min(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪
min.__doc__ = MaskedArray.min.__doc__

def max(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪
max.__doc__ = MaskedArray.max.__doc__


def ptp(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
    pass  # [NSGD] 函数体被裁剪
ptp.__doc__ = MaskedArray.ptp.__doc__


##############################################################################
#           Definition of functions from the corresponding methods           #
##############################################################################


class _frommethod:
    pass  # [NSGD] 类体被裁剪


all = _frommethod('all')
anomalies = anom = _frommethod('anom')
any = _frommethod('any')
compress = _frommethod('compress', reversed=True)
cumprod = _frommethod('cumprod')
cumsum = _frommethod('cumsum')
copy = _frommethod('copy')
diagonal = _frommethod('diagonal')
harden_mask = _frommethod('harden_mask')
ids = _frommethod('ids')
maximum = _extrema_operation(umath.maximum, greater, maximum_fill_value)
mean = _frommethod('mean')
minimum = _extrema_operation(umath.minimum, less, minimum_fill_value)
nonzero = _frommethod('nonzero')
prod = _frommethod('prod')
product = _frommethod('prod')
ravel = _frommethod('ravel')
repeat = _frommethod('repeat')
shrink_mask = _frommethod('shrink_mask')
soften_mask = _frommethod('soften_mask')
std = _frommethod('std')
sum = _frommethod('sum')
swapaxes = _frommethod('swapaxes')
#take = _frommethod('take')
trace = _frommethod('trace')
var = _frommethod('var')

count = _frommethod('count')

def take(a, indices, axis=None, out=None, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def power(a, b, third=None):
    pass  # [NSGD] 函数体被裁剪

argmin = _frommethod('argmin')
argmax = _frommethod('argmax')

def argsort(a, axis=np._NoValue, kind=None, order=None, endwith=True, fill_value=None):
    pass  # [NSGD] 函数体被裁剪
argsort.__doc__ = MaskedArray.argsort.__doc__

def sort(a, axis=-1, kind=None, order=None, endwith=True, fill_value=None):
    pass  # [NSGD] 函数体被裁剪


def compressed(x):
    pass  # [NSGD] 函数体被裁剪


def concatenate(arrays, axis=0):
    pass  # [NSGD] 函数体被裁剪


def diag(v, k=0):
    pass  # [NSGD] 函数体被裁剪


def left_shift(a, n):
    pass  # [NSGD] 函数体被裁剪


def right_shift(a, n):
    pass  # [NSGD] 函数体被裁剪


def put(a, indices, values, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def putmask(a, mask, values):
    pass  # [NSGD] 函数体被裁剪


def transpose(a, axes=None):
    pass  # [NSGD] 函数体被裁剪


def reshape(a, new_shape, order='C'):
    pass  # [NSGD] 函数体被裁剪


def resize(x, new_shape):
    pass  # [NSGD] 函数体被裁剪


def ndim(obj):
    pass  # [NSGD] 函数体被裁剪

ndim.__doc__ = np.ndim.__doc__


def shape(obj):
    pass  # [NSGD] 函数体被裁剪
shape.__doc__ = np.shape.__doc__


def size(obj, axis=None):
    pass  # [NSGD] 函数体被裁剪
size.__doc__ = np.size.__doc__


##############################################################################
#                            Extra functions                                 #
##############################################################################


def where(condition, x=_NoValue, y=_NoValue):
    pass  # [NSGD] 函数体被裁剪


def choose(indices, choices, out=None, mode='raise'):
    pass  # [NSGD] 函数体被裁剪


def round_(a, decimals=0, out=None):
    pass  # [NSGD] 函数体被裁剪
round = round_


# Needed by dot, so move here from extras.py. It will still be exported
# from extras.py for compatibility.
def mask_rowcols(a, axis=None):
    pass  # [NSGD] 函数体被裁剪


# Include masked dot here to avoid import problems in getting it from
# extras.py. Note that it is not included in __all__, but rather exported
# from extras in order to avoid backward compatibility problems.
def dot(a, b, strict=False, out=None):
    pass  # [NSGD] 函数体被裁剪


def inner(a, b):
    pass  # [NSGD] 函数体被裁剪
inner.__doc__ = doc_note(np.inner.__doc__,
                         "Masked values are replaced by 0.")
innerproduct = inner


def outer(a, b):
    pass  # [NSGD] 函数体被裁剪
outer.__doc__ = doc_note(np.outer.__doc__,
                         "Masked values are replaced by 0.")
outerproduct = outer


def _convolve_or_correlate(f, a, v, mode, propagate_mask):
    pass  # [NSGD] 函数体被裁剪


def correlate(a, v, mode='valid', propagate_mask=True):
    pass  # [NSGD] 函数体被裁剪


def convolve(a, v, mode='full', propagate_mask=True):
    pass  # [NSGD] 函数体被裁剪


def allequal(a, b, fill_value=True):
    pass  # [NSGD] 函数体被裁剪


def allclose(a, b, masked_equal=True, rtol=1e-5, atol=1e-8):
    pass  # [NSGD] 函数体被裁剪


def asarray(a, dtype=None, order=None):
    pass  # [NSGD] 函数体被裁剪


def asanyarray(a, dtype=None):
    pass  # [NSGD] 函数体被裁剪


##############################################################################
#                               Pickling                                     #
##############################################################################


def fromfile(file, dtype=float, count=-1, sep=''):
    pass  # [NSGD] 函数体被裁剪


def fromflex(fxarray):
    pass  # [NSGD] 函数体被裁剪


class _convert2ma:
    pass  # [NSGD] 类体被裁剪


arange = _convert2ma(
    'arange',
    params=dict(fill_value=None, hardmask=False),
    np_ret='arange : ndarray',
    np_ma_ret='arange : MaskedArray',
)
clip = _convert2ma(
    'clip',
    params=dict(fill_value=None, hardmask=False),
    np_ret='clipped_array : ndarray',
    np_ma_ret='clipped_array : MaskedArray',
)
diff = _convert2ma(
    'diff',
    params=dict(fill_value=None, hardmask=False),
    np_ret='diff : ndarray',
    np_ma_ret='diff : MaskedArray',
)
empty = _convert2ma(
    'empty',
    params=dict(fill_value=None, hardmask=False),
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
empty_like = _convert2ma(
    'empty_like',
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
frombuffer = _convert2ma(
    'frombuffer',
    np_ret='out : ndarray',
    np_ma_ret='out: MaskedArray',
)
fromfunction = _convert2ma(
   'fromfunction',
   np_ret='fromfunction : any',
   np_ma_ret='fromfunction: MaskedArray',
)
identity = _convert2ma(
    'identity',
    params=dict(fill_value=None, hardmask=False),
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
indices = _convert2ma(
    'indices',
    params=dict(fill_value=None, hardmask=False),
    np_ret='grid : one ndarray or tuple of ndarrays',
    np_ma_ret='grid : one MaskedArray or tuple of MaskedArrays',
)
ones = _convert2ma(
    'ones',
    params=dict(fill_value=None, hardmask=False),
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
ones_like = _convert2ma(
    'ones_like',
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
squeeze = _convert2ma(
    'squeeze',
    params=dict(fill_value=None, hardmask=False),
    np_ret='squeezed : ndarray',
    np_ma_ret='squeezed : MaskedArray',
)
zeros = _convert2ma(
    'zeros',
    params=dict(fill_value=None, hardmask=False),
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)
zeros_like = _convert2ma(
    'zeros_like',
    np_ret='out : ndarray',
    np_ma_ret='out : MaskedArray',
)


def append(a, b, axis=None):
    pass  # [NSGD] 函数体被裁剪
