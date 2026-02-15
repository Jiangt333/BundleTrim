__all__ = ['array2string', 'array_str', 'array_repr', 'set_string_function', 'set_printoptions', 'get_printoptions', 'printoptions', 'format_float_positional', 'format_float_scientific']
__docformat__ = 'restructuredtext'
import functools
import numbers
import sys
try:
    from _thread import get_ident
except ImportError:
import numpy as np
from . import numerictypes as _nt
from .umath import absolute, isinf, isfinite, isnat
from . import multiarray
from .multiarray import array, dragon4_positional, dragon4_scientific, datetime_as_string, datetime_data, ndarray, set_legacy_print_mode
from .fromnumeric import any
from .numeric import concatenate, asarray, errstate
from .numerictypes import int_, float_, complex_, bool_, flexible
from .overrides import array_function_dispatch, set_module
import operator
import warnings
import contextlib
_format_options = {'edgeitems': 3, 'threshold': 1000, 'floatmode': 'maxprec', 'precision': 8, 'suppress': False, 'linewidth': 75, 'nanstr': 'nan', 'infstr': 'inf', 'sign': '-', 'formatter': None, 'legacy': sys.maxsize}

def _make_options_dict(precision=None, threshold=None, edgeitems=None, linewidth=None, suppress=None, nanstr=None, infstr=None, sign=None, formatter=None, floatmode=None, legacy=None):
    return options

@set_module('numpy')
def set_printoptions(precision=None, threshold=None, edgeitems=None, linewidth=None, suppress=None, nanstr=None, infstr=None, formatter=None, sign=None, floatmode=None, *, legacy=None):
    _format_options.update(opt)

@set_module('numpy')
def get_printoptions():
    return opts

def _get_legacy_print_mode():
    return _format_options['legacy']

@set_module('numpy')
@contextlib.contextmanager
def printoptions(*args, **kwargs):
    pass

def _leading_trailing(a, edgeitems, index=()):
    pass

def _object_format(o):
    return fmt.format(o)

def repr_format(x):
    return repr(x)

def str_format(x):
    return str(x)

def _get_formatdict(data, *, precision, floatmode, suppress, sign, legacy, formatter, **kwargs):

    def indirect(x):
        pass
    return formatdict

def _get_format_function(data, **options):
    pass

def _recursive_guard(fillvalue='...'):

    def decorating_function(f):
        repr_running = set()

        @functools.wraps(f)
        def wrapper(self, *args, **kwargs):
            key = (id(self), get_ident())
            if key in repr_running:
                return fillvalue
            repr_running.add(key)
            try:
                return f(self, *args, **kwargs)
            finally:
                repr_running.discard(key)
        return wrapper
    return decorating_function

@_recursive_guard()
def _array2string(a, options, separator=' ', prefix=''):
    next_line_prefix += ' ' * len(prefix)
    return lst

def _array2string_dispatcher(a, max_line_width=None, precision=None, suppress_small=None, separator=None, prefix=None, style=None, formatter=None, threshold=None, edgeitems=None, sign=None, floatmode=None, suffix=None, *, legacy=None):
    return (a,)

@array_function_dispatch(_array2string_dispatcher, module='numpy')
def array2string(a, max_line_width=None, precision=None, suppress_small=None, separator=' ', prefix='', style=np._NoValue, formatter=None, threshold=None, edgeitems=None, sign=None, floatmode=None, suffix='', *, legacy=None):
    options.update(overrides)
    return _array2string(a, options, separator, prefix)

def _extendLine(s, line, word, line_width, next_line_prefix, legacy):
    line += word
    return (s, line)

def _extendLine_pretty(s, line, word, line_width, next_line_prefix, legacy):
    for word in words[1:]:
        s += line.rstrip() + '\n'
    line += suffix_length * ' '
    return (s, line)

def _formatArray(a, format_function, line_width, next_line_prefix, separator, edge_items, summary_insert, legacy):

    def recurser(index, hanging_indent, curr_width):
        pass

def _none_or_positive_arg(x, name):
    return x

class FloatingFormat:

    def __init__(self, data, precision, floatmode, suppress_small, sign=False, *, legacy=None):
        self.fillFormat(data)

    def fillFormat(self, data):

    def __call__(self, x):

