import os
import re
import sys
import shlex
import time
import subprocess
import threading

def _needs_build(obj, cc_args, extra_postargs, pp_opts):
    pass

def replace_method(klass, method_name, func):
    pass

def CCompiler_find_executables(self):
    pass
replace_method(CCompiler, 'find_executables', CCompiler_find_executables)

def CCompiler_spawn(self, cmd, display=None, env=None):
    pass
replace_method(CCompiler, 'spawn', CCompiler_spawn)

def CCompiler_object_filenames(self, source_filenames, strip_dir=0, output_dir=''):
    pass
replace_method(CCompiler, 'object_filenames', CCompiler_object_filenames)

def CCompiler_compile(self, sources, output_dir=None, macros=None, include_dirs=None, debug=0, extra_preargs=None, extra_postargs=None, depends=None):
    pass
replace_method(CCompiler, 'compile', CCompiler_compile)

def CCompiler_customize_cmd(self, cmd, ignore=()):
    pass
replace_method(CCompiler, 'customize_cmd', CCompiler_customize_cmd)

def _compiler_to_string(compiler):
    pass

def CCompiler_show_customization(self):
    pass
replace_method(CCompiler, 'show_customization', CCompiler_show_customization)

def CCompiler_customize(self, dist, need_cxx=0):
    pass
replace_method(CCompiler, 'customize', CCompiler_customize)

def simple_version_match(pat='[-.\\d]+', ignore='', start=''):
    pass

def CCompiler_get_version(self, force=False, ok_status=[0]):
    pass
replace_method(CCompiler, 'get_version', CCompiler_get_version)

def CCompiler_cxx_compiler(self):
    pass
replace_method(CCompiler, 'cxx_compiler', CCompiler_cxx_compiler)
ccompiler._default_compilers += (('linux.*', 'intel'), ('linux.*', 'intele'), ('linux.*', 'intelem'), ('linux.*', 'pathcc'), ('nt', 'intelw'), ('nt', 'intelemw'))

def new_compiler(plat=None, compiler=None, verbose=None, dry_run=0, force=0):
    pass

def gen_lib_options(compiler, library_dirs, runtime_library_dirs, libraries):
    pass
for _cc in ['msvc9', 'msvc', '_msvc', 'bcpp', 'cygwinc', 'emxc', 'unixc']: