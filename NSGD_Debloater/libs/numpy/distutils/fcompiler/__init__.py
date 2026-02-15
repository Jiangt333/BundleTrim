class CompilerNotFound(Exception):
    pass

def flaglist(s):
    pass

def str2bool(s):
    pass

def is_sequence_of_strings(seq):
    pass

class FCompiler(CCompiler):
    pass

def load_all_fcompiler_classes():
    pass

def _find_existing_fcompiler(compiler_types, osname=None, platform=None, requiref90=False, c_compiler=None):
    pass

def available_fcompilers_for_platform(osname=None, platform=None):
    pass

def get_default_fcompiler(osname=None, platform=None, requiref90=False, c_compiler=None):
    pass

def new_fcompiler(plat=None, compiler=None, verbose=0, dry_run=0, force=0, requiref90=False, c_compiler=None):
    pass

def show_fcompilers(dist=None):
    pass

def dummy_fortran_file():
    pass

def is_free_format(file):
    pass

def has_f90_header(src):
    pass

def get_f77flags(src):
    pass