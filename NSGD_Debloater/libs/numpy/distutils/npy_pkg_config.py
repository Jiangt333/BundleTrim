import sys
import re
import os
pass  # [NSGD] 闲置引用被裁剪

__all__ = ['FormatError', 'PkgNotFound', 'LibraryInfo', 'VariableSet',
        'read_config', 'parse_flags']

_VAR = re.compile(r'\$\{([a-zA-Z0-9_-]+)\}')

class FormatError(OSError):
    pass  # [NSGD] 类体被裁剪

class PkgNotFound(OSError):
    pass  # [NSGD] 类体被裁剪

def parse_flags(line):
    pass  # [NSGD] 函数体被裁剪

def _escape_backslash(val):
    pass  # [NSGD] 函数体被裁剪

class LibraryInfo:
    pass  # [NSGD] 类体被裁剪

class VariableSet:
    pass  # [NSGD] 类体被裁剪

def parse_meta(config):
    pass  # [NSGD] 函数体被裁剪

def parse_variables(config):
    pass  # [NSGD] 函数体被裁剪

def parse_sections(config):
    pass  # [NSGD] 函数体被裁剪

def pkg_to_filename(pkg_name):
    pass  # [NSGD] 函数体被裁剪

def parse_config(filename, dirs=None):
    pass  # [NSGD] 函数体被裁剪

def _read_config_imp(filenames, dirs=None):
    pass  # [NSGD] 函数体被裁剪

# Trivial cache to cache LibraryInfo instances creation. To be really
# efficient, the cache should be handled in read_config, since a same file can
# be parsed many time outside LibraryInfo creation, but I doubt this will be a
# problem in practice
_CACHE = {}
def read_config(pkgname, dirs=None):
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
