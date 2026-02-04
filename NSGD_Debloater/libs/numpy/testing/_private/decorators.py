import collections.abc
import warnings

from .utils import SkipTest, assert_warns, 

__all__ = ['slow', 'setastest', 'skipif', 'knownfailureif', 'deprecated',
           'parametrize', '_needs_refcount',]


def slow(t):
    pass  # [NSGD] 函数体被裁剪

def setastest(tf=True):
    pass  # [NSGD] 函数体被裁剪

def skipif(skip_condition, msg=None):
    pass  # [NSGD] 函数体被裁剪


def knownfailureif(fail_condition, msg=None):
    pass  # [NSGD] 函数体被裁剪

def deprecated(conditional=True):
    pass  # [NSGD] 函数体被裁剪


def parametrize(vars, input):
    pass  # [NSGD] 函数体被裁剪

_needs_refcount = skipif(not HAS_REFCOUNT, "python has no sys.getrefcount")
