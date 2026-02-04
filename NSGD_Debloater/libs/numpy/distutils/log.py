# Colored log
import sys
pass  # [NSGD] 闲置引用被裁剪
from distutils.log import Log as old_Log
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


def _fix_args(args,flag=1):
    pass  # [NSGD] 函数体被裁剪


class Log(old_Log):
    pass  # [NSGD] 类体被裁剪


_global_log.__class__ = Log

good = _global_log.good

def set_threshold(level, force=False):
    pass  # [NSGD] 函数体被裁剪

def get_threshold():
    pass  # [NSGD] 函数体被裁剪

def set_verbosity(v, force=False):
    pass  # [NSGD] 函数体被裁剪


_global_color_map = {
    DEBUG:cyan_text,
    INFO:default_text,
    WARN:red_text,
    ERROR:red_text,
    FATAL:red_text
}

# don't use INFO,.. flags in set_verbosity, these flags are for set_threshold.
set_verbosity(0, force=True)


_error = error
_warn = warn
_info = info
_debug = debug


def error(msg, *a, **kw):
    pass  # [NSGD] 函数体被裁剪


def warn(msg, *a, **kw):
    pass  # [NSGD] 函数体被裁剪


def info(msg, *a, **kw):
    pass  # [NSGD] 函数体被裁剪


def debug(msg, *a, **kw):
    pass  # [NSGD] 函数体被裁剪
