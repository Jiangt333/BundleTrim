import itertools
import numpy as np
import numpy.ma as ma
from numpy import ndarray, 
from numpy.ma import MaskedArray
pass  # [NSGD] 闲置引用被裁剪
from numpy.core.overrides import array_function_dispatch
from numpy.lib._iotools import _is_string_like

_check_fill_value = np.ma.core._check_fill_value


__all__ = [
    'append_fields', 'apply_along_fields', 'assign_fields_by_name',
    'drop_fields', 'find_duplicates', 'flatten_descr',
    'get_fieldstructure', 'get_names', 'get_names_flat',
    'join_by', 'merge_arrays', 'rec_append_fields',
    'rec_drop_fields', 'rec_join', 'recursive_fill_fields',
    'rename_fields', 'repack_fields', 'require_fields',
    'stack_arrays', 'structured_to_unstructured', 'unstructured_to_structured',
    ]


def _recursive_fill_fields_dispatcher(input, output):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_recursive_fill_fields_dispatcher)
def recursive_fill_fields(input, output):
    pass  # [NSGD] 函数体被裁剪


def _get_fieldspec(dtype):
    pass  # [NSGD] 函数体被裁剪


def get_names(adtype):
    pass  # [NSGD] 函数体被裁剪


def get_names_flat(adtype):
    pass  # [NSGD] 函数体被裁剪


def flatten_descr(ndtype):
    pass  # [NSGD] 函数体被裁剪


def _zip_dtype(seqarrays, flatten=False):
    pass  # [NSGD] 函数体被裁剪


def _zip_descr(seqarrays, flatten=False):
    pass  # [NSGD] 函数体被裁剪


def get_fieldstructure(adtype, lastname=None, parents=None,):
    pass  # [NSGD] 函数体被裁剪


def _izip_fields_flat(iterable):
    pass  # [NSGD] 函数体被裁剪


def _izip_fields(iterable):
    pass  # [NSGD] 函数体被裁剪


def _izip_records(seqarrays, fill_value=None, flatten=True):
    pass  # [NSGD] 函数体被裁剪


def _fix_output(output, usemask=True, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _fix_defaults(output, defaults=None):
    pass  # [NSGD] 函数体被裁剪


def _merge_arrays_dispatcher(seqarrays, fill_value=None, flatten=None,
                             usemask=None, asrecarray=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_merge_arrays_dispatcher)
def merge_arrays(seqarrays, fill_value=-1, flatten=False,
                 usemask=False, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _drop_fields_dispatcher(base, drop_names, usemask=None, asrecarray=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_drop_fields_dispatcher)
def drop_fields(base, drop_names, usemask=True, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _keep_fields(base, keep_names, usemask=True, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _rec_drop_fields_dispatcher(base, drop_names):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rec_drop_fields_dispatcher)
def rec_drop_fields(base, drop_names):
    pass  # [NSGD] 函数体被裁剪


def _rename_fields_dispatcher(base, namemapper):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rename_fields_dispatcher)
def rename_fields(base, namemapper):
    pass  # [NSGD] 函数体被裁剪


def _append_fields_dispatcher(base, names, data, dtypes=None,
                              fill_value=None, usemask=None, asrecarray=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_append_fields_dispatcher)
def append_fields(base, names, data, dtypes=None,
                  fill_value=-1, usemask=True, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _rec_append_fields_dispatcher(base, names, data, dtypes=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rec_append_fields_dispatcher)
def rec_append_fields(base, names, data, dtypes=None):
    pass  # [NSGD] 函数体被裁剪


def _repack_fields_dispatcher(a, align=None, recurse=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_repack_fields_dispatcher)
def repack_fields(a, align=False, recurse=False):
    pass  # [NSGD] 函数体被裁剪

def _get_fields_and_offsets(dt, offset=0):
    pass  # [NSGD] 函数体被裁剪


def _structured_to_unstructured_dispatcher(arr, dtype=None, copy=None,
                                           casting=None):
    pass  # [NSGD] 函数体被裁剪

@array_function_dispatch(_structured_to_unstructured_dispatcher)
def structured_to_unstructured(arr, dtype=None, copy=False, casting='unsafe'):
    pass  # [NSGD] 函数体被裁剪


def _unstructured_to_structured_dispatcher(arr, dtype=None, names=None,
                                           align=None, copy=None, casting=None):
    pass  # [NSGD] 函数体被裁剪

@array_function_dispatch(_unstructured_to_structured_dispatcher)
def unstructured_to_structured(arr, dtype=None, names=None, align=False,
                               copy=False, casting='unsafe'):
    pass  # [NSGD] 函数体被裁剪

def _apply_along_fields_dispatcher(func, arr):
    pass  # [NSGD] 函数体被裁剪

@array_function_dispatch(_apply_along_fields_dispatcher)
def apply_along_fields(func, arr):
    pass  # [NSGD] 函数体被裁剪

def _assign_fields_by_name_dispatcher(dst, src, zero_unassigned=None):
    pass  # [NSGD] 函数体被裁剪

@array_function_dispatch(_assign_fields_by_name_dispatcher)
def assign_fields_by_name(dst, src, zero_unassigned=True):
    pass  # [NSGD] 函数体被裁剪

def _require_fields_dispatcher(array, required_dtype):
    pass  # [NSGD] 函数体被裁剪

@array_function_dispatch(_require_fields_dispatcher)
def require_fields(array, required_dtype):
    pass  # [NSGD] 函数体被裁剪


def _stack_arrays_dispatcher(arrays, defaults=None, usemask=None,
                             asrecarray=None, autoconvert=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_stack_arrays_dispatcher)
def stack_arrays(arrays, defaults=None, usemask=True, asrecarray=False,
                 autoconvert=False):
    pass  # [NSGD] 函数体被裁剪


def _find_duplicates_dispatcher(
        a, key=None, ignoremask=None, return_index=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_find_duplicates_dispatcher)
def find_duplicates(a, key=None, ignoremask=True, return_index=False):
    pass  # [NSGD] 函数体被裁剪


def _join_by_dispatcher(
        key, r1, r2, jointype=None, r1postfix=None, r2postfix=None,
        defaults=None, usemask=None, asrecarray=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_join_by_dispatcher)
def join_by(key, r1, r2, jointype='inner', r1postfix='1', r2postfix='2',
            defaults=None, usemask=True, asrecarray=False):
    pass  # [NSGD] 函数体被裁剪


def _rec_join_dispatcher(
        key, r1, r2, jointype=None, r1postfix=None, r2postfix=None,
        defaults=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_rec_join_dispatcher)
def rec_join(key, r1, r2, jointype='inner', r1postfix='1', r2postfix='2',
             defaults=None):
    pass  # [NSGD] 函数体被裁剪
