import re
import os
import sys
import warnings
import platform
import tempfile
import hashlib
import base64
import subprocess
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from numpy.distutils.fcompiler import FCompiler
pass  # [NSGD] 闲置引用被裁剪

compilers = ['GnuFCompiler', 'Gnu95FCompiler']

TARGET_R = re.compile(r"Target: ([a-zA-Z0-9_\-]*)")

# XXX: handle cross compilation


def is_win64():
    pass  # [NSGD] 函数体被裁剪


class GnuFCompiler(FCompiler):
    pass  # [NSGD] 类体被裁剪


class Gnu95FCompiler(GnuFCompiler):
    pass  # [NSGD] 类体被裁剪


def _can_target(cmd, arch):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
