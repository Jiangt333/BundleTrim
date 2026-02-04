pass  # [NSGD] 闲置引用被裁剪

from collections.abc import Iterable
from typing import Final, TYPE_CHECKING, 

import numpy as np
pass  # [NSGD] 未执行Try块

__all__: list[str] = []


def _get_precision_dict() -> dict[str, str]:
    pass  # [NSGD] 函数体被裁剪


def _get_extended_precision_list() -> list[str]:
    pass  # [NSGD] 函数体被裁剪


def _get_c_intp_name() -> str:
    pass  # [NSGD] 函数体被裁剪


#: A dictionary mapping type-aliases in `numpy._typing._nbit` to
#: concrete `numpy.typing.NBitBase` subclasses.
_PRECISION_DICT: Final = _get_precision_dict()

#: A list with the names of all extended precision `np.number` subclasses.
_EXTENDED_PRECISION_LIST: Final = _get_extended_precision_list()

#: The name of the ctypes quivalent of `np.intp`
_C_INTP: Final = _get_c_intp_name()


def _hook(ctx: AnalyzeTypeContext) -> Type:
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
