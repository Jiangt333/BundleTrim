import re
import numpy as np
import numpy.typing as npt
OUTPUT_MYPY: dict[str, list[str]] = {}

def _key_func(key: str) -> str:
    pass

def _strip_filename(msg: str) -> str:
    pass

def strip_func(match: re.Match[str]) -> str:
    pass

def run_mypy() -> None:
    pass

def get_test_cases(directory: str) -> Iterator[ParameterSet]:
    pass

def test_success(path) -> None:
    pass

def test_fail(path: str) -> None:
    pass

def _test_fail(path: str, expression: str, error: str, expected_error: None | str, lineno: int) -> None:
    pass

def _construct_ctypes_dict() -> dict[str, str]:
    pass

def _construct_format_dict() -> dict[str, str]:
    pass
FORMAT_DICT: dict[str, str] = _construct_format_dict()
FORMAT_DICT.update(_construct_ctypes_dict())

def _parse_reveals(file: IO[str]) -> tuple[npt.NDArray[np.str_], list[str]]:
    pass

def test_reveal(path: str) -> None:
    pass

def _test_reveal(path: str, expression: str, reveal: str, expected_reveal: str, lineno: int) -> None:
    pass

def test_code_runs(path: str) -> None:
    pass

def test_extended_precision() -> None:
    pass