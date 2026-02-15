import numpy as np
__all__: list[str] = []

def _get_precision_dict() -> dict[str, str]:
    pass

def _get_extended_precision_list() -> list[str]:
    pass

def _get_c_intp_name() -> str:
    pass
_PRECISION_DICT: Final = _get_precision_dict()
_EXTENDED_PRECISION_LIST: Final = _get_extended_precision_list()
_C_INTP: Final = _get_c_intp_name()

def _hook(ctx: AnalyzeTypeContext) -> Type:
    pass