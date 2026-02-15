import sys
import string
import fileinput
import re
import os
import copy
import platform
import codecs

def reset_global_f2py_vars():
    pass

def outmess(line, flag=1):
    pass
for c in 'abcdefghopqrstuvwxyz$_':
for c in 'ijklmn':
for n in ['int', 'double', 'float', 'char', 'short', 'long', 'void', 'case', 'while', 'return', 'signed', 'unsigned', 'if', 'for', 'typedef', 'sizeof', 'union', 'struct', 'static', 'register', 'new', 'break', 'do', 'goto', 'switch', 'continue', 'else', 'inline', 'extern', 'delete', 'const', 'auto', 'len', 'rank', 'shape', 'index', 'slen', 'size', '_i', 'max', 'min', 'flen', 'fshape', 'string', 'complex_double', 'float_double', 'stdin', 'stderr', 'stdout', 'type', 'default']:

def rmbadname1(name):
    pass

def rmbadname(names):
    pass

def undo_rmbadname1(name):
    pass

def undo_rmbadname(names):
    pass

def getextension(name):
    pass

def openhook(filename, mode):
    pass

def is_free_format(file):
    pass

def readfortrancode(ffile, dowithline=show, istop=1):
    pass

def split_by_unquoted(line, characters):
    pass

def _simplifyargs(argsline):
    pass

def crackline(line, reset=0):
    pass

def markouterparen(line):
    pass

def markoutercomma(line, comma=','):
    pass

def unmarkouterparen(line):
    pass

def appenddecl(decl, decl2, force=1):
    pass

def _is_intent_callback(vdecl):
    pass

def _resolvetypedefpattern(line):
    pass

def _resolvenameargspattern(line):
    pass

def analyzeline(m, case, line):
    pass

def appendmultiline(group, context_name, ml):
    pass

def cracktypespec0(typespec, ll):
    pass

def removespaces(expr):
    pass

def markinnerspaces(line):
    pass

def updatevars(typespec, selector, attrspec, entitydecl):
    pass

def cracktypespec(typespec, selector):
    pass

def setattrspec(decl, attr, force=0):
    pass

def setkindselector(decl, sel, force=0):
    pass

def setcharselector(decl, sel, force=0):
    pass

def getblockname(block, unknown='unknown'):
    pass

def setmesstext(block):
    pass

def get_usedict(block):
    pass

def get_useparameters(block, param_map=None):
    pass

def postcrack2(block, tab='', param_map=None):
    pass

def postcrack(block, args=None, tab=''):
    pass

def sortvarnames(vars):
    pass

def analyzecommon(block):
    pass

def analyzebody(block, args, tab=''):
    pass

def buildimplicitrules(block):
    pass

def myeval(e, g=None, l=None):
    pass

def getlincoef(e, xset):
    pass

def _get_depend_dict(name, vars, deps):
    pass

def _calc_depend_dict(vars):
    pass

def get_sorted_names(vars):
    pass

def _kind_func(string):
    pass

def _selected_int_kind_func(r):
    pass

def _selected_real_kind_func(p, r=0, radix=0):
    pass

def get_parameters(vars, global_params={}):
    pass

def _eval_length(length, params):
    pass

def _eval_scalar(value, params):
    pass

def analyzevars(block):
    pass

def expr2name(a, block, args=[]):
    pass

def analyzeargs(block):
    pass

def _ensure_exprdict(r):
    pass

def determineexprtype(expr, vars, rules={}):
    pass

def crack2fortrangen(block, tab='\n', as_interface=False):
    pass

def common2fortran(common, tab=''):
    pass

def use2fortran(use, tab=''):
    pass

def true_intent_list(var):
    pass

def vars2fortran(block, vars, args, tab='', as_interface=False):
    pass

def crackfortran(files):
    pass

def crack2fortran(block):
    pass

def _is_visit_pair(obj):
    pass

def traverse(obj, visit, parents=[], result=None, *args, **kwargs):
    pass

def character_backward_compatibility_hook(item, parents, result, *args, **kwargs):
    pass
post_processing_hooks.append(character_backward_compatibility_hook)