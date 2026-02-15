import ctypes as ct
import numpy as np
import numpy.core._umath_tests as umt
import numpy.linalg._umath_linalg as uml
import numpy.core._operand_flag_tests as opflag_tests
import numpy.core._rational_tests as _rational_tests

class TestUfuncKwargs:
    pass

class TestUfuncGenericLoops:
    pass

def _pickleable_module_global():
    pass

class TestUfunc:
    pass

def test_ufunc_types(ufunc):
    pass

def test_ufunc_noncontiguous(ufunc):
    pass

def test_ufunc_warn_with_nan(ufunc):
    pass

def test_ufunc_out_casterrors():
    pass

def test_ufunc_input_casterrors(bad_offset):
    pass

def test_ufunc_input_floatingpoint_error(bad_offset):
    pass

def test_trivial_loop_invalid_cast():
    pass

def test_reduce_casterrors(offset):
    pass

def test_ufunc_methods_floaterrors(method):
    pass

def _check_neg_zero(value):
    pass

def test_addition_negative_zero(dtype):
    pass

def test_addition_reduce_negative_zero(dtype, use_initial):
    pass

class TestLowlevelAPIAccess:
    pass