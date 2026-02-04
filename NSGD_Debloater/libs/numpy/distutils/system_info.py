#!/usr/bin/env python3
import sys
import os
import re
import copy
import warnings
import subprocess
import textwrap
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
# It seems that some people are importing ConfigParser from here so is
# good to keep its class name. Use of RawConfigParser is needed in
# order to be able to load path names with percent in them, like
# `feature%2Fcool` which is common on git flow branch names.

from distutils.errors import DistutilsError
pass  # [NSGD] 闲置引用被裁剪
import sysconfig
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
import distutils.ccompiler
import tempfile
import shutil

__all__ = ['system_info']

# Determine number of bits
import platform
_bits = {'32bit': 32, '64bit': 64}
platform_bits = _bits[platform.architecture()[0]]


global_compiler = None

def customized_ccompiler():
    pass  # [NSGD] 函数体被裁剪


def _c_string_literal(s):
    pass  # [NSGD] 函数体被裁剪


def libpaths(paths, bits):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
pass  # [NSGD] 未执行If逻辑

default_lib_dirs = [_m for _m in default_lib_dirs if os.path.isdir(_m)]
default_runtime_dirs = [_m for _m in default_runtime_dirs if os.path.isdir(_m)]
default_include_dirs = [_m for _m in default_include_dirs if os.path.isdir(_m)]
default_src_dirs = [_m for _m in default_src_dirs if os.path.isdir(_m)]

so_ext = get_shared_lib_extension()


def get_standard_file(fname):
    pass  # [NSGD] 函数体被裁剪


def _parse_env_order(base_order, env):
    pass  # [NSGD] 函数体被裁剪


def get_info(name, notfound_action=0):
    pass  # [NSGD] 函数体被裁剪


class NotFoundError(DistutilsError):
    pass  # [NSGD] 类体被裁剪


class AliasedOptionError(DistutilsError):
    pass  # [NSGD] 类体被裁剪


class AtlasNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class FlameNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class LapackNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class LapackSrcNotFoundError(LapackNotFoundError):
    pass  # [NSGD] 类体被裁剪


class LapackILP64NotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪

class BlasOptNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪

class BlasNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪

class BlasILP64NotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪

class BlasSrcNotFoundError(BlasNotFoundError):
    pass  # [NSGD] 类体被裁剪


class FFTWNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class DJBFFTNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class NumericNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class X11NotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class UmfpackNotFoundError(NotFoundError):
    pass  # [NSGD] 类体被裁剪


class system_info:
    pass  # [NSGD] 类体被裁剪


class fft_opt_info(system_info):
    pass  # [NSGD] 类体被裁剪


class fftw_info(system_info):
    pass  # [NSGD] 类体被裁剪


class fftw2_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class fftw3_info(fftw_info):
    pass  # [NSGD] 类体被裁剪
class fftw3_armpl_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class dfftw_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class sfftw_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class fftw_threads_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class dfftw_threads_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class sfftw_threads_info(fftw_info):
    pass  # [NSGD] 类体被裁剪


class djbfft_info(system_info):
    pass  # [NSGD] 类体被裁剪


class mkl_info(system_info):
    pass  # [NSGD] 类体被裁剪


class lapack_mkl_info(mkl_info):
    pass  # [NSGD] 类体被裁剪


class blas_mkl_info(mkl_info):
    pass  # [NSGD] 类体被裁剪


class armpl_info(system_info):
    pass  # [NSGD] 类体被裁剪

class lapack_armpl_info(armpl_info):
    pass  # [NSGD] 类体被裁剪

class blas_armpl_info(armpl_info):
    pass  # [NSGD] 类体被裁剪


class atlas_info(system_info):
    pass  # [NSGD] 类体被裁剪


class atlas_blas_info(atlas_info):
    pass  # [NSGD] 类体被裁剪


class atlas_threads_info(atlas_info):
    pass  # [NSGD] 类体被裁剪


class atlas_blas_threads_info(atlas_blas_info):
    pass  # [NSGD] 类体被裁剪


class lapack_atlas_info(atlas_info):
    pass  # [NSGD] 类体被裁剪


class lapack_atlas_threads_info(atlas_threads_info):
    pass  # [NSGD] 类体被裁剪


class atlas_3_10_info(atlas_info):
    pass  # [NSGD] 类体被裁剪


class atlas_3_10_blas_info(atlas_3_10_info):
    pass  # [NSGD] 类体被裁剪


class atlas_3_10_threads_info(atlas_3_10_info):
    pass  # [NSGD] 类体被裁剪


class atlas_3_10_blas_threads_info(atlas_3_10_blas_info):
    pass  # [NSGD] 类体被裁剪


