import builtins
import inspect
import operator
import warnings
import textwrap
import re
from functools import reduce
import numpy as np
import numpy.core.umath as umath
import numpy.core.numerictypes as ntypes
from numpy.core import multiarray as mu
from numpy import ndarray, iscomplexobj, _NoValue
from numpy import array as narray
from numpy.lib.function_base import angle
from numpy.compat import getargspec, formatargspec
from numpy import expand_dims
from numpy.core.numeric import normalize_axis_tuple
__all__ = ['MAError', 'MaskError', 'MaskType', 'MaskedArray', 'abs', 'absolute', 'add', 'all', 'allclose', 'allequal', 'alltrue', 'amax', 'amin', 'angle', 'anom', 'anomalies', 'any', 'append', 'arange', 'arccos', 'arccosh', 'arcsin', 'arcsinh', 'arctan', 'arctan2', 'arctanh', 'argmax', 'argmin', 'argsort', 'around', 'array', 'asanyarray', 'asarray', 'bitwise_and', 'bitwise_or', 'bitwise_xor', 'bool_', 'ceil', 'choose', 'clip', 'common_fill_value', 'compress', 'compressed', 'concatenate', 'conjugate', 'convolve', 'copy', 'correlate', 'cos', 'cosh', 'count', 'cumprod', 'cumsum', 'default_fill_value', 'diag', 'diagonal', 'diff', 'divide', 'empty', 'empty_like', 'equal', 'exp', 'expand_dims', 'fabs', 'filled', 'fix_invalid', 'flatten_mask', 'flatten_structured_array', 'floor', 'floor_divide', 'fmod', 'frombuffer', 'fromflex', 'fromfunction', 'getdata', 'getmask', 'getmaskarray', 'greater', 'greater_equal', 'harden_mask', 'hypot', 'identity', 'ids', 'indices', 'inner', 'innerproduct', 'isMA', 'isMaskedArray', 'is_mask', 'is_masked', 'isarray', 'left_shift', 'less', 'less_equal', 'log', 'log10', 'log2', 'logical_and', 'logical_not', 'logical_or', 'logical_xor', 'make_mask', 'make_mask_descr', 'make_mask_none', 'mask_or', 'masked', 'masked_array', 'masked_equal', 'masked_greater', 'masked_greater_equal', 'masked_inside', 'masked_invalid', 'masked_less', 'masked_less_equal', 'masked_not_equal', 'masked_object', 'masked_outside', 'masked_print_option', 'masked_singleton', 'masked_values', 'masked_where', 'max', 'maximum', 'maximum_fill_value', 'mean', 'min', 'minimum', 'minimum_fill_value', 'mod', 'multiply', 'mvoid', 'ndim', 'negative', 'nomask', 'nonzero', 'not_equal', 'ones', 'ones_like', 'outer', 'outerproduct', 'power', 'prod', 'product', 'ptp', 'put', 'putmask', 'ravel', 'remainder', 'repeat', 'reshape', 'resize', 'right_shift', 'round', 'round_', 'set_fill_value', 'shape', 'sin', 'sinh', 'size', 'soften_mask', 'sometrue', 'sort', 'sqrt', 'squeeze', 'std', 'subtract', 'sum', 'swapaxes', 'take', 'tan', 'tanh', 'trace', 'transpose', 'true_divide', 'var', 'where', 'zeros', 'zeros_like']
MaskType = np.bool_
nomask = MaskType(0)

class MaskedArrayFutureWarning(FutureWarning):
    pass

def _deprecate_argsort_axis(arr):
    pass

def doc_note(initialdoc, note):
    if initialdoc is None:
        return
    if note is None:
        return initialdoc
    notesplit = re.split('\\n\\s*?Notes\\n\\s*?-----', inspect.cleandoc(initialdoc))
    notedoc = '\n\nNotes\n-----\n%s\n' % inspect.cleandoc(note)
    return ''.join(notesplit[:1] + [notedoc] + notesplit[1:])

def get_object_signature(obj):
    try:
        sig = formatargspec(*getargspec(obj))
    except TypeError:
        sig = ''
    return sig

class MAError(Exception):
    pass

class MaskError(MAError):
    pass
default_filler = {'b': True, 'c': 1e+20 + 0j, 'f': 1e+20, 'i': 999999, 'O': '?', 'S': b'N/A', 'u': 999999, 'V': b'???', 'U': 'N/A'}
for v in ['Y', 'M', 'W', 'D', 'h', 'm', 's', 'ms', 'us', 'ns', 'ps', 'fs', 'as']:
    default_filler['M8[' + v + ']'] = np.datetime64('NaT', v)
    default_filler['m8[' + v + ']'] = np.timedelta64('NaT', v)
float_types_list = [np.half, np.single, np.double, np.longdouble, np.csingle, np.cdouble, np.clongdouble]
max_filler = ntypes._minvals
max_filler.update([(k, -np.inf) for k in float_types_list[:4]])
max_filler.update([(k, complex(-np.inf, -np.inf)) for k in float_types_list[-3:]])
min_filler = ntypes._maxvals
min_filler.update([(k, +np.inf) for k in float_types_list[:4]])
min_filler.update([(k, complex(+np.inf, +np.inf)) for k in float_types_list[-3:]])
del float_types_list

def _recursive_fill_value(dtype, f):
    pass

def _get_dtype_of(obj):
    pass

def default_fill_value(obj):

    def _scalar_fill_value(dtype):
        pass
    return _recursive_fill_value(dtype, _scalar_fill_value)

def _extremum_fill_value(obj, extremum, extremum_name):

    def _scalar_fill_value(dtype):
        pass
    return _recursive_fill_value(dtype, _scalar_fill_value)

def minimum_fill_value(obj):
    return _extremum_fill_value(obj, min_filler, 'minimum')

def maximum_fill_value(obj):
    return _extremum_fill_value(obj, max_filler, 'maximum')

def _recursive_set_fill_value(fillvalue, dt):
    for (fval, name) in zip(fillvalue, dt.names):
    return tuple(output_value)

def _check_fill_value(fill_value, ndtype):
    return np.array(fill_value)

def set_fill_value(a, fill_value):
    return

def get_fill_value(a):
    return result

def common_fill_value(a, b):
    return None

def filled(a, fill_value=None):
    pass

def get_masked_subclass(*arrays):
    return rcls

def getdata(a, subok=True):
    return data

def fix_invalid(a, mask=nomask, copy=True, fill_value=None):
    a._mask |= invalid
    return a

def is_string_or_list_of_strings(val):
    return isinstance(val, str) or (isinstance(val, list) and val and builtins.all((isinstance(s, str) for s in val)))
ufunc_domain = {}
ufunc_fills = {}

class _DomainCheckInterval:

    def __init__(self, a, b):
        if a > b:
        self.a = a
        self.b = b

    def __call__(self, x):
        with np.errstate(invalid='ignore'):
            return umath.logical_or(umath.greater(x, self.b), umath.less(x, self.a))

class _DomainTan:

    def __init__(self, eps):
        self.eps = eps

    def __call__(self, x):
        with np.errstate(invalid='ignore'):
            return umath.less(umath.absolute(umath.cos(x)), self.eps)

class _DomainSafeDivide:

    def __init__(self, tolerance=None):
        self.tolerance = tolerance

    def __call__(self, a, b):
        with np.errstate(invalid='ignore'):
            return umath.absolute(a) * self.tolerance >= umath.absolute(b)

class _DomainGreater:

    def __init__(self, critical_value):
        self.critical_value = critical_value

    def __call__(self, x):
        with np.errstate(invalid='ignore'):
            return umath.less_equal(x, self.critical_value)

class _DomainGreaterEqual:

    def __init__(self, critical_value):
        self.critical_value = critical_value

    def __call__(self, x):
        with np.errstate(invalid='ignore'):
            return umath.less(x, self.critical_value)

class _MaskedUFunc:

    def __init__(self, ufunc):
        self.f = ufunc
        self.__doc__ = ufunc.__doc__
        self.__name__ = ufunc.__name__

    def __str__(self):
        return f'Masked version of {self.f}'

class _MaskedUnaryOperation(_MaskedUFunc):

    def __init__(self, mufunc, fill=0, domain=None):
        super().__init__(mufunc)
        self.fill = fill
        self.domain = domain
        ufunc_domain[mufunc] = domain
        ufunc_fills[mufunc] = fill

    def __call__(self, a, *args, **kwargs):
        masked_result._update_from(a)
        return masked_result

class _MaskedBinaryOperation(_MaskedUFunc):

    def __init__(self, mbfunc, fillx=0, filly=0):
        super().__init__(mbfunc)
        self.fillx = fillx
        self.filly = filly
        ufunc_domain[mbfunc] = None
        ufunc_fills[mbfunc] = (fillx, filly)

    def __call__(self, a, b, *args, **kwargs):
        with np.errstate():
            np.seterr(divide='ignore', invalid='ignore')
        return masked_result

    def reduce(self, target, axis=0, dtype=None):
        return masked_tr

    def outer(self, a, b):
        return masked_d

    def accumulate(self, target, axis=0):
        return masked_result

class _DomainedBinaryOperation(_MaskedUFunc):

    def __init__(self, dbfunc, domain, fillx=0, filly=0):
        super().__init__(dbfunc)
        self.domain = domain
        self.fillx = fillx
        self.filly = filly
        ufunc_domain[dbfunc] = domain
        ufunc_fills[dbfunc] = (fillx, filly)

    def __call__(self, a, b, *args, **kwargs):
        with np.errstate(divide='ignore', invalid='ignore'):
        m |= getmask(a)
        m |= getmask(b)
        return masked_result
abs = absolute = _MaskedUnaryOperation(umath.absolute)
angle = _MaskedUnaryOperation(angle)
sqrt = _MaskedUnaryOperation(umath.sqrt, 0.0, _DomainGreaterEqual(0.0))
add = _MaskedBinaryOperation(umath.add)
subtract = _MaskedBinaryOperation(umath.subtract)
multiply = _MaskedBinaryOperation(umath.multiply, 1, 1)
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
logical_or = _MaskedBinaryOperation(umath.logical_or)
divide = _DomainedBinaryOperation(umath.divide, _DomainSafeDivide(), 0, 1)
true_divide = _DomainedBinaryOperation(umath.true_divide, _DomainSafeDivide(), 0, 1)
floor_divide = _DomainedBinaryOperation(umath.floor_divide, _DomainSafeDivide(), 0, 1)

def _replace_dtype_fields_recursive(dtype, primitive_dtype):
    _recurse = _replace_dtype_fields_recursive
    if dtype.names is not None:
        for name in dtype.names:
            descr.append((name, _recurse(field[0], primitive_dtype)))
    elif dtype.subdtype:
    else:
        new_dtype = primitive_dtype
    if new_dtype == dtype:
    return new_dtype

def _replace_dtype_fields(dtype, primitive_dtype):
    dtype = np.dtype(dtype)
    primitive_dtype = np.dtype(primitive_dtype)
    return _replace_dtype_fields_recursive(dtype, primitive_dtype)

def make_mask_descr(ndtype):
    return _replace_dtype_fields(ndtype, MaskType)

def getmask(a):
    return getattr(a, '_mask', nomask)

def getmaskarray(arr):
    return mask

def is_mask(m):
    pass

def _shrink_mask(m):
    pass

def make_mask(m, copy=False, shrink=True, dtype=MaskType):
    return result

def make_mask_none(newshape, dtype=None):
    return result

def _recursive_mask_or(m1, m2, newmask):
    for name in names:

def mask_or(m1, m2, copy=False, shrink=True):
    return make_mask(umath.logical_or(m1, m2), copy=copy, shrink=shrink)

def flatten_mask(mask):

    def _flatmask(mask):
        pass

    def _flatsequence(sequence):
        pass
    return np.array([_ for _ in flattened], dtype=bool)

def _check_mask_axis(mask, axis, keepdims=np._NoValue):
    return nomask

def masked_where(condition, a, copy=True):
    return result

def masked_greater(x, value, copy=True):
    return masked_where(greater(x, value), x, copy=copy)

def masked_greater_equal(x, value, copy=True):
    return masked_where(greater_equal(x, value), x, copy=copy)

def masked_less(x, value, copy=True):
    return masked_where(less(x, value), x, copy=copy)

def masked_less_equal(x, value, copy=True):
    return masked_where(less_equal(x, value), x, copy=copy)

def masked_not_equal(x, value, copy=True):
    return masked_where(not_equal(x, value), x, copy=copy)

def masked_equal(x, value, copy=True):
    return output

def masked_inside(x, v1, v2, copy=True):
    return masked_where(condition, x, copy=copy)

def masked_outside(x, v1, v2, copy=True):
    return masked_where(condition, x, copy=copy)

def masked_object(x, value, copy=True, shrink=True):
    return masked_array(x, mask=mask, copy=copy, fill_value=value)

def masked_values(x, value, rtol=1e-05, atol=1e-08, copy=True, shrink=True):
    return ret

def masked_invalid(a, copy=True):
    return res

class _MaskedPrintOption:

    def __init__(self, display):
        self._display = display
        self._enabled = True

    def display(self):
        return self._display

    def set_display(self, s):
        pass

    def enabled(self):
        return self._enabled

    def enable(self, shrink=1):
        pass

    def __str__(self):
        return str(self._display)
    __repr__ = __str__
masked_print_option = _MaskedPrintOption('--')

def _recursive_printoption(result, mask, printopt):
    return
_legacy_print_templates = dict(long_std=textwrap.dedent('        masked_%(name)s(data =\n         %(data)s,\n        %(nlen)s        mask =\n         %(mask)s,\n        %(nlen)s  fill_value = %(fill)s)\n        '), long_flx=textwrap.dedent('        masked_%(name)s(data =\n         %(data)s,\n        %(nlen)s        mask =\n         %(mask)s,\n        %(nlen)s  fill_value = %(fill)s,\n        %(nlen)s       dtype = %(dtype)s)\n        '), short_std=textwrap.dedent('        masked_%(name)s(data = %(data)s,\n        %(nlen)s        mask = %(mask)s,\n        %(nlen)s  fill_value = %(fill)s)\n        '), short_flx=textwrap.dedent('        masked_%(name)s(data = %(data)s,\n        %(nlen)s        mask = %(mask)s,\n        %(nlen)s  fill_value = %(fill)s,\n        %(nlen)s       dtype = %(dtype)s)\n        '))

def _recursive_filled(a, mask, fill_value):
    for name in names:

def flatten_structured_array(a):

    def flatten_sequence(iterable):
        pass
    return out

def _arraymethod(funcname, onmask=True):

    def wrapped_method(self, *args, **params):
        result._update_from(self)
        return result
    methdoc = getattr(ndarray, funcname, None) or getattr(np, funcname, None)
    if methdoc is not None:
        wrapped_method.__doc__ = methdoc.__doc__
    wrapped_method.__name__ = funcname
    return wrapped_method

class MaskedIterator:

    def __init__(self, ma):

    def __iter__(self):
        return self

    def __getitem__(self, indx):
        return result

    def __setitem__(self, index, value):

    def __next__(self):
        return d

