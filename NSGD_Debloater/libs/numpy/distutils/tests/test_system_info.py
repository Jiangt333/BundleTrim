import os
import shutil
import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from distutils.errors import DistutilsError

from numpy.testing import assert_, assert_equal, assert_raises
from numpy.distutils import ccompiler, 
from numpy.distutils.system_info import system_info, 
from numpy.distutils.system_info import AliasedOptionError
from numpy.distutils.system_info import default_lib_dirs, default_include_dirs
pass  # [NSGD] 闲置引用被裁剪


def get_class(name, notfound_action=1):
    pass  # [NSGD] 函数体被裁剪

simple_site = """
[ALL]
library_dirs = {dir1:s}{pathsep:s}{dir2:s}
libraries = {lib1:s},{lib2:s}
extra_compile_args = -I/fake/directory -I"/path with/spaces" -Os
runtime_library_dirs = {dir1:s}

[temp1]
library_dirs = {dir1:s}
libraries = {lib1:s}
runtime_library_dirs = {dir1:s}

[temp2]
library_dirs = {dir2:s}
libraries = {lib2:s}
extra_link_args = -Wl,-rpath={lib2_escaped:s}
rpath = {dir2:s}

[duplicate_options]
mylib_libs = {lib1:s}
libraries = {lib2:s}
"""
site_cfg = simple_site

fakelib_c_text = """
/* This file is generated from numpy/distutils/testing/test_system_info.py */
#include<stdio.h>
void foo(void) {
   printf("Hello foo");
}
void bar(void) {
   printf("Hello bar");
}
"""

def have_compiler():
    pass  # [NSGD] 函数体被裁剪


HAVE_COMPILER = have_compiler()


class _system_info(system_info):
    pass  # [NSGD] 类体被裁剪


class Temp1Info(_system_info):
    pass  # [NSGD] 类体被裁剪


class Temp2Info(_system_info):
    pass  # [NSGD] 类体被裁剪

class DuplicateOptionInfo(_system_info):
    pass  # [NSGD] 类体被裁剪


class TestSystemInfoReading:
    pass  # [NSGD] 类体被裁剪


def test_distutils_parse_env_order(monkeypatch):
    pass  # [NSGD] 函数体被裁剪
