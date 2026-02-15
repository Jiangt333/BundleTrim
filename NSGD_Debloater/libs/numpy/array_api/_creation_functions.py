import numpy as np

def _check_valid_dtype(dtype):
    pass

def asarray(obj: Union[Array, bool, int, float, NestedSequence[bool | int | float], SupportsBufferProtocol], /, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None, copy: Optional[Union[bool, np._CopyMode]]=None) -> Array:
    pass

def arange(start: Union[int, float], /, stop: Optional[Union[int, float]]=None, step: Union[int, float]=1, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def empty(shape: Union[int, Tuple[int, ...]], *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def empty_like(x: Array, /, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def eye(n_rows: int, n_cols: Optional[int]=None, /, *, k: int=0, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def from_dlpack(x: object, /) -> Array:
    pass

def full(shape: Union[int, Tuple[int, ...]], fill_value: Union[int, float], *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def full_like(x: Array, /, fill_value: Union[int, float], *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def linspace(start: Union[int, float], stop: Union[int, float], /, num: int, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None, endpoint: bool=True) -> Array:
    pass

def meshgrid(*arrays: Array, indexing: str='xy') -> List[Array]:
    pass

def ones(shape: Union[int, Tuple[int, ...]], *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def ones_like(x: Array, /, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def tril(x: Array, /, *, k: int=0) -> Array:
    pass

def triu(x: Array, /, *, k: int=0) -> Array:
    pass

def zeros(shape: Union[int, Tuple[int, ...]], *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass

def zeros_like(x: Array, /, *, dtype: Optional[Dtype]=None, device: Optional[Device]=None) -> Array:
    pass