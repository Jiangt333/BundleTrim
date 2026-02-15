from numpy.core.overrides import set_module

def _unpack_tuple(tup):

def _display_as_base(cls):
    assert issubclass(cls, Exception)
    cls.__name__ = cls.__base__.__name__
    return cls

class UFuncTypeError(TypeError):

    def __init__(self, ufunc):

@_display_as_base
class _UFuncBinaryResolutionError(UFuncTypeError):

    def __init__(self, ufunc, dtypes):
        super().__init__(ufunc)
        assert len(self.dtypes) == 2

    def __str__(self):
        return 'ufunc {!r} cannot use operands with types {!r} and {!r}'.format(self.ufunc.__name__, *self.dtypes)

@_display_as_base
class _UFuncNoLoopError(UFuncTypeError):

    def __init__(self, ufunc, dtypes):
        super().__init__(ufunc)

    def __str__(self):
        return 'ufunc {!r} did not contain a loop with signature matching types {!r} -> {!r}'.format(self.ufunc.__name__, _unpack_tuple(self.dtypes[:self.ufunc.nin]), _unpack_tuple(self.dtypes[self.ufunc.nin:]))

@_display_as_base
class _UFuncCastingError(UFuncTypeError):

    def __init__(self, ufunc, casting, from_, to):
        super().__init__(ufunc)

@_display_as_base
class _UFuncInputCastingError(_UFuncCastingError):

    def __init__(self, ufunc, casting, from_, to, i):
        super().__init__(ufunc, casting, from_, to)

    def __str__(self):
        return 'Cannot cast ufunc {!r} input {}from {!r} to {!r} with casting rule {!r}'.format(self.ufunc.__name__, i_str, self.from_, self.to, self.casting)

@_display_as_base
class _UFuncOutputCastingError(_UFuncCastingError):

    def __init__(self, ufunc, casting, from_, to, i):
        super().__init__(ufunc, casting, from_, to)

    def __str__(self):
        return 'Cannot cast ufunc {!r} output {}from {!r} to {!r} with casting rule {!r}'.format(self.ufunc.__name__, i_str, self.from_, self.to, self.casting)

@set_module('numpy')
class TooHardError(RuntimeError):
    pass

@set_module('numpy')
class AxisError(ValueError, IndexError):
    __slots__ = ('axis', 'ndim', '_msg')

    def __init__(self, axis, ndim=None, msg_prefix=None):

    def __str__(self):

@_display_as_base
class _ArrayMemoryError(MemoryError):

    def __init__(self, shape, dtype):

    @property
    def _total_size(self):
        for dim in self.shape:
            num_bytes *= dim
        return num_bytes

    @staticmethod
    def _size_to_string(num_bytes):
        del unit_val

    def __str__(self):
        return 'Unable to allocate {} for an array with shape {} and data type {}'.format(size_str, self.shape, self.dtype)