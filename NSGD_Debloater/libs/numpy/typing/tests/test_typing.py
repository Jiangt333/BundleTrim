pass  # [NSGD] 闲置引用被裁剪

import importlib.util
import itertools
import os
import re
import shutil
pass  # [NSGD] 闲置引用被裁剪
from collections.abc import Iterator
from typing import IO, 

import pytest
import numpy as np
import numpy.typing as npt
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行Try块
pass  # [NSGD] 未执行If逻辑

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
PASS_DIR = os.path.join(DATA_DIR, "pass")
FAIL_DIR = os.path.join(DATA_DIR, "fail")
REVEAL_DIR = os.path.join(DATA_DIR, "reveal")
MISC_DIR = os.path.join(DATA_DIR, "misc")
MYPY_INI = os.path.join(DATA_DIR, "mypy.ini")
CACHE_DIR = os.path.join(DATA_DIR, ".mypy_cache")

#: A dictionary with file names as keys and lists of the mypy stdout as values.
#: To-be populated by `run_mypy`.
OUTPUT_MYPY: dict[str, list[str]] = {}


def _key_func(key: str) -> str:
    pass  # [NSGD] 函数体被裁剪


def _strip_filename(msg: str) -> str:
    pass  # [NSGD] 函数体被裁剪


def strip_func(match: re.Match[str]) -> str:
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
@pytest.fixture(scope="module", autouse=True)
def run_mypy() -> None:
    pass  # [NSGD] 函数体被裁剪


def get_test_cases(directory: str) -> Iterator[ParameterSet]:
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
@pytest.mark.parametrize("path", get_test_cases(PASS_DIR))
def test_success(path) -> None:
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
@pytest.mark.parametrize("path", get_test_cases(FAIL_DIR))
def test_fail(path: str) -> None:
    pass  # [NSGD] 函数体被裁剪


_FAIL_MSG1 = """Extra error at line {}

Expression: {}
Extra error: {!r}
"""

_FAIL_MSG2 = """Error mismatch at line {}

Expression: {}
Expected error: {!r}
Observed error: {!r}
"""


def _test_fail(
    path: str,
    expression: str,
    error: str,
    expected_error: None | str,
    lineno: int,
) -> None:
    pass  # [NSGD] 函数体被裁剪


def _construct_ctypes_dict() -> dict[str, str]:
    pass  # [NSGD] 函数体被裁剪


def _construct_format_dict() -> dict[str, str]:
    pass  # [NSGD] 函数体被裁剪


#: A dictionary with all supported format keys (as keys)
#: and matching values
FORMAT_DICT: dict[str, str] = _construct_format_dict()
FORMAT_DICT.update(_construct_ctypes_dict())


def _parse_reveals(file: IO[str]) -> tuple[npt.NDArray[np.str_], list[str]]:
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
@pytest.mark.parametrize("path", get_test_cases(REVEAL_DIR))
def test_reveal(path: str) -> None:
    pass  # [NSGD] 函数体被裁剪


_REVEAL_MSG = """Reveal mismatch at line {}

Expression: {}
Expected reveal: {!r}
Observed reveal: {!r}
"""
_STRIP_PATTERN = re.compile(r"(\w+\.)+(\w+)")


def _test_reveal(
    path: str,
    expression: str,
    reveal: str,
    expected_reveal: str,
    lineno: int,
) -> None:
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
@pytest.mark.parametrize("path", get_test_cases(PASS_DIR))
def test_code_runs(path: str) -> None:
    pass  # [NSGD] 函数体被裁剪


LINENO_MAPPING = {
    3: "uint128",
    4: "uint256",
    6: "int128",
    7: "int256",
    9: "float80",
    10: "float96",
    11: "float128",
    12: "float256",
    14: "complex160",
    15: "complex192",
    16: "complex256",
    17: "complex512",
}


@pytest.mark.slow
@pytest.mark.skipif(NO_MYPY, reason="Mypy is not installed")
def test_extended_precision() -> None:
    pass  # [NSGD] 函数体被裁剪
