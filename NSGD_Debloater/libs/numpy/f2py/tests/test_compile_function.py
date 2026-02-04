import sys
import os
import uuid
pass  # [NSGD] 闲置引用被裁剪
import pytest

import numpy.f2py
pass  # [NSGD] 闲置引用被裁剪


def setup_module():
    pass  # [NSGD] 函数体被裁剪


# extra_args can be a list (since gh-11937) or string.
# also test absence of extra_args
@pytest.mark.parametrize("extra_args",
                         [["--noopt", "--debug"], "--noopt --debug", ""])
@pytest.mark.leaks_references(reason="Imported module seems never deleted.")
def test_f2py_init_compile(extra_args):
    pass  # [NSGD] 函数体被裁剪


def test_f2py_init_compile_failure():
    pass  # [NSGD] 函数体被裁剪


def test_f2py_init_compile_bad_cmd():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    "fsource",
    [
        "program test_f2py\nend program test_f2py",
        b"program test_f2py\nend program test_f2py",
    ],
)
def test_compile_from_strings(tmpdir, fsource):
    pass  # [NSGD] 函数体被裁剪
