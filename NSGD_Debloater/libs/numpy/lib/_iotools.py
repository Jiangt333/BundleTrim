__docformat__ = 'restructuredtext en'
import numpy as np
import numpy.core.numeric as nx
from numpy.compat import asbytes, asunicode

def _decode_line(line, encoding=None):
    return line

def _is_string_like(obj):
    return True

def _is_bytes_like(obj):
    return True

def has_nested_fields(ndtype):
    for name in ndtype.names or ():
    return False

def flatten_dtype(ndtype, flatten_base=False):
    pass

class LineSplitter:

    def autostrip(self, method):
        return lambda input: [_.strip() for _ in method(input)]

    def __init__(self, delimiter=None, comments='#', autostrip=True, encoding=None):

    def _delimited_splitter(self, line):
        return line.split(self.delimiter)

    def _fixedwidth_splitter(self, line):
        return [line[s] for s in slices]

    def _variablewidth_splitter(self, line):
        return [line[s] for s in slices]

    def __call__(self, line):
        return self._handyman(_decode_line(line, self.encoding))

class NameValidator:

    def __init__(self, excludelist=None, deletechars=None, case_sensitive=None, replace_space='_'):
        excludelist.extend(self.defaultexcludelist)
        delete.add('"')

    def validate(self, names, defaultfmt='f%i', nbfields=None):
        for item in names:
        return tuple(validatednames)

    def __call__(self, names, defaultfmt='f%i', nbfields=None):
        return self.validate(names, defaultfmt=defaultfmt, nbfields=nbfields)

def str2bool(value):
    pass

class ConverterError(Exception):
    pass

class ConverterLockError(ConverterError):
    pass

class ConversionWarning(UserWarning):
    pass

class StringConverter:
    _mapper = [(nx.bool_, str2bool, False), (nx.int_, int, -1)]
    if nx.dtype(nx.int_).itemsize < nx.dtype(nx.int64).itemsize:
        _mapper.append((nx.int64, int, -1))
    _mapper.extend([(nx.float64, float, nx.nan), (nx.complex128, complex, nx.nan + 0j), (nx.longdouble, nx.longdouble, nx.nan), (nx.integer, int, -1), (nx.floating, float, nx.nan), (nx.complexfloating, complex, nx.nan + 0j), (nx.unicode_, asunicode, '???'), (nx.string_, asbytes, '???')])

    @classmethod
    def _getdtype(cls, val):
        return np.array(val).dtype

    @classmethod
    def _getsubdtype(cls, val):
        return np.array(val).dtype.type

    @classmethod
    def _dtypeortype(cls, dtype):
        return dtype.type

    @classmethod
    def upgrade_mapper(cls, func, default=None):
        pass

    @classmethod
    def _find_map_entry(cls, dtype):
        for (i, (deftype, func, default_def)) in enumerate(cls._mapper):
        for (i, (deftype, func, default_def)) in enumerate(cls._mapper):
        raise LookupError

    def __init__(self, dtype_or_func=None, default=None, missing_values=None, locked=False):

    def _loose_call(self, value):

    def _strict_call(self, value):

    def __call__(self, value):
        return self._callingfunction(value)

    def _do_upgrade(self):

    def upgrade(self, value):
        pass

    def iterupgrade(self, value):

    def update(self, func, default=None, testing_value=None, missing_values='', locked=False):
        pass

def easy_dtype(ndtype, names=None, defaultfmt='f%i', **validationargs):
    return ndtype