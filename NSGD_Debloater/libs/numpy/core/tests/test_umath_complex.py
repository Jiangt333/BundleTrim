import sys
import platform
import pytest

import numpy as np
# import the c-extension module directly since _arg is not exported via umath
import numpy.core._multiarray_umath as ncu
pass  # [NSGD] 闲置引用被裁剪

# TODO: branch cuts (use Pauli code)
# TODO: conj 'symmetry'
# TODO: FPU exceptions

# At least on Windows the results of many complex functions are not conforming
# to the C99 standard. See ticket 1574.
# Ditto for Solaris (ticket 1642) and OS X on PowerPC.
#FIXME: this will probably change when we require full C99 campatibility
with np.errstate(all='ignore'):
    functions_seem_flaky = ((np.exp(complex(np.inf, 0)).imag != 0)
                            or (np.log(complex(np.NZERO, 0)).imag != np.pi))
# TODO: replace with a check on whether platform-provided C99 funcs are used
xfail_complex_tests = (not sys.platform.startswith('linux') or functions_seem_flaky)

# TODO This can be xfail when the generator functions are got rid of.
platform_skip = pytest.mark.skipif(xfail_complex_tests,
                                   reason="Inadequate C99 complex support")



class TestCexp:
    pass  # [NSGD] 类体被裁剪

class TestClog:
    pass  # [NSGD] 类体被裁剪


class TestCsqrt:
    pass  # [NSGD] 类体被裁剪

class TestCpow:
    pass  # [NSGD] 类体被裁剪

class TestCabs:
    pass  # [NSGD] 类体被裁剪

class TestCarg:
    pass  # [NSGD] 类体被裁剪


def check_real_value(f, x1, y1, x, exact=True):
    pass  # [NSGD] 函数体被裁剪


def check_complex_value(f, x1, y1, x2, y2, exact=True):
    pass  # [NSGD] 函数体被裁剪

class TestSpecialComplexAVX:
    pass  # [NSGD] 类体被裁剪

class TestComplexAbsoluteAVX:
    pass  # [NSGD] 类体被裁剪

# Testcase taken as is from https://github.com/numpy/numpy/issues/16660
class TestComplexAbsoluteMixedDTypes:
    pass  # [NSGD] 类体被裁剪