class lapack_atlas_3_10_info(atlas_3_10_info):
    pass  # [NSGD] 类体被裁剪


class lapack_atlas_3_10_threads_info(atlas_3_10_threads_info):
    pass  # [NSGD] 类体被裁剪


class lapack_info(system_info):
    pass  # [NSGD] 类体被裁剪


class lapack_src_info(system_info):
    pass  # [NSGD] 类体被裁剪

atlas_version_c_text = r'''
/* This file is generated from numpy/distutils/system_info.py */
void ATL_buildinfo(void);
int main(void) {
  ATL_buildinfo();
  return 0;
}
'''

_cached_atlas_version = {}


def get_atlas_version(**config):
    pass  # [NSGD] 函数体被裁剪


class lapack_opt_info(system_info):
    pass  # [NSGD] 类体被裁剪


class _ilp64_opt_info_mixin:
    pass  # [NSGD] 类体被裁剪


class lapack_ilp64_opt_info(lapack_opt_info, _ilp64_opt_info_mixin):
    pass  # [NSGD] 类体被裁剪


class lapack_ilp64_plain_opt_info(lapack_ilp64_opt_info):
    pass  # [NSGD] 类体被裁剪


class lapack64__opt_info(lapack_ilp64_opt_info):
    pass  # [NSGD] 类体被裁剪


class blas_opt_info(system_info):
    pass  # [NSGD] 类体被裁剪


class blas_ilp64_opt_info(blas_opt_info, _ilp64_opt_info_mixin):
    pass  # [NSGD] 类体被裁剪


class blas_ilp64_plain_opt_info(blas_ilp64_opt_info):
    pass  # [NSGD] 类体被裁剪


class blas64__opt_info(blas_ilp64_opt_info):
    pass  # [NSGD] 类体被裁剪


class cblas_info(system_info):
    pass  # [NSGD] 类体被裁剪


class blas_info(system_info):
    pass  # [NSGD] 类体被裁剪


class openblas_info(blas_info):
    pass  # [NSGD] 类体被裁剪

class openblas_lapack_info(openblas_info):
    pass  # [NSGD] 类体被裁剪

class openblas_clapack_info(openblas_lapack_info):
    pass  # [NSGD] 类体被裁剪

class openblas_ilp64_info(openblas_info):
    pass  # [NSGD] 类体被裁剪

class openblas_ilp64_lapack_info(openblas_ilp64_info):
    pass  # [NSGD] 类体被裁剪

class openblas64__info(openblas_ilp64_info):
    pass  # [NSGD] 类体被裁剪

class openblas64__lapack_info(openblas_ilp64_lapack_info, openblas64__info):
    pass  # [NSGD] 类体被裁剪

class blis_info(blas_info):
    pass  # [NSGD] 类体被裁剪


class flame_info(system_info):
    pass  # [NSGD] 类体被裁剪


class accelerate_info(system_info):
    pass  # [NSGD] 类体被裁剪

class blas_src_info(system_info):
    pass  # [NSGD] 类体被裁剪


class x11_info(system_info):
    pass  # [NSGD] 类体被裁剪


class _numpy_info(system_info):
    pass  # [NSGD] 类体被裁剪


class numarray_info(_numpy_info):
    pass  # [NSGD] 类体被裁剪


class Numeric_info(_numpy_info):
    pass  # [NSGD] 类体被裁剪


class numpy_info(_numpy_info):
    pass  # [NSGD] 类体被裁剪


class numerix_info(system_info):
    pass  # [NSGD] 类体被裁剪


class f2py_info(system_info):
    pass  # [NSGD] 类体被裁剪


class boost_python_info(system_info):
    pass  # [NSGD] 类体被裁剪


class agg2_info(system_info):
    pass  # [NSGD] 类体被裁剪


class _pkg_config_info(system_info):
    pass  # [NSGD] 类体被裁剪


class wx_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gdk_pixbuf_xlib_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gdk_pixbuf_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gdk_x11_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gdk_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gdk_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gtkp_x11_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class gtkp_2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class xft_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class freetype2_info(_pkg_config_info):
    pass  # [NSGD] 类体被裁剪


class amd_info(system_info):
    pass  # [NSGD] 类体被裁剪


class umfpack_info(system_info):
    pass  # [NSGD] 类体被裁剪


def combine_paths(*args, **kws):
    pass  # [NSGD] 函数体被裁剪

language_map = {'c': 0, 'c++': 1, 'f77': 2, 'f90': 3}
inv_language_map = {0: 'c', 1: 'c++', 2: 'f77', 3: 'f90'}


def dict_append(d, **kws):
    pass  # [NSGD] 函数体被裁剪


def parseCmdLine(argv=(None,)):
    pass  # [NSGD] 函数体被裁剪


def show_all(argv=None):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