class MaskedArray(ndarray):
    __array_priority__ = 15
    _baseclass = ndarray

    def __new__(cls, data=None, mask=nomask, dtype=None, copy=False, subok=True, ndmin=0, fill_value=None, keep_mask=True, hard_mask=None, shrink=True, order=None):
        _data = np.array(data, dtype=dtype, copy=copy, order=order, subok=True, ndmin=ndmin)
        _baseclass = getattr(data, '_baseclass', type(_data))
        if isinstance(data, MaskedArray) and data.shape != _data.shape:
        if isinstance(data, cls) and subok and (not isinstance(data, MaskedConstant)):
        else:
            _data = ndarray.view(_data, cls)
        if hasattr(data, '_mask') and (not isinstance(data, ndarray)):
        mdtype = make_mask_descr(_data.dtype)
        if mask is nomask:
        else:
            if mask is True and mdtype == MaskType:
            elif mask is False and mdtype == MaskType:
            else:
                try:
                    mask = np.array(mask, copy=copy, dtype=mdtype)
                except TypeError:
            if mask.shape != _data.shape:
            if _data._mask is nomask:
                _data._mask = mask
                _data._sharedmask = not copy
        if fill_value is None:
            fill_value = getattr(data, '_fill_value', None)
        if fill_value is not None:
        if hard_mask is None:
            _data._hardmask = getattr(data, '_hardmask', False)
        _data._baseclass = _baseclass
        return _data

    def _update_from(self, obj):
        if isinstance(obj, ndarray):
            _baseclass = type(obj)
        _optinfo = {}
        _optinfo.update(getattr(obj, '_optinfo', {}))
        _optinfo.update(getattr(obj, '_basedict', {}))
        if not isinstance(obj, MaskedArray):
            _optinfo.update(getattr(obj, '__dict__', {}))
        _dict = dict(_fill_value=getattr(obj, '_fill_value', None), _hardmask=getattr(obj, '_hardmask', False), _sharedmask=getattr(obj, '_sharedmask', False), _isfield=getattr(obj, '_isfield', False), _baseclass=getattr(obj, '_baseclass', _baseclass), _optinfo=_optinfo, _basedict=_optinfo)
        self.__dict__.update(_dict)
        self.__dict__.update(_optinfo)
        return

    def __array_finalize__(self, obj):
        self._update_from(obj)
        if isinstance(obj, ndarray):
            if obj.dtype.names is not None:
            else:
                _mask = getmask(obj)
            if _mask is not nomask and obj.__array_interface__['data'][0] != self.__array_interface__['data'][0]:
            else:
                _mask = _mask.view()
        self._mask = _mask
        if self._mask is not nomask:
            try:
                self._mask.shape = self.shape
            except ValueError:
            except (TypeError, AttributeError):
                pass
        if self._fill_value is not None:
        elif self.dtype.names is not None:

    def __array_wrap__(self, obj, context=None):
        return result

    def view(self, dtype=None, type=None, fill_value=None):
        if dtype is None:
        elif type is None:
            try:
                if issubclass(dtype, ndarray):
                    output = ndarray.view(self, dtype)
                    dtype = None
            except TypeError:
        if getmask(output) is not nomask:
            output._mask = output._mask.view()
        if getattr(output, '_fill_value', None) is not None:
        return output

    def __getitem__(self, indx):

        def _is_scalar(m):
            pass

        def _scalar_heuristic(arr, elem):
            pass
        return dout

    @np.errstate(over='ignore', invalid='ignore')
    def __setitem__(self, indx, value):
        return

    @property
    def dtype(self):
        return super().dtype

    @dtype.setter
    def dtype(self, dtype):
        super(MaskedArray, type(self)).dtype.__set__(self, dtype)

    @property
    def shape(self):
        return super().shape

    @shape.setter
    def shape(self, shape):
        super(MaskedArray, type(self)).shape.__set__(self, shape)

    def __setmask__(self, mask, copy=False):
        return

    @property
    def mask(self):
        return self._mask.view()

    @mask.setter
    def mask(self, value):
        self.__setmask__(value)

    @property
    def recordmask(self):
        return np.all(flatten_structured_array(_mask), axis=-1)

    @recordmask.setter
    def recordmask(self, mask):
        raise NotImplementedError('Coming soon: setting the mask per records!')

    def harden_mask(self):
        return self

    def soften_mask(self):
        return self

    @property
    def hardmask(self):
        return self._hardmask

    def unshare_mask(self):
        return self

    @property
    def sharedmask(self):
        return self._sharedmask

    def shrink_mask(self):
        return self

    @property
    def baseclass(self):
        return self._baseclass

    def _get_data(self):
        return ndarray.view(self, self._baseclass)
    _data = property(fget=_get_data)
    data = property(fget=_get_data)

    @property
    def flat(self):
        return MaskedIterator(self)

    @flat.setter
    def flat(self, value):

    @property
    def fill_value(self):
        return self._fill_value

    @fill_value.setter
    def fill_value(self, value=None):
    get_fill_value = fill_value.fget

    def filled(self, fill_value=None):
        return result

    def compressed(self):
        return data

    def compress(self, condition, axis=None, out=None):
        _new._update_from(self)
        return _new

    def _insert_masked_print(self):
        return res

    def __str__(self):
        return str(self._insert_masked_print())

    def __repr__(self):
        return prefix + result + ')'

    def _delegate_binop(self, other):

    def _comparison(self, other, compare):
        check._update_from(self)
        return check

    def __eq__(self, other):
        return self._comparison(other, operator.eq)

    def __ne__(self, other):
        return self._comparison(other, operator.ne)

    def __le__(self, other):
        return self._comparison(other, operator.le)

    def __lt__(self, other):
        return self._comparison(other, operator.lt)

    def __ge__(self, other):
        return self._comparison(other, operator.ge)

    def __gt__(self, other):
        return self._comparison(other, operator.gt)

    def __add__(self, other):
        return add(self, other)

    def __radd__(self, other):
        return add(other, self)

    def __sub__(self, other):
        return subtract(self, other)

    def __rsub__(self, other):
        return subtract(other, self)

    def __mul__(self, other):
        return multiply(self, other)

    def __rmul__(self, other):
        return multiply(other, self)

    def __div__(self, other):
        return divide(self, other)

    def __truediv__(self, other):
        return true_divide(self, other)

    def __rtruediv__(self, other):
        return true_divide(other, self)

    def __floordiv__(self, other):
        return floor_divide(self, other)

    def __rfloordiv__(self, other):
        return floor_divide(other, self)

    def __pow__(self, other):
        return power(self, other)

    def __rpow__(self, other):
        return power(other, self)

    def __iadd__(self, other):
        self._data.__iadd__(other_data)
        return self

    def __isub__(self, other):
        self._data.__isub__(other_data)
        return self

    def __imul__(self, other):
        self._data.__imul__(other_data)
        return self

    def __idiv__(self, other):
        self._mask |= new_mask
        self._data.__idiv__(other_data)
        return self

    def __ifloordiv__(self, other):
        self._mask |= new_mask
        self._data.__ifloordiv__(other_data)
        return self

    def __itruediv__(self, other):
        self._mask |= new_mask
        self._data.__itruediv__(other_data)
        return self

    def __ipow__(self, other):
        with np.errstate(divide='ignore', invalid='ignore'):
            self._data.__ipow__(other_data)
        return self

    def __float__(self):
        return float(self.item())

    def __int__(self):
        return int(self.item())

    @property
    def imag(self):
        result.__setmask__(self._mask)
        return result

    @property
    def real(self):
        result.__setmask__(self._mask)
        return result

    def count(self, axis=None, keepdims=np._NoValue):
        return (~m).sum(axis=axis, dtype=np.intp, **kwargs)

    def ravel(self, order='C'):
        r._update_from(self)
        return r

    def reshape(self, *s, **kwargs):
        kwargs.update(order=kwargs.get('order', 'C'))
        result._update_from(self)
        return result

    def resize(self, newshape, refcheck=True, order=False):
        raise ValueError(errmsg)

    def put(self, indices, values, mode='raise'):
        self._data.put(indices, values, mode=mode)
        return

    def ids(self):
        return (self.ctypes.data, self._mask.ctypes.data)

    def iscontiguous(self):
        return self.flags['CONTIGUOUS']

    def all(self, axis=None, out=None, keepdims=np._NoValue):
        self.filled(True).all(axis=axis, out=out, **kwargs)
        return out

    def any(self, axis=None, out=None, keepdims=np._NoValue):
        self.filled(False).any(axis=axis, out=out, **kwargs)
        return out

    def nonzero(self):
        return narray(self.filled(0), copy=False).nonzero()

    def trace(self, offset=0, axis1=0, axis2=1, dtype=None, out=None):
        pass
    trace.__doc__ = ndarray.trace.__doc__

    def dot(self, b, out=None, strict=False):
        return dot(self, b, out=out, strict=strict)

    def sum(self, axis=None, dtype=None, out=None, keepdims=np._NoValue):
        return out

    def cumsum(self, axis=None, dtype=None, out=None):
        result.__setmask__(self._mask)
        return result

    def prod(self, axis=None, dtype=None, out=None, keepdims=np._NoValue):
        return out

    def cumprod(self, axis=None, dtype=None, out=None):
        result.__setmask__(self._mask)
        return result

    def mean(self, axis=None, dtype=None, out=None, keepdims=np._NoValue):
        return result

    def anom(self, axis=None, dtype=None):
        pass

    def var(self, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue):
        return dvar
    var.__doc__ = np.var.__doc__

    def std(self, axis=None, dtype=None, out=None, ddof=0, keepdims=np._NoValue):
        return dvar

    def round(self, decimals=0, out=None):
        return out

    def argsort(self, axis=np._NoValue, kind=None, order=None, endwith=True, fill_value=None):
        return filled.argsort(axis=axis, kind=kind, order=order)

    def argmin(self, axis=None, fill_value=None, out=None, *, keepdims=np._NoValue):
        return d.argmin(axis, out=out, keepdims=keepdims)

    def argmax(self, axis=None, fill_value=None, out=None, *, keepdims=np._NoValue):
        return d.argmax(axis, out=out, keepdims=keepdims)

    def sort(self, axis=-1, kind=None, order=None, endwith=True, fill_value=None):
        pass

    def min(self, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
        return out

    def max(self, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
        return out

    def ptp(self, axis=None, out=None, fill_value=None, keepdims=False):
        np.subtract(out, min_value, out=out, casting='unsafe')
        return out

    def partition(self, *args, **kwargs):
        warnings.warn(f"Warning: 'partition' will ignore the 'mask' of the {self.__class__.__name__}.", stacklevel=2)
        return super().partition(*args, **kwargs)

    def argpartition(self, *args, **kwargs):
        warnings.warn(f"Warning: 'argpartition' will ignore the 'mask' of the {self.__class__.__name__}.", stacklevel=2)
        return super().argpartition(*args, **kwargs)

    def take(self, indices, axis=None, out=None, mode='raise'):
        return out[()]
    copy = _arraymethod('copy')

    def tolist(self, fill_value=None):
        return result.tolist()

    def tostring(self, fill_value=None, order='C'):
        warnings.warn('tostring() is deprecated. Use tobytes() instead.', DeprecationWarning, stacklevel=2)
        return self.tobytes(fill_value, order=order)

    def tobytes(self, fill_value=None, order='C'):
        return self.filled(fill_value).tobytes(order=order)

    def tofile(self, fid, sep='', format='%s'):
        raise NotImplementedError('MaskedArray.tofile() not implemented yet.')

    def toflex(self):
        return record

    def __getstate__(self):
        return data_state + (getmaskarray(self).tobytes(cf), self._fill_value)

    def __setstate__(self, state):
        super().__setstate__((shp, typ, isf, raw))
        self._mask.__setstate__((shp, make_mask_descr(typ), isf, msk))

    def __reduce__(self):
        return (_mareconstruct, (self.__class__, self._baseclass, (0,), 'b'), self.__getstate__())

    def __deepcopy__(self, memo=None):
        for (k, v) in self.__dict__.items():
        return copied

def _mareconstruct(subtype, baseclass, baseshape, basetype):
    return subtype.__new__(subtype, _data, mask=_mask, dtype=basetype)

class mvoid(MaskedArray):

    def __new__(self, data, mask=nomask, dtype=None, fill_value=None, hardmask=False, copy=False, subok=True):
        return _data

    @property
    def _data(self):
        return super()._data[()]

    def __getitem__(self, indx):
        return self._data[indx]

    def __setitem__(self, indx, value):

    def __str__(self):
        _recursive_printoption(res, self._mask, masked_print_option)
        return str(res)
    __repr__ = __str__

    def __iter__(self):
        pass

    def __len__(self):
        return self._data.__len__()

    def filled(self, fill_value=None):
        return asarray(self).filled(fill_value)[()]

    def tolist(self):
        for (d, m) in zip(self._data, self._mask):
        return tuple(result)

def isMaskedArray(x):
    return isinstance(x, MaskedArray)

class MaskedConstant(MaskedArray):

    @classmethod
    def __has_singleton(cls):
        return cls.__singleton is not None and type(cls.__singleton) is cls

    def __new__(cls):
        if not cls.__has_singleton():
            data = np.array(0.0)
            mask = np.array(True)
            data.flags.writeable = False
            mask.flags.writeable = False
            cls.__singleton = MaskedArray(data, mask=mask).view(cls)
        return cls.__singleton

    def __array_finalize__(self, obj):
        if not self.__has_singleton():
            return super().__array_finalize__(obj)

    def __array_prepare__(self, obj, context=None):
        return self.view(MaskedArray).__array_prepare__(obj, context)

    def __array_wrap__(self, obj, context=None):
        return self.view(MaskedArray).__array_wrap__(obj, context)

    def __str__(self):
        return str(masked_print_option._display)

    def __repr__(self):

    def __format__(self, format_spec):

    def __reduce__(self):
        return (self.__class__, ())

    def __iop__(self, other):
        return self
    __iadd__ = __isub__ = __imul__ = __ifloordiv__ = __itruediv__ = __ipow__ = __iop__
    del __iop__

    def copy(self, *args, **kwargs):
        return self

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __setattr__(self, attr, value):
        if not self.__has_singleton():
            return super().__setattr__(attr, value)
masked = masked_singleton = MaskedConstant()
masked_array = MaskedArray

def array(data, dtype=None, copy=False, order=None, mask=nomask, fill_value=None, keep_mask=True, hard_mask=False, shrink=True, subok=True, ndmin=0):
    return MaskedArray(data, mask=mask, dtype=dtype, copy=copy, subok=subok, keep_mask=keep_mask, hard_mask=hard_mask, fill_value=fill_value, ndmin=ndmin, shrink=shrink, order=order)
array.__doc__ = masked_array.__doc__

def is_masked(x):
    return False

class _extrema_operation(_MaskedUFunc):

    def __init__(self, ufunc, compare, fill_value):
        super().__init__(ufunc)
        self.compare = compare
        self.fill_value_func = fill_value

    def __call__(self, a, b):
        return where(self.compare(a, b), a, b)

    def reduce(self, target, axis=np._NoValue):
        return t

    def outer(self, a, b):
        return result

def min(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
min.__doc__ = MaskedArray.min.__doc__

def max(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
max.__doc__ = MaskedArray.max.__doc__

def ptp(obj, axis=None, out=None, fill_value=None, keepdims=np._NoValue):
ptp.__doc__ = MaskedArray.ptp.__doc__

class _frommethod:

    def __init__(self, methodname, reversed=False):
        self.__name__ = methodname
        self.__doc__ = self.getdoc()
        self.reversed = reversed

    def getdoc(self):
        meth = getattr(MaskedArray, self.__name__, None) or getattr(np, self.__name__, None)
        signature = self.__name__ + get_object_signature(meth)
        if meth is not None:
            doc = '    %s\n%s' % (signature, getattr(meth, '__doc__', None))
            return doc

    def __call__(self, a, *args, **params):
        return method(marr, *args, **params)
anomalies = anom = _frommethod('anom')
copy = _frommethod('copy')
nonzero = _frommethod('nonzero')
prod = _frommethod('prod')
trace = _frommethod('trace')
var = _frommethod('var')

def take(a, indices, axis=None, out=None, mode='raise'):
    return a.take(indices, axis=axis, out=out, mode=mode)

def power(a, b, third=None):
    with np.errstate(divide='ignore', invalid='ignore'):
    result._update_from(a)
    return result

def argsort(a, axis=np._NoValue, kind=None, order=None, endwith=True, fill_value=None):
    pass
argsort.__doc__ = MaskedArray.argsort.__doc__

def sort(a, axis=-1, kind=None, order=None, endwith=True, fill_value=None):
    return a

def compressed(x):
    return asanyarray(x).compressed()

def concatenate(arrays, axis=0):
    for x in arrays:
    else:
        return data
    return data

def diag(v, k=0):
    return output

def left_shift(a, n):
    pass

def right_shift(a, n):
    pass

def put(a, indices, values, mode='raise'):
    pass

def putmask(a, mask, values):
    np.copyto(a._data, valdata, where=mask)
    return

def transpose(a, axes=None):
    pass

def reshape(a, new_shape, order='C'):
    pass

def resize(x, new_shape):
    return result

def ndim(obj):
    return np.ndim(getdata(obj))
ndim.__doc__ = np.ndim.__doc__

def shape(obj):
    return np.shape(getdata(obj))
shape.__doc__ = np.shape.__doc__

def size(obj, axis=None):
    return np.size(getdata(obj), axis)
size.__doc__ = np.size.__doc__

def where(condition, x=_NoValue, y=_NoValue):
    return masked_array(data, mask=mask)

def choose(indices, choices, out=None, mode='raise'):

    def fmask(x):
        pass

    def nmask(x):
        pass
    d.__setmask__(outputmask)
    return d

def round_(a, decimals=0, out=None):
    pass

def mask_rowcols(a, axis=None):
    return a

def dot(a, b, strict=False, out=None):
    pass

def inner(a, b):
    return np.inner(fa, fb).view(MaskedArray)
inner.__doc__ = doc_note(np.inner.__doc__, 'Masked values are replaced by 0.')

def outer(a, b):
    return masked_array(d, mask=m)
outer.__doc__ = doc_note(np.outer.__doc__, 'Masked values are replaced by 0.')

def _convolve_or_correlate(f, a, v, mode, propagate_mask):
    return masked_array(data, mask=mask)

def correlate(a, v, mode='valid', propagate_mask=True):
    return _convolve_or_correlate(np.correlate, a, v, mode, propagate_mask)

def convolve(a, v, mode='full', propagate_mask=True):
    return _convolve_or_correlate(np.convolve, a, v, mode, propagate_mask)

def allequal(a, b, fill_value=True):
    pass

def allclose(a, b, masked_equal=True, rtol=1e-05, atol=1e-08):
    return np.all(d)

def asarray(a, dtype=None, order=None):
    return masked_array(a, dtype=dtype, copy=False, keep_mask=True, subok=False, order=order)

def asanyarray(a, dtype=None):
    return masked_array(a, dtype=dtype, copy=False, keep_mask=True, subok=True)

def fromfile(file, dtype=float, count=-1, sep=''):
    raise NotImplementedError('fromfile() not yet implemented for a MaskedArray.')

def fromflex(fxarray):
    return masked_array(fxarray['_data'], mask=fxarray['_mask'])

class _convert2ma:
    __doc__ = None

    def __init__(self, funcname, np_ret, np_ma_ret, params=None):
        self._func = getattr(np, funcname)
        self.__doc__ = self.getdoc(np_ret, np_ma_ret)
        self._extras = params or {}

    def getdoc(self, np_ret, np_ma_ret):
        doc = getattr(self._func, '__doc__', None)
        sig = get_object_signature(self._func)
        if doc:
            doc = self._replace_return_type(doc, np_ret, np_ma_ret)
            if sig:
                sig = '%s%s\n' % (self._func.__name__, sig)
            doc = sig + doc
        return doc

    def _replace_return_type(self, doc, np_ret, np_ma_ret):
        if np_ret not in doc:
            raise RuntimeError(f'Failed to replace `{np_ret}` with `{np_ma_ret}`. The documentation string for return type, {np_ret}, is not found in the docstring for `np.{self._func.__name__}`. Fix the docstring for `np.{self._func.__name__}` or update the expected string for return type.')
        return doc.replace(np_ret, np_ma_ret)

    def __call__(self, *args, **params):
        for p in common_params:
        return result
indices = _convert2ma('indices', params=dict(fill_value=None, hardmask=False), np_ret='grid : one ndarray or tuple of ndarrays', np_ma_ret='grid : one MaskedArray or tuple of MaskedArrays')

def append(a, b, axis=None):
    return concatenate([a, b], axis)