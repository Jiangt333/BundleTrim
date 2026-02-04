__all__ = ['FCompiler', 'new_fcompiler', 'show_fcompilers',
           'dummy_fortran_file']

import os
import sys
import re
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
from distutils.errors import DistutilsModuleError, \
     DistutilsExecError, CompileError, LinkError, 
from distutils.util import split_quoted, strtobool

from numpy.distutils.ccompiler import CCompiler, 
from numpy.distutils import log
from numpy.distutils.misc_util import is_string, all_strings, is_sequence, \
    
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__metaclass__ = type

class CompilerNotFound(Exception):
    pass  # [NSGD] 类体被裁剪

def flaglist(s):
    pass  # [NSGD] 函数体被裁剪

def str2bool(s):
    pass  # [NSGD] 函数体被裁剪

def is_sequence_of_strings(seq):
    pass  # [NSGD] 函数体被裁剪

class FCompiler(CCompiler):
    pass  # [NSGD] 类体被裁剪

_default_compilers = (
    # sys.platform mappings
    ('win32', ('gnu', 'intelv', 'absoft', 'compaqv', 'intelev', 'gnu95', 'g95',
               'intelvem', 'intelem', 'flang')),
    ('cygwin.*', ('gnu', 'intelv', 'absoft', 'compaqv', 'intelev', 'gnu95', 'g95')),
    ('linux.*', ('arm', 'gnu95', 'intel', 'lahey', 'pg', 'nv', 'absoft', 'nag',
                 'vast', 'compaq', 'intele', 'intelem', 'gnu', 'g95', 
                 'pathf95', 'nagfor', 'fujitsu')),
    ('darwin.*', ('gnu95', 'nag', 'nagfor', 'absoft', 'ibm', 'intel', 'gnu',
                 'g95', 'pg')),
    ('sunos.*', ('sun', 'gnu', 'gnu95', 'g95')),
    ('irix.*', ('mips', 'gnu', 'gnu95',)),
    ('aix.*', ('ibm', 'gnu', 'gnu95',)),
    # os.name mappings
    ('posix', ('gnu', 'gnu95',)),
    ('nt', ('gnu', 'gnu95',)),
    ('mac', ('gnu95', 'gnu', 'pg')),
    )

fcompiler_class = None
fcompiler_aliases = None

def load_all_fcompiler_classes():
    pass  # [NSGD] 函数体被裁剪

def _find_existing_fcompiler(compiler_types,
                             osname=None, platform=None,
                             requiref90=False,
                             c_compiler=None):
    pass  # [NSGD] 函数体被裁剪

def available_fcompilers_for_platform(osname=None, platform=None):
    pass  # [NSGD] 函数体被裁剪

def get_default_fcompiler(osname=None, platform=None, requiref90=False,
                          c_compiler=None):
    pass  # [NSGD] 函数体被裁剪

# Flag to avoid rechecking for Fortran compiler every time
failed_fcompilers = set()

def new_fcompiler(plat=None,
                  compiler=None,
                  verbose=0,
                  dry_run=0,
                  force=0,
                  requiref90=False,
                  c_compiler = None):
    pass  # [NSGD] 函数体被裁剪

def show_fcompilers(dist=None):
    pass  # [NSGD] 函数体被裁剪


def dummy_fortran_file():
    pass  # [NSGD] 函数体被裁剪


is_f_file = re.compile(r'.*\.(for|ftn|f77|f)\Z', re.I).match
_has_f_header = re.compile(r'-\*-\s*fortran\s*-\*-', re.I).search
_has_f90_header = re.compile(r'-\*-\s*f90\s*-\*-', re.I).search
_has_fix_header = re.compile(r'-\*-\s*fix\s*-\*-', re.I).search
_free_f90_start = re.compile(r'[^c*!]\s*[^\s\d\t]', re.I).match

def is_free_format(file):
    pass  # [NSGD] 函数体被裁剪

def has_f90_header(src):
    pass  # [NSGD] 函数体被裁剪

_f77flags_re = re.compile(r'(c|)f77flags\s*\(\s*(?P<fcname>\w+)\s*\)\s*=\s*(?P<fflags>.*)', re.I)
def get_f77flags(src):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
