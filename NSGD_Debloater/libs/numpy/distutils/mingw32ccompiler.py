def get_msvcr_replacement():
    pass

class Mingw32CCompiler(distutils.cygwinccompiler.CygwinCCompiler):
    pass

def find_python_dll():
    pass

def dump_table(dll):
    pass

def generate_def(dll, dfile):
    pass

def find_dll(dll_name):
    pass

def build_msvcr_library(debug=False):
    pass

def build_import_library():
    pass

def _check_for_import_lib():
    pass

def _build_import_library_amd64():
    pass

def _build_import_library_x86():
    pass

def msvc_manifest_xml(maj, min):
    pass

def manifest_rc(name, type='dll'):
    pass

def check_embedded_msvcr_match_linked(msver):
    pass

def configtest_name(config):
    pass

def manifest_name(config):
    pass

def rc_name(config):
    pass

def generate_manifest(config):
    pass