import os
import re
import sys
import copy
import glob
import atexit
import tempfile
import subprocess
import shutil
import multiprocessing
import textwrap
import importlib.util
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import distutils
pass  # [NSGD] 闲置引用被裁剪

# stores temporary directory of each thread to only create one per thread
_tdata = tlocal()

# store all created temporary directories so they can be deleted on exit
_tmpdirs = []
def clean_up_temporary_directory():
    pass  # [NSGD] 函数体被裁剪

atexit.register(clean_up_temporary_directory)

__all__ = ['Configuration', 'get_numpy_include_dirs', 'default_config_dict',
           'dict_append', 'appendpath', 'generate_config_py',
           'get_cmd', 'allpath', 'get_mathlibs',
           'terminal_has_colors', 'red_text', 'green_text', 'yellow_text',
           'blue_text', 'cyan_text', 'cyg2win32', 'mingw32', 'all_strings',
           'has_f_sources', 'has_cxx_sources', 'filter_sources',
           'get_dependencies', 'is_local_src_dir', 'get_ext_source_files',
           'get_script_files', 'get_lib_source_files', 'get_data_files',
           'dot_join', 'get_frame', 'minrelpath', 'njoin',
           'is_sequence', 'is_string', 'as_list', 'gpaths', 'get_language',
           'get_build_architecture', 'get_info', 'get_pkg_info',
           'get_num_build_jobs', 'sanitize_cxx_flags',
           'exec_mod_from_location']

class InstallableLib:
    pass  # [NSGD] 类体被裁剪


def get_num_build_jobs():
    pass  # [NSGD] 函数体被裁剪

def quote_args(args):
    pass  # [NSGD] 函数体被裁剪

def allpath(name):
    pass  # [NSGD] 函数体被裁剪

def rel_path(path, parent_path):
    pass  # [NSGD] 函数体被裁剪

def get_path_from_frame(frame, parent_path=None):
    pass  # [NSGD] 函数体被裁剪

def njoin(*path):
    pass  # [NSGD] 函数体被裁剪

def get_mathlibs(path=None):
    pass  # [NSGD] 函数体被裁剪

def minrelpath(path):
    pass  # [NSGD] 函数体被裁剪

def sorted_glob(fileglob):
    pass  # [NSGD] 函数体被裁剪

def _fix_paths(paths, local_path, include_non_existing):
    pass  # [NSGD] 函数体被裁剪

def gpaths(paths, local_path='', include_non_existing=True):
    pass  # [NSGD] 函数体被裁剪

def make_temp_file(suffix='', prefix='', text=True):
    pass  # [NSGD] 函数体被裁剪

# Hooks for colored terminal output.
# See also https://web.archive.org/web/20100314204946/http://www.livinglogic.de/Python/ansistyle
def terminal_has_colors():
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑

def default_text(s):
    pass  # [NSGD] 函数体被裁剪
def red_text(s):
    pass  # [NSGD] 函数体被裁剪
def green_text(s):
    pass  # [NSGD] 函数体被裁剪
def yellow_text(s):
    pass  # [NSGD] 函数体被裁剪
def cyan_text(s):
    pass  # [NSGD] 函数体被裁剪
def blue_text(s):
    pass  # [NSGD] 函数体被裁剪

#########################

def cyg2win32(path: str) -> str:
    pass  # [NSGD] 函数体被裁剪


def mingw32():
    pass  # [NSGD] 函数体被裁剪

def msvc_runtime_version():
    pass  # [NSGD] 函数体被裁剪

def msvc_runtime_library():
    pass  # [NSGD] 函数体被裁剪

def msvc_runtime_major():
    pass  # [NSGD] 函数体被裁剪

#########################

#XXX need support for .C that is also C++
cxx_ext_match = re.compile(r'.*\.(cpp|cxx|cc)\Z', re.I).match
fortran_ext_match = re.compile(r'.*\.(f90|f95|f77|for|ftn|f)\Z', re.I).match
f90_ext_match = re.compile(r'.*\.(f90|f95)\Z', re.I).match
f90_module_name_match = re.compile(r'\s*module\s*(?P<name>[\w_]+)', re.I).match
def _get_f90_modules(source):
    pass  # [NSGD] 函数体被裁剪

def is_string(s):
    pass  # [NSGD] 函数体被裁剪

def all_strings(lst):
    pass  # [NSGD] 函数体被裁剪

def is_sequence(seq):
    pass  # [NSGD] 函数体被裁剪

def is_glob_pattern(s):
    pass  # [NSGD] 函数体被裁剪

def as_list(seq):
    pass  # [NSGD] 函数体被裁剪

def get_language(sources):
    pass  # [NSGD] 函数体被裁剪

def has_f_sources(sources):
    pass  # [NSGD] 函数体被裁剪

def has_cxx_sources(sources):
    pass  # [NSGD] 函数体被裁剪

def filter_sources(sources):
    pass  # [NSGD] 函数体被裁剪


def _get_headers(directory_list):
    pass  # [NSGD] 函数体被裁剪

def _get_directories(list_of_sources):
    pass  # [NSGD] 函数体被裁剪

def _commandline_dep_string(cc_args, extra_postargs, pp_opts):
    pass  # [NSGD] 函数体被裁剪


def get_dependencies(sources):
    pass  # [NSGD] 函数体被裁剪

def is_local_src_dir(directory):
    pass  # [NSGD] 函数体被裁剪

def general_source_files(top_path):
    pass  # [NSGD] 函数体被裁剪

def general_source_directories_files(top_path):
    pass  # [NSGD] 函数体被裁剪


def get_ext_source_files(ext):
    pass  # [NSGD] 函数体被裁剪

def get_script_files(scripts):
    pass  # [NSGD] 函数体被裁剪

def get_lib_source_files(lib):
    pass  # [NSGD] 函数体被裁剪

def get_shared_lib_extension(is_python_ext=False):
    pass  # [NSGD] 函数体被裁剪

def get_data_files(data):
    pass  # [NSGD] 函数体被裁剪

def dot_join(*args):
    pass  # [NSGD] 函数体被裁剪

def get_frame(level=0):
    pass  # [NSGD] 函数体被裁剪


######################

class Configuration:
    pass  # [NSGD] 类体被裁剪


def get_cmd(cmdname, _cache={}):
    pass  # [NSGD] 函数体被裁剪

def get_numpy_include_dirs():
    pass  # [NSGD] 函数体被裁剪

def get_npy_pkg_dir():
    pass  # [NSGD] 函数体被裁剪

def get_pkg_info(pkgname, dirs=None):
    pass  # [NSGD] 函数体被裁剪

def get_info(pkgname, dirs=None):
    pass  # [NSGD] 函数体被裁剪

def is_bootstrapping():
    pass  # [NSGD] 函数体被裁剪


#########################

def default_config_dict(name = None, parent_name = None, local_path=None):
    pass  # [NSGD] 函数体被裁剪


def dict_append(d, **kws):
    pass  # [NSGD] 函数体被裁剪

def appendpath(prefix, path):
    pass  # [NSGD] 函数体被裁剪

def generate_config_py(target):
    pass  # [NSGD] 函数体被裁剪

def msvc_version(compiler):
    pass  # [NSGD] 函数体被裁剪

def get_build_architecture():
    pass  # [NSGD] 函数体被裁剪


_cxx_ignore_flags = {'-Werror=implicit-function-declaration', '-std=c99'}


def sanitize_cxx_flags(cxxflags):
    pass  # [NSGD] 函数体被裁剪


def exec_mod_from_location(modname, modfile):
    pass  # [NSGD] 函数体被裁剪
