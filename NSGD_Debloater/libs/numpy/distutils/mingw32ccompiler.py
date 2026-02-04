import os
import platform
import sys
import subprocess
import re
import textwrap

# Overwrite certain distutils.ccompiler functions:
import numpy.distutils.ccompiler  # noqa: F401
pass  # [NSGD] 闲置引用被裁剪
# NT stuff
# 1. Make sure libpython<version>.a exists for gcc.  If not, build it.
# 2. Force windows to use gcc (we're struggling with MSVC and g77 support)
#    --> this is done in numpy/distutils/ccompiler.py
# 3. Force windows to use g77

import distutils.cygwinccompiler
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

def get_msvcr_replacement():
    pass  # [NSGD] 函数体被裁剪


# Useful to generate table of symbols from a dll
_START = re.compile(r'\[Ordinal/Name Pointer\] Table')
_TABLE = re.compile(r'^\s+\[([\s*[0-9]*)\] ([a-zA-Z0-9_]*)')

# the same as cygwin plus some additional parameters
class Mingw32CCompiler(distutils.cygwinccompiler.CygwinCCompiler):
    pass  # [NSGD] 类体被裁剪


def find_python_dll():
    pass  # [NSGD] 函数体被裁剪

def dump_table(dll):
    pass  # [NSGD] 函数体被裁剪

def generate_def(dll, dfile):
    pass  # [NSGD] 函数体被裁剪

def find_dll(dll_name):
    pass  # [NSGD] 函数体被裁剪

def build_msvcr_library(debug=False):
    pass  # [NSGD] 函数体被裁剪

def build_import_library():
    pass  # [NSGD] 函数体被裁剪

def _check_for_import_lib():
    pass  # [NSGD] 函数体被裁剪

def _build_import_library_amd64():
    pass  # [NSGD] 函数体被裁剪

def _build_import_library_x86():
    pass  # [NSGD] 函数体被裁剪

#=====================================
# Dealing with Visual Studio MANIFESTS
#=====================================

# Functions to deal with visual studio manifests. Manifest are a mechanism to
# enforce strong DLL versioning on windows, and has nothing to do with
# distutils MANIFEST. manifests are XML files with version info, and used by
# the OS loader; they are necessary when linking against a DLL not in the
# system path; in particular, official python 2.6 binary is built against the
# MS runtime 9 (the one from VS 2008), which is not available on most windows
# systems; python 2.6 installer does install it in the Win SxS (Side by side)
# directory, but this requires the manifest for this to work. This is a big
# mess, thanks MS for a wonderful system.

# XXX: ideally, we should use exactly the same version as used by python. I
# submitted a patch to get this version, but it was only included for python
# 2.6.1 and above. So for versions below, we use a "best guess".
_MSVCRVER_TO_FULLVER = {}
pass  # [NSGD] 未执行If逻辑

def msvc_manifest_xml(maj, min):
    pass  # [NSGD] 函数体被裁剪

def manifest_rc(name, type='dll'):
    pass  # [NSGD] 函数体被裁剪

def check_embedded_msvcr_match_linked(msver):
    pass  # [NSGD] 函数体被裁剪

def configtest_name(config):
    pass  # [NSGD] 函数体被裁剪

def manifest_name(config):
    pass  # [NSGD] 函数体被裁剪

def rc_name(config):
    pass  # [NSGD] 函数体被裁剪

def generate_manifest(config):
    pass  # [NSGD] 函数体被裁剪
