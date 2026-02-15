from .overrides import array_function_dispatch, set_array_function_like_doc, set_module
from .multiarray import array, asanyarray
__all__ = ['require']
POSSIBLE_FLAGS = {'C': 'C', 'C_CONTIGUOUS': 'C', 'CONTIGUOUS': 'C', 'F': 'F', 'F_CONTIGUOUS': 'F', 'FORTRAN': 'F', 'A': 'A', 'ALIGNED': 'A', 'W': 'W', 'WRITEABLE': 'W', 'O': 'O', 'OWNDATA': 'O', 'E': 'E', 'ENSUREARRAY': 'E'}

def _require_dispatcher(a, dtype=None, requirements=None, *, like=None):
    return (like,)

@set_array_function_like_doc
@set_module('numpy')
def require(a, dtype=None, requirements=None, *, like=None):
    for prop in requirements:
    return arr
_require_with_like = array_function_dispatch(_require_dispatcher, use_like=True)(require)