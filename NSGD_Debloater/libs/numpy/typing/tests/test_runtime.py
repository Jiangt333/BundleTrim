import numpy as np
import numpy.typing as npt
import numpy._typing as _npt

class TypeTup(NamedTuple):
    pass

def test_get_args(name: type, tup: TypeTup) -> None:
    pass

def test_get_origin(name: type, tup: TypeTup) -> None:
    pass

def test_get_type_hints(name: type, tup: TypeTup) -> None:
    pass

def test_get_type_hints_str(name: type, tup: TypeTup) -> None:
    pass

def test_keys() -> None:
    pass
PROTOCOLS: dict[str, tuple[type[Any], object]] = {'_SupportsDType': (_npt._SupportsDType, np.int64(1)), '_SupportsArray': (_npt._SupportsArray, np.arange(10)), '_SupportsArrayFunc': (_npt._SupportsArrayFunc, np.arange(10)), '_NestedSequence': (_npt._NestedSequence, [1])}

class TestRuntimeProtocol:
    pass