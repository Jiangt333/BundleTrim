import numpy as np

def concat(arrays: Union[Tuple[Array, ...], List[Array]], /, *, axis: Optional[int]=0) -> Array:
    pass

def expand_dims(x: Array, /, *, axis: int) -> Array:
    pass

def flip(x: Array, /, *, axis: Optional[Union[int, Tuple[int, ...]]]=None) -> Array:
    pass

def permute_dims(x: Array, /, axes: Tuple[int, ...]) -> Array:
    pass

def reshape(x: Array, /, shape: Tuple[int, ...]) -> Array:
    pass

def roll(x: Array, /, shift: Union[int, Tuple[int, ...]], *, axis: Optional[Union[int, Tuple[int, ...]]]=None) -> Array:
    pass

def squeeze(x: Array, /, axis: Union[int, Tuple[int, ...]]) -> Array:
    pass

def stack(arrays: Union[Tuple[Array, ...], List[Array]], /, *, axis: int=0) -> Array:
    pass