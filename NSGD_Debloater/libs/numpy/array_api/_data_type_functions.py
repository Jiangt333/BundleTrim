import numpy as np

def astype(x: Array, dtype: Dtype, /, *, copy: bool=True) -> Array:
    pass

def broadcast_arrays(*arrays: Array) -> List[Array]:
    pass

def broadcast_to(x: Array, /, shape: Tuple[int, ...]) -> Array:
    pass

def can_cast(from_: Union[Dtype, Array], to: Dtype, /) -> bool:
    pass

class finfo_object:
    pass

class iinfo_object:
    pass

def finfo(type: Union[Dtype, Array], /) -> finfo_object:
    pass

def iinfo(type: Union[Dtype, Array], /) -> iinfo_object:
    pass

def result_type(*arrays_and_dtypes: Union[Array, Dtype]) -> Dtype:
    pass