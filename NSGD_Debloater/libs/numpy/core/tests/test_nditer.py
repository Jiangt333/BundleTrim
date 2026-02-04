import sys
import pytest

import textwrap
import subprocess

import numpy as np
import numpy.core._multiarray_tests as _multiarray_tests
pass  # [NSGD] 闲置引用被裁剪
from numpy.testing import (
    IS_WASM, HAS_REFCOUNT, )


def iter_multi_index(i):
    pass  # [NSGD] 函数体被裁剪

def iter_indices(i):
    pass  # [NSGD] 函数体被裁剪

def iter_iterindices(i):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
def test_iter_refcount():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order():
    pass  # [NSGD] 函数体被裁剪

def test_iter_c_order():
    pass  # [NSGD] 函数体被裁剪

def test_iter_f_order():
    pass  # [NSGD] 函数体被裁剪

def test_iter_c_or_f_order():
    pass  # [NSGD] 函数体被裁剪

def test_nditer_multi_index_set():
    pass  # [NSGD] 函数体被裁剪
@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
def test_nditer_multi_index_set_refcount():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_multi_index_1d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_multi_index_2d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_multi_index_3d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_c_index_1d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_c_index_2d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_c_index_3d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_f_index_1d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_f_index_2d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_best_order_f_index_3d():
    pass  # [NSGD] 函数体被裁剪

def test_iter_no_inner_full_coalesce():
    pass  # [NSGD] 函数体被裁剪

def test_iter_no_inner_dim_coalescing():
    pass  # [NSGD] 函数体被裁剪

def test_iter_dim_coalescing():
    pass  # [NSGD] 函数体被裁剪

def test_iter_broadcasting():
    pass  # [NSGD] 函数体被裁剪

def test_iter_itershape():
    pass  # [NSGD] 函数体被裁剪

def test_iter_broadcasting_errors():
    pass  # [NSGD] 函数体被裁剪

def test_iter_flags_errors():
    pass  # [NSGD] 函数体被裁剪

def test_iter_slice():
    pass  # [NSGD] 函数体被裁剪

def test_iter_assign_mapping():
    pass  # [NSGD] 函数体被裁剪

def test_iter_nbo_align_contig():
    pass  # [NSGD] 函数体被裁剪

def test_iter_array_cast():
    pass  # [NSGD] 函数体被裁剪

def test_iter_array_cast_errors():
    pass  # [NSGD] 函数体被裁剪

def test_iter_scalar_cast():
    pass  # [NSGD] 函数体被裁剪

def test_iter_scalar_cast_errors():
    pass  # [NSGD] 函数体被裁剪

def test_iter_object_arrays_basic():
    pass  # [NSGD] 函数体被裁剪

def test_iter_object_arrays_conversions():
    pass  # [NSGD] 函数体被裁剪

def test_iter_common_dtype():
    pass  # [NSGD] 函数体被裁剪

def test_iter_copy_if_overlap():
    pass  # [NSGD] 函数体被裁剪

def test_iter_op_axes():
    pass  # [NSGD] 函数体被裁剪

def test_iter_op_axes_errors():
    pass  # [NSGD] 函数体被裁剪

def test_iter_copy():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", np.typecodes["All"])
@pytest.mark.parametrize("loop_dtype", np.typecodes["All"])
@pytest.mark.filterwarnings("ignore::numpy.ComplexWarning")
def test_iter_copy_casts(dtype, loop_dtype):
    pass  # [NSGD] 函数体被裁剪


def test_iter_copy_casts_structured():
    pass  # [NSGD] 函数体被裁剪


def test_iter_allocate_output_simple():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_buffered_readwrite():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_itorder():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_opaxes():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_types_promotion():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_types_byte_order():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_types_scalar():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_subtype():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocate_output_errors():
    pass  # [NSGD] 函数体被裁剪

def test_all_allocated():
    pass  # [NSGD] 函数体被裁剪

def test_iter_remove_axis():
    pass  # [NSGD] 函数体被裁剪

def test_iter_remove_multi_index_inner_loop():
    pass  # [NSGD] 函数体被裁剪

def test_iter_iterindex():
    pass  # [NSGD] 函数体被裁剪

def test_iter_iterrange():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering():
    pass  # [NSGD] 函数体被裁剪

def test_iter_write_buffering():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_delayed_alloc():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffered_cast_simple():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffered_cast_byteswapped():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffered_cast_byteswapped_complex():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffered_cast_structured_type():
    pass  # [NSGD] 函数体被裁剪


def test_iter_buffered_cast_structured_type_failure_with_cleanup():
    pass  # [NSGD] 函数体被裁剪


def test_buffered_cast_error_paths():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(IS_WASM, reason="Cannot start subprocess")
@pytest.mark.skipif(not HAS_REFCOUNT, reason="PyPy seems to not hit this.")
def test_buffered_cast_error_paths_unraisable():
    pass  # [NSGD] 函数体被裁剪


def test_iter_buffered_cast_subarray():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_badwriteback():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_string():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_growinner():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.slow
def test_iter_buffered_reduce_reuse():
    pass  # [NSGD] 函数体被裁剪


def test_iter_no_broadcast():
    pass  # [NSGD] 函数体被裁剪


class TestIterNested:
    pass  # [NSGD] 类体被裁剪

def test_iter_reduction_error():
    pass  # [NSGD] 函数体被裁剪

def test_iter_reduction():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_reduction():
    pass  # [NSGD] 函数体被裁剪

def test_iter_buffering_reduction_reuse_reduce_loops():
    pass  # [NSGD] 函数体被裁剪

def test_iter_writemasked_badinput():
    pass  # [NSGD] 函数体被裁剪


def _is_buffered(iterator):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("a",
        [np.zeros((3,), dtype='f8'),
         np.zeros((9876, 3*5), dtype='f8')[::2, :],
         np.zeros((4, 312, 124, 3), dtype='f8')[::2, :, ::2, :],
         # Also test with the last dimension strided (so it does not fit if
         # there is repeated access)
         np.zeros((9,), dtype='f8')[::3],
         np.zeros((9876, 3*10), dtype='f8')[::2, ::5],
         np.zeros((4, 312, 124, 3), dtype='f8')[::2, :, ::2, ::-1]])
def test_iter_writemasked(a):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(["mask", "mask_axes"], [
        # Allocated operand (only broadcasts with -1)
        (None, [-1, 0]),
        # Reduction along the first dimension (with and without op_axes)
        (np.zeros((1, 4), dtype="bool"), [0, 1]),
        (np.zeros((1, 4), dtype="bool"), None),
        # Test 0-D and -1 op_axes
        (np.zeros(4, dtype="bool"), [-1, 0]),
        (np.zeros((), dtype="bool"), [-1, -1]),
        (np.zeros((), dtype="bool"), None)])
def test_iter_writemasked_broadcast_error(mask, mask_axes):
    pass  # [NSGD] 函数体被裁剪


def test_iter_writemasked_decref():
    pass  # [NSGD] 函数体被裁剪


def test_iter_non_writable_attribute_deletion():
    pass  # [NSGD] 函数体被裁剪


def test_iter_writable_attribute_deletion():
    pass  # [NSGD] 函数体被裁剪


def test_iter_element_deletion():
    pass  # [NSGD] 函数体被裁剪

def test_iter_allocated_array_dtypes():
    pass  # [NSGD] 函数体被裁剪


def test_0d_iter():
    pass  # [NSGD] 函数体被裁剪

def test_object_iter_cleanup():
    pass  # [NSGD] 函数体被裁剪

def test_object_iter_cleanup_reduce():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("arr", [
        np.ones((8000, 4, 2), dtype=object)[:, ::2, :],
        np.ones((8000, 4, 2), dtype=object, order="F")[:, ::2, :],
        np.ones((8000, 4, 2), dtype=object)[:, ::2, :].copy("F")])
def test_object_iter_cleanup_large_reduce(arr):
    pass  # [NSGD] 函数体被裁剪

def test_iter_too_large():
    pass  # [NSGD] 函数体被裁剪


def test_iter_too_large_with_multiindex():
    pass  # [NSGD] 函数体被裁剪

def test_writebacks():
    pass  # [NSGD] 函数体被裁剪

def test_close_equivalent():
    pass  # [NSGD] 函数体被裁剪

def test_close_raises():
    pass  # [NSGD] 函数体被裁剪

def test_close_parameters():
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
def test_warn_noclose():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(sys.version_info[:2] == (3, 9) and sys.platform == "win32",
                    reason="Errors with Python 3.9 on Windows")
@pytest.mark.parametrize(["in_dtype", "buf_dtype"],
        [("i", "O"), ("O", "i"),  # most simple cases
         ("i,O", "O,O"),  # structured partially only copying O
         ("O,i", "i,O"),  # structured casting to and from O
         ])
@pytest.mark.parametrize("steps", [1, 2, 3])
def test_partial_iteration_cleanup(in_dtype, buf_dtype, steps):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
@pytest.mark.parametrize(["in_dtype", "buf_dtype"],
         [("O", "i"),  # most simple cases
          ("O,i", "i,O"),  # structured casting to and from O
          ])
def test_partial_iteration_error(in_dtype, buf_dtype):
    pass  # [NSGD] 函数体被裁剪


def test_debug_print(capfd):
    pass  # [NSGD] 函数体被裁剪
