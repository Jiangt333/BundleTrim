import numbers
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_module

# we add more at the bottom
__all__ = ['sctypeDict', 'sctypes',
           'ScalarType', 'obj2sctype', 'cast', 'nbytes', 'sctype2char',
           'maximum_sctype', 'issctype', 'typecodes', 'find_common_type',
           'issubdtype', 'datetime_data', 'datetime_as_string',
           'busday_offset', 'busday_count', 'is_busday', 'busdaycalendar',
           ]
pass  # [NSGD] 闲置引用被裁剪

from ._type_aliases import (
    allTypes,
    _concrete_types,
    )
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


# We use this later
generic = allTypes['generic']

genericTypeRank = ['bool', 'int8', 'uint8', 'int16', 'uint16',
                   'int32', 'uint32', 'int64', 'uint64', 'int128',
                   'uint128', 'float16',
                   'float32', 'float64', 'float80', 'float96', 'float128',
                   'float256',
                   'complex32', 'complex64', 'complex128', 'complex160',
                   'complex192', 'complex256', 'complex512', 'object']

@set_module('numpy')
def maximum_sctype(t):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def issctype(rep):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def obj2sctype(rep, default=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def issubclass_(arg1, arg2):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def issubsctype(arg1, arg2):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def issubdtype(arg1, arg2):
    pass  # [NSGD] 函数体被裁剪


# This dictionary allows look up based on any alias for an array data-type
class _typedict(dict):
    pass  # [NSGD] 类体被裁剪

nbytes = _typedict()
_alignment = _typedict()
_maxvals = _typedict()
_minvals = _typedict()
def _construct_lookups():
    pass  # [NSGD] 函数体被裁剪

_construct_lookups()


@set_module('numpy')
def sctype2char(sctype):
    pass  # [NSGD] 函数体被裁剪

# Create dictionary of casting functions that wrap sequences
# indexed by type or type character
cast = _typedict()
for key in _concrete_types:
    cast[key] = lambda x, k=key: array(x, copy=False).astype(k)


def _scalar_type_key(typ):
    pass  # [NSGD] 函数体被裁剪


ScalarType = [int, float, complex, bool, bytes, str, memoryview]
ScalarType += sorted(_concrete_types, key=_scalar_type_key)
ScalarType = tuple(ScalarType)


# Now add the types we've determined to this module
for key in allTypes:
    globals()[key] = allTypes[key]
    __all__.append(key)

del key

typecodes = {'Character':'c',
             'Integer':'bhilqp',
             'UnsignedInteger':'BHILQP',
             'Float':'efdg',
             'Complex':'FDG',
             'AllInteger':'bBhHiIlLqQpP',
             'AllFloat':'efdgFDG',
             'Datetime': 'Mm',
             'All':'?bhilqpBHILQPefdgFDGSUVOMm'}

# backwards compatibility --- deprecated name
# Formal deprecation: Numpy 1.20.0, 2020-10-19 (see numpy/__init__.py)
typeDict = sctypeDict

# b -> boolean
# u -> unsigned integer
# i -> signed integer
# f -> floating point
# c -> complex
# M -> datetime
# m -> timedelta
# S -> string
# U -> Unicode string
# V -> record
# O -> Python object
_kind_list = ['b', 'u', 'i', 'f', 'c', 'S', 'U', 'V', 'O', 'M', 'm']

__test_types = '?'+typecodes['AllInteger'][:-2]+typecodes['AllFloat']+'O'
__len_test_types = len(__test_types)

# Keep incrementing until a common type both can be coerced to
#  is found.  Otherwise, return None
def _find_common_coerce(a, b):
    pass  # [NSGD] 函数体被裁剪

# Find a data-type that all data-types in a list can be coerced to
def _can_coerce_all(dtypelist, start=0):
    pass  # [NSGD] 函数体被裁剪

def _register_types():
    pass  # [NSGD] 函数体被裁剪

_register_types()


@set_module('numpy')
def find_common_type(array_types, scalar_types):
    pass  # [NSGD] 函数体被裁剪
