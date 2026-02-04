import collections.abc
import contextlib
import contextvars

from .overrides import set_module
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = [
    "seterr", "geterr", "setbufsize", "getbufsize", "seterrcall", "geterrcall",
    "errstate", '_no_nep50_warning'
]

_errdict = {"ignore": ERR_IGNORE,
            "warn": ERR_WARN,
            "raise": ERR_RAISE,
            "call": ERR_CALL,
            "print": ERR_PRINT,
            "log": ERR_LOG}

_errdict_rev = {value: key for key, value in _errdict.items()}


@set_module('numpy')
def seterr(all=None, divide=None, over=None, under=None, invalid=None):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def geterr():
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def setbufsize(size):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def getbufsize():
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def seterrcall(func):
    pass  # [NSGD] 函数体被裁剪


@set_module('numpy')
def geterrcall():
    pass  # [NSGD] 函数体被裁剪


class _unspecified:
    pass  # [NSGD] 类体被裁剪


_Unspecified = _unspecified()


@set_module('numpy')
class errstate(contextlib.ContextDecorator):
    pass  # [NSGD] 类体被裁剪


def _setdef():
    pass  # [NSGD] 函数体被裁剪


# set the default values
_setdef()


NO_NEP50_WARNING = contextvars.ContextVar("_no_nep50_warning", default=False)

@set_module('numpy')
@contextlib.contextmanager
def _no_nep50_warning():
    pass  # [NSGD] 函数体被裁剪
