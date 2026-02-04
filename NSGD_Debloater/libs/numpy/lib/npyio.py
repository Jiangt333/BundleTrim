import os
import re
import functools
import itertools
import warnings
import weakref
import contextlib
import operator
pass  # [NSGD] 闲置引用被裁剪
from collections.abc import Mapping

import numpy as np
from . import format
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import set_array_function_like_doc, set_module
from ._iotools import (
    NameValidator, )
pass  # [NSGD] 闲置引用被裁剪


__all__ = [
    'savetxt', 'loadtxt', 'genfromtxt',
    'recfromtxt', 'recfromcsv', 'load', 'save', 'savez',
    'savez_compressed', 'packbits', 'unpackbits', 'fromregex', 'DataSource'
    ]


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy')


class BagObj:
    pass  # [NSGD] 类体被裁剪


def zipfile_factory(file, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


class NpzFile(Mapping):
    pass  # [NSGD] 类体被裁剪


@set_module('numpy')
def load(file, mmap_mode=None, allow_pickle=False, fix_imports=True,
         encoding='ASCII', *, max_header_size=format._MAX_HEADER_SIZE):
    pass  # [NSGD] 函数体被裁剪


def _save_dispatcher(file, arr, allow_pickle=None, fix_imports=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_save_dispatcher)
def save(file, arr, allow_pickle=True, fix_imports=True):
    pass  # [NSGD] 函数体被裁剪


def _savez_dispatcher(file, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_savez_dispatcher)
def savez(file, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


def _savez_compressed_dispatcher(file, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_savez_compressed_dispatcher)
def savez_compressed(file, *args, **kwds):
    pass  # [NSGD] 函数体被裁剪


def _savez(file, args, kwds, compress, allow_pickle=True, pickle_kwargs=None):
    pass  # [NSGD] 函数体被裁剪


def _ensure_ndmin_ndarray_check_param(ndmin):
    pass  # [NSGD] 函数体被裁剪

def _ensure_ndmin_ndarray(a, *, ndmin: int):
    pass  # [NSGD] 函数体被裁剪


# amount of lines loadtxt reads in one chunk, can be overridden for testing
_loadtxt_chunksize = 50000


def _loadtxt_dispatcher(
        fname, dtype=None, comments=None, delimiter=None,
        converters=None, skiprows=None, usecols=None, unpack=None,
        ndmin=None, encoding=None, max_rows=None, *, like=None):
    pass  # [NSGD] 函数体被裁剪


def _check_nonneg_int(value, name="argument"):
    pass  # [NSGD] 函数体被裁剪


def _preprocess_comments(iterable, comments, encoding):
    pass  # [NSGD] 函数体被裁剪


# The number of rows we read in one go if confronted with a parametric dtype
_loadtxt_chunksize = 50000


def _read(fname, *, delimiter=',', comment='#', quote='"',
          imaginary_unit='j', usecols=None, skiplines=0,
          max_rows=None, converters=None, ndmin=None, unpack=False,
          dtype=np.float64, encoding="bytes"):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def loadtxt(fname, dtype=float, comments='#', delimiter=None,
            converters=None, skiprows=0, usecols=None, unpack=False,
            ndmin=0, encoding='bytes', max_rows=None, *, quotechar=None,
            like=None):
    pass  # [NSGD] 函数体被裁剪


_loadtxt_with_like = array_function_dispatch(
    _loadtxt_dispatcher, use_like=True
)(loadtxt)


def _savetxt_dispatcher(fname, X, fmt=None, delimiter=None, newline=None,
                        header=None, footer=None, comments=None,
                        encoding=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_savetxt_dispatcher)
def savetxt(fname, X, fmt='%.18e', delimiter=' ', newline='\n', header='',
            footer='', comments='# ', encoding=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def fromregex(file, regexp, dtype, encoding=None):
    pass  # [NSGD] 函数体被裁剪


#####--------------------------------------------------------------------------
#---- --- ASCII functions ---
#####--------------------------------------------------------------------------


def _genfromtxt_dispatcher(fname, dtype=None, comments=None, delimiter=None,
                           skip_header=None, skip_footer=None, converters=None,
                           missing_values=None, filling_values=None, usecols=None,
                           names=None, excludelist=None, deletechars=None,
                           replace_space=None, autostrip=None, case_sensitive=None,
                           defaultfmt=None, unpack=None, usemask=None, loose=None,
                           invalid_raise=None, max_rows=None, encoding=None,
                           *, ndmin=None, like=None):
    pass  # [NSGD] 函数体被裁剪


@set_array_function_like_doc
@set_module('numpy')
def genfromtxt(fname, dtype=float, comments='#', delimiter=None,
               skip_header=0, skip_footer=0, converters=None,
               missing_values=None, filling_values=None, usecols=None,
               names=None, excludelist=None,
               deletechars=''.join(sorted(NameValidator.defaultdeletechars)),
               replace_space='_', autostrip=False, case_sensitive=True,
               defaultfmt="f%i", unpack=None, usemask=False, loose=True,
               invalid_raise=True, max_rows=None, encoding='bytes',
               *, ndmin=0, like=None):
    pass  # [NSGD] 函数体被裁剪


_genfromtxt_with_like = array_function_dispatch(
    _genfromtxt_dispatcher, use_like=True
)(genfromtxt)


def recfromtxt(fname, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def recfromcsv(fname, **kwargs):
    pass  # [NSGD] 函数体被裁剪
