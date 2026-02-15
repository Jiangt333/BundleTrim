import numpy as np

class _DTypeDictBase(TypedDict):
    pass

class _DTypeDict(_DTypeDictBase, total=False):
    pass

class _SupportsDType(Protocol[_DType_co]):
    pass