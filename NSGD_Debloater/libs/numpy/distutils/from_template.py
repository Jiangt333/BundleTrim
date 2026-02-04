#!/usr/bin/env python3
__all__ = ['process_str', 'process_file']

import os
import sys
import re

routine_start_re = re.compile(r'(\n|\A)((     (\$|\*))|)\s*(subroutine|function)\b', re.I)
routine_end_re = re.compile(r'\n\s*end\s*(subroutine|function)\b.*(\n|\Z)', re.I)
function_start_re = re.compile(r'\n     (\$|\*)\s*function\b', re.I)

def parse_structure(astr):
    pass  # [NSGD] 函数体被裁剪

template_re = re.compile(r"<\s*(\w[\w\d]*)\s*>")
named_re = re.compile(r"<\s*(\w[\w\d]*)\s*=\s*(.*?)\s*>")
list_re = re.compile(r"<\s*((.*?))\s*>")

def find_repl_patterns(astr):
    pass  # [NSGD] 函数体被裁剪

def find_and_remove_repl_patterns(astr):
    pass  # [NSGD] 函数体被裁剪

item_re = re.compile(r"\A\\(?P<index>\d+)\Z")
def conv(astr):
    pass  # [NSGD] 函数体被裁剪

def unique_key(adict):
    pass  # [NSGD] 函数体被裁剪


template_name_re = re.compile(r'\A\s*(\w[\w\d]*)\s*\Z')
def expand_sub(substr, names):
    pass  # [NSGD] 函数体被裁剪

def process_str(allstr):
    pass  # [NSGD] 函数体被裁剪

include_src_re = re.compile(r"(\n|\A)\s*include\s*['\"](?P<name>[\w\d./\\]+\.src)['\"]", re.I)

def resolve_includes(source):
    pass  # [NSGD] 函数体被裁剪

def process_file(source):
    pass  # [NSGD] 函数体被裁剪

_special_names = find_repl_patterns('''
<_c=s,d,c,z>
<_t=real,double precision,complex,double complex>
<prefix=s,d,c,z>
<ftype=real,double precision,complex,double complex>
<ctype=float,double,complex_float,complex_double>
<ftypereal=real,double precision,\\0,\\1>
<ctypereal=float,double,\\0,\\1>
''')

def main():
    pass  # [NSGD] 函数体被裁剪
pass  # [NSGD] 未执行If逻辑
