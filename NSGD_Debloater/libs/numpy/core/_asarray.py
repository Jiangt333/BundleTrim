from .overrides import (
    set_array_function_like_doc,
    set_module,
)
pass  # [NSGD] 闲置引用被裁剪


__all__ = ["require"]


POSSIBLE_FLAGS = {
    'C': 'C', 'C_CONTIGUOUS': 'C', 'CONTIGUOUS': 'C',
    'F': 'F', 'F_CONTIGUOUS': 'F', 'FORTRAN': 'F',
    'A': 'A', 'ALIGNED': 'A',
    'W': 'W', 'WRITEABLE': 'W',
    'O': 'O', 'OWNDATA': 'O',
    'E': 'E', 'ENSUREARRAY': 'E'
}


def _require_dispatcher(a, dtype=None, requirements=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def require(a, dtype=None, requirements=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


_require_with_like = array_function_dispatch(
    _require_dispatcher, use_like=True
)(require)
