
import os
import pathlib
import sys
import sysconfig

__all__ = ['build_and_import_extension', 'compile_extension_module']


def build_and_import_extension(
        modname, functions, *, prologue="", build_dir=None,
        include_dirs=[], more_init=""):
    pass  # [NSGD] 函数体被裁剪


def compile_extension_module(
        name, builddir, include_dirs,
        source_string, libraries=[], library_dirs=[]):
    pass  # [NSGD] 函数体被裁剪


def _convert_str_to_file(source, dirname):
    pass  # [NSGD] 函数体被裁剪


def _make_methods(functions, modname):
    pass  # [NSGD] 函数体被裁剪


def _make_source(name, init, body):
    pass  # [NSGD] 函数体被裁剪


def _c_compile(cfile, outputfilename, include_dirs=[], libraries=[],
               library_dirs=[]):
    pass  # [NSGD] 函数体被裁剪


def build(cfile, outputfilename, compile_extra, link_extra,
          include_dirs, libraries, library_dirs):
    pass  # [NSGD] 函数体被裁剪


def get_so_suffix():
    pass  # [NSGD] 函数体被裁剪
