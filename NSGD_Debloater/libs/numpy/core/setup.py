import os
import sys
import sysconfig
import pickle
import copy
import warnings
import textwrap
import glob
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

# Set to True to enable relaxed strides checking. This (mostly) means
# that `strides[dim]` is ignored if `shape[dim] == 1` when setting flags.
NPY_RELAXED_STRIDES_CHECKING = (os.environ.get('NPY_RELAXED_STRIDES_CHECKING', "1") != "0")
pass  # [NSGD] 未执行If逻辑

# Put NPY_RELAXED_STRIDES_DEBUG=1 in the environment if you want numpy to use a
# bogus value for affected strides in order to help smoke out bad stride usage
# when relaxed stride checking is enabled.
NPY_RELAXED_STRIDES_DEBUG = (os.environ.get('NPY_RELAXED_STRIDES_DEBUG', "0") != "0")
NPY_RELAXED_STRIDES_DEBUG = NPY_RELAXED_STRIDES_DEBUG and NPY_RELAXED_STRIDES_CHECKING

# Set NPY_DISABLE_SVML=1 in the environment to disable the vendored SVML
# library. This option only has significance on a Linux x86_64 host and is most
# useful to avoid improperly requiring SVML when cross compiling.
NPY_DISABLE_SVML = (os.environ.get('NPY_DISABLE_SVML', "0") == "1")

# XXX: ugly, we use a class to avoid calling twice some expensive functions in
# config.h/numpyconfig.h. I don't see a better way because distutils force
# config.h generation inside an Extension class, and as such sharing
# configuration information between extensions is not easy.
# Using a pickled-based memoize does not work because config_cmd is an instance
# method, which cPickle does not like.
#
# Use pickle in all cases, as cPickle is gone in python3 and the difference
# in time is only in build. -- Charles Harris, 2013-03-30

class CallOnceOnly:
    pass  # [NSGD] 类体被裁剪

def can_link_svml():
    pass  # [NSGD] 函数体被裁剪

def check_svml_submodule(svmlpath):
    pass  # [NSGD] 函数体被裁剪

def pythonlib_dir():
    pass  # [NSGD] 函数体被裁剪

def is_npy_no_signal():
    pass  # [NSGD] 函数体被裁剪

def is_npy_no_smp():
    pass  # [NSGD] 函数体被裁剪

def win32_checks(deflist):
    pass  # [NSGD] 函数体被裁剪

def check_math_capabilities(config, ext, moredefs, mathlibs):
    pass  # [NSGD] 函数体被裁剪

def check_complex(config, mathlibs):
    pass  # [NSGD] 函数体被裁剪

def check_ieee_macros(config):
    pass  # [NSGD] 函数体被裁剪

def check_types(config_cmd, ext, build_dir):
    pass  # [NSGD] 函数体被裁剪

def check_mathlib(config_cmd):
    pass  # [NSGD] 函数体被裁剪


def visibility_define(config):
    pass  # [NSGD] 函数体被裁剪

def configuration(parent_package='',top_path=None):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
