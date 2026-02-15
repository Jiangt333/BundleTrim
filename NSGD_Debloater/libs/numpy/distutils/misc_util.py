import atexit

def clean_up_temporary_directory():
    pass
atexit.register(clean_up_temporary_directory)

class InstallableLib:
    pass

def get_num_build_jobs():
    pass

def quote_args(args):
    pass

def allpath(name):
    pass

def rel_path(path, parent_path):
    pass

def get_path_from_frame(frame, parent_path=None):
    pass

def njoin(*path):
    pass

def get_mathlibs(path=None):
    pass

def minrelpath(path):
    pass

def sorted_glob(fileglob):
    pass

def _fix_paths(paths, local_path, include_non_existing):
    pass

def gpaths(paths, local_path='', include_non_existing=True):
    pass

def make_temp_file(suffix='', prefix='', text=True):
    pass

def terminal_has_colors():
    pass

def default_text(s):
    pass

def red_text(s):
    pass

def green_text(s):
    pass

def yellow_text(s):
    pass

def cyan_text(s):
    pass

def blue_text(s):
    pass

def cyg2win32(path: str) -> str:
    pass

def mingw32():
    pass

def msvc_runtime_version():
    pass

def msvc_runtime_library():
    pass

def msvc_runtime_major():
    pass

def _get_f90_modules(source):
    pass

def is_string(s):
    pass

def all_strings(lst):
    pass

def is_sequence(seq):
    pass

def is_glob_pattern(s):
    pass

def as_list(seq):
    pass

def get_language(sources):
    pass

def has_f_sources(sources):
    pass

def has_cxx_sources(sources):
    pass

def filter_sources(sources):
    pass

def _get_headers(directory_list):
    pass

def _get_directories(list_of_sources):
    pass

def _commandline_dep_string(cc_args, extra_postargs, pp_opts):
    pass

def get_dependencies(sources):
    pass

def is_local_src_dir(directory):
    pass

def general_source_files(top_path):
    pass

def general_source_directories_files(top_path):
    pass

def get_ext_source_files(ext):
    pass

def get_script_files(scripts):
    pass

def get_lib_source_files(lib):
    pass

def get_shared_lib_extension(is_python_ext=False):
    pass

def get_data_files(data):
    pass

def dot_join(*args):
    pass

def get_frame(level=0):
    pass

class Configuration:
    pass

def get_cmd(cmdname, _cache={}):
    pass

def get_numpy_include_dirs():
    pass

def get_npy_pkg_dir():
    pass

def get_pkg_info(pkgname, dirs=None):
    pass

def get_info(pkgname, dirs=None):
    pass

def is_bootstrapping():
    pass

def default_config_dict(name=None, parent_name=None, local_path=None):
    pass

def dict_append(d, **kws):
    pass

def appendpath(prefix, path):
    pass

def generate_config_py(target):
    pass

def msvc_version(compiler):
    pass

def get_build_architecture():
    pass

def sanitize_cxx_flags(cxxflags):
    pass

def exec_mod_from_location(modname, modfile):
    pass