@set_module('numpy')
def format_float_scientific(x, precision=None, unique=True, trim='k', sign=False, pad_left=None, exp_digits=None, min_digits=None):
    return dragon4_scientific(x, precision=precision, unique=unique, trim=trim, sign=sign, pad_left=pad_left, exp_digits=exp_digits, min_digits=min_digits)

@set_module('numpy')
def format_float_positional(x, precision=None, unique=True, fractional=True, trim='k', sign=False, pad_left=None, pad_right=None, min_digits=None):
    return dragon4_positional(x, precision=precision, unique=unique, fractional=fractional, trim=trim, sign=sign, pad_left=pad_left, pad_right=pad_right, min_digits=min_digits)

class IntegerFormat:

    def __init__(self, data):

    def __call__(self, x):
        return self.format % x

class BoolFormat:

    def __init__(self, data, **kwargs):

    def __call__(self, x):
        return self.truestr if x else 'False'

class ComplexFloatingFormat:

    def __init__(self, x, precision, floatmode, suppress_small, sign=False, *, legacy=None):

    def __call__(self, x):
        return r + i

class _TimelikeFormat:

    def __init__(self, data):

    def _format_non_nat(self, x):
        raise NotImplementedError

    def __call__(self, x):

class DatetimeFormat(_TimelikeFormat):

    def __init__(self, x, unit=None, timezone=None, casting='same_kind', legacy=False):
        super().__init__(x)

    def __call__(self, x):
        return super().__call__(x)

    def _format_non_nat(self, x):
        return "'%s'" % datetime_as_string(x, unit=self.unit, timezone=self.timezone, casting=self.casting)

class TimedeltaFormat(_TimelikeFormat):

    def _format_non_nat(self, x):
        return str(x.astype('i8'))

class SubArrayFormat:

    def __init__(self, format_function):

    def __call__(self, arr):
        return '[' + ', '.join((self.__call__(a) for a in arr)) + ']'

class StructuredVoidFormat:

    def __init__(self, format_functions):

    @classmethod
    def from_data(cls, data, **options):
        for field_name in data.dtype.names:
            format_functions.append(format_function)
        return cls(format_functions)

    def __call__(self, x):

def _void_scalar_repr(x):
    return StructuredVoidFormat.from_data(array(x), **_format_options)(x)
_typelessdata = [int_, float_, complex_, bool_]

def dtype_is_implied(dtype):
    return dtype.type in _typelessdata

def dtype_short_repr(dtype):
    return typename

def _array_repr_implementation(arr, max_line_width=None, precision=None, suppress_small=None, array2string=array2string):
    return arr_str + spacer + dtype_str

def _array_repr_dispatcher(arr, max_line_width=None, precision=None, suppress_small=None):
    return (arr,)

@array_function_dispatch(_array_repr_dispatcher, module='numpy')
def array_repr(arr, max_line_width=None, precision=None, suppress_small=None):
    return _array_repr_implementation(arr, max_line_width, precision, suppress_small)

@_recursive_guard()
def _guarded_repr_or_str(v):
    if isinstance(v, bytes):
        return repr(v)
    return str(v)

def _array_str_implementation(a, max_line_width=None, precision=None, suppress_small=None, array2string=array2string):
    if _format_options['legacy'] <= 113 and a.shape == () and (not a.dtype.names):
        return str(a.item())
    if a.shape == ():
        return _guarded_repr_or_str(np.ndarray.__getitem__(a, ()))
    return array2string(a, max_line_width, precision, suppress_small, ' ', '')

def _array_str_dispatcher(a, max_line_width=None, precision=None, suppress_small=None):
    return (a,)

@array_function_dispatch(_array_str_dispatcher, module='numpy')
def array_str(a, max_line_width=None, precision=None, suppress_small=None):
    return _array_str_implementation(a, max_line_width, precision, suppress_small)
_array2string_impl = getattr(array2string, '__wrapped__', array2string)
_default_array_str = functools.partial(_array_str_implementation, array2string=_array2string_impl)
_default_array_repr = functools.partial(_array_repr_implementation, array2string=_array2string_impl)

def set_string_function(f, repr=True):
    pass