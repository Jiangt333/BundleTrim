import numpy as np
import numpy.core._multiarray_tests as _multiarray_tests

def iter_multi_index(i):
    pass

def iter_indices(i):
    pass

def iter_iterindices(i):
    pass

def test_iter_refcount():
    pass

def test_iter_best_order():
    pass

def test_iter_c_order():
    pass

def test_iter_f_order():
    pass

def test_iter_c_or_f_order():
    pass

def test_nditer_multi_index_set():
    pass

def test_nditer_multi_index_set_refcount():
    pass

def test_iter_best_order_multi_index_1d():
    pass

def test_iter_best_order_multi_index_2d():
    pass

def test_iter_best_order_multi_index_3d():
    pass

def test_iter_best_order_c_index_1d():
    pass

def test_iter_best_order_c_index_2d():
    pass

def test_iter_best_order_c_index_3d():
    pass

def test_iter_best_order_f_index_1d():
    pass

def test_iter_best_order_f_index_2d():
    pass

def test_iter_best_order_f_index_3d():
    pass

def test_iter_no_inner_full_coalesce():
    pass

def test_iter_no_inner_dim_coalescing():
    pass

def test_iter_dim_coalescing():
    pass

def test_iter_broadcasting():
    pass

def test_iter_itershape():
    pass

def test_iter_broadcasting_errors():
    pass

def test_iter_flags_errors():
    pass

def test_iter_slice():
    pass

def test_iter_assign_mapping():
    pass

def test_iter_nbo_align_contig():
    pass

def test_iter_array_cast():
    pass

def test_iter_array_cast_errors():
    pass

def test_iter_scalar_cast():
    pass

def test_iter_scalar_cast_errors():
    pass

def test_iter_object_arrays_basic():
    pass

def test_iter_object_arrays_conversions():
    pass

def test_iter_common_dtype():
    pass

def test_iter_copy_if_overlap():
    pass

def test_iter_op_axes():
    pass

def test_iter_op_axes_errors():
    pass

def test_iter_copy():
    pass

def test_iter_copy_casts(dtype, loop_dtype):
    pass

def test_iter_copy_casts_structured():
    pass

def test_iter_allocate_output_simple():
    pass

def test_iter_allocate_output_buffered_readwrite():
    pass

def test_iter_allocate_output_itorder():
    pass

def test_iter_allocate_output_opaxes():
    pass

def test_iter_allocate_output_types_promotion():
    pass

def test_iter_allocate_output_types_byte_order():
    pass

def test_iter_allocate_output_types_scalar():
    pass

def test_iter_allocate_output_subtype():
    pass

def test_iter_allocate_output_errors():
    pass

def test_all_allocated():
    pass

def test_iter_remove_axis():
    pass

def test_iter_remove_multi_index_inner_loop():
    pass

def test_iter_iterindex():
    pass

def test_iter_iterrange():
    pass

def test_iter_buffering():
    pass

def test_iter_write_buffering():
    pass

def test_iter_buffering_delayed_alloc():
    pass

def test_iter_buffered_cast_simple():
    pass

def test_iter_buffered_cast_byteswapped():
    pass

def test_iter_buffered_cast_byteswapped_complex():
    pass

def test_iter_buffered_cast_structured_type():
    pass

def test_iter_buffered_cast_structured_type_failure_with_cleanup():
    pass

def test_buffered_cast_error_paths():
    pass

def test_buffered_cast_error_paths_unraisable():
    pass

def test_iter_buffered_cast_subarray():
    pass

def test_iter_buffering_badwriteback():
    pass

def test_iter_buffering_string():
    pass

def test_iter_buffering_growinner():
    pass

def test_iter_buffered_reduce_reuse():
    pass

def test_iter_no_broadcast():
    pass

class TestIterNested:
    pass

def test_iter_reduction_error():
    pass

def test_iter_reduction():
    pass

def test_iter_buffering_reduction():
    pass

def test_iter_buffering_reduction_reuse_reduce_loops():
    pass

def test_iter_writemasked_badinput():
    pass

def _is_buffered(iterator):
    pass

def test_iter_writemasked(a):
    pass

def test_iter_writemasked_broadcast_error(mask, mask_axes):
    pass

def test_iter_writemasked_decref():
    pass

def test_iter_non_writable_attribute_deletion():
    pass

def test_iter_writable_attribute_deletion():
    pass

def test_iter_element_deletion():
    pass

def test_iter_allocated_array_dtypes():
    pass

def test_0d_iter():
    pass

def test_object_iter_cleanup():
    pass

def test_object_iter_cleanup_reduce():
    pass

def test_object_iter_cleanup_large_reduce(arr):
    pass

def test_iter_too_large():
    pass

def test_iter_too_large_with_multiindex():
    pass

def test_writebacks():
    pass

def test_close_equivalent():
    pass

def test_close_raises():
    pass

def test_close_parameters():
    pass

def test_warn_noclose():
    pass

def test_partial_iteration_cleanup(in_dtype, buf_dtype, steps):
    pass

def test_partial_iteration_error(in_dtype, buf_dtype):
    pass

def test_debug_print(capfd):
    pass