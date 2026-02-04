from numpy.core.overrides import set_module

def _unpack_tuple(tup):
    pass  # [NSGD] 函数体被裁剪


def _display_as_base(cls):
    pass  # [NSGD] 函数体被裁剪


class UFuncTypeError(TypeError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _UFuncBinaryResolutionError(UFuncTypeError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _UFuncNoLoopError(UFuncTypeError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _UFuncCastingError(UFuncTypeError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _UFuncInputCastingError(_UFuncCastingError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _UFuncOutputCastingError(_UFuncCastingError):
    pass  # [NSGD] 类体被裁剪


# Exception used in shares_memory()
@set_module('numpy')
class TooHardError(RuntimeError):
    pass  # [NSGD] 类体被裁剪


@set_module('numpy')
class AxisError(ValueError, IndexError):
    pass  # [NSGD] 类体被裁剪


@_display_as_base
class _ArrayMemoryError(MemoryError):
    pass  # [NSGD] 类体被裁剪
