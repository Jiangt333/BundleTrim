pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.multiarray import typeinfo, 
pass  # [NSGD] 闲置引用被裁剪


sctypeDict = {}      # Contains all leaf-node scalar types with aliases
allTypes = {}            # Collect the types we will add to the module


# separate the actual type info from the abstract base classes
_abstract_types = {}
_concrete_typeinfo = {}
for k, v in typeinfo.items():
    # make all the keys lowercase too
    k = english_lower(k)
    pass  # [NSGD] 未执行If逻辑

_concrete_types = {v.type for k, v in _concrete_typeinfo.items()}


def _bits_of(obj):
    pass  # [NSGD] 函数体被裁剪


def bitname(obj):
    pass  # [NSGD] 函数体被裁剪


def _add_types():
    pass  # [NSGD] 函数体被裁剪
_add_types()

# This is the priority order used to assign the bit-sized NPY_INTxx names, which
# must match the order in npy_common.h in order for NPY_INTxx and np.intxx to be
# consistent.
# If two C types have the same size, then the earliest one in this list is used
# as the sized name.
_int_ctypes = ['long', 'longlong', 'int', 'short', 'byte']
_uint_ctypes = list('u' + t for t in _int_ctypes)

def _add_aliases():
    pass  # [NSGD] 函数体被裁剪


_add_aliases()

def _add_integer_aliases():
    pass  # [NSGD] 函数体被裁剪

_add_integer_aliases()

# We use these later
void = allTypes['void']

#
# Rework the Python names (so that float and complex and int are consistent
#                            with Python usage)
#
def _set_up_aliases():
    pass  # [NSGD] 函数体被裁剪
_set_up_aliases()


sctypes = {'int': [],
           'uint':[],
           'float':[],
           'complex':[],
           'others':[bool, object, bytes, unicode, void]}

def _add_array_type(typename, bits):
    pass  # [NSGD] 函数体被裁剪

def _set_array_types():
    pass  # [NSGD] 函数体被裁剪
_set_array_types()


# Add additional strings to the sctypeDict
_toadd = ['int', 'float', 'complex', 'bool', 'object',
          'str', 'bytes', ('a', 'bytes_'),
          ('int0', 'intp'), ('uint0', 'uintp')]

for name in _toadd:
    pass  # [NSGD] 未执行If逻辑

del _toadd, name
