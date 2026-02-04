#!/usr/bin/env python3
import sys
import string
import fileinput
import re
import os
import copy
import platform
import codecs
pass  # [NSGD] 未执行Try块
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

f2py_version = __version__.version

# Global flags:
strictf77 = 1          # Ignore `!' comments unless line[0]=='!'
sourcecodeform = 'fix'  # 'fix','free'
quiet = 0              # Be verbose if 0 (Obsolete: not used any more)
verbose = 1            # Be quiet if 0, extra verbose if > 1.
tabchar = 4 * ' '
pyffilename = ''
f77modulename = ''
skipemptyends = 0      # for old F77 programs without 'program' statement
ignorecontains = 1
dolowercase = 1
debug = []

# Global variables
beginpattern = ''
currentfilename = ''
expectbegin = 1
f90modulevars = {}
filepositiontext = ''
gotnextfile = 1
groupcache = None
groupcounter = 0
grouplist = {groupcounter: []}
groupname = ''
include_paths = []
neededmodule = -1
onlyfuncs = []
previous_context = None
skipblocksuntil = -1
skipfuncs = []
skipfunctions = []
usermodules = []


def reset_global_f2py_vars():
    pass  # [NSGD] 函数体被裁剪


def outmess(line, flag=1):
    pass  # [NSGD] 函数体被裁剪

re._MAXCACHE = 50
defaultimplicitrules = {}
for c in "abcdefghopqrstuvwxyz$_":
    defaultimplicitrules[c] = {'typespec': 'real'}
for c in "ijklmn":
    defaultimplicitrules[c] = {'typespec': 'integer'}
badnames = {}
invbadnames = {}
for n in ['int', 'double', 'float', 'char', 'short', 'long', 'void', 'case', 'while',
          'return', 'signed', 'unsigned', 'if', 'for', 'typedef', 'sizeof', 'union',
          'struct', 'static', 'register', 'new', 'break', 'do', 'goto', 'switch',
          'continue', 'else', 'inline', 'extern', 'delete', 'const', 'auto',
          'len', 'rank', 'shape', 'index', 'slen', 'size', '_i',
          'max', 'min',
          'flen', 'fshape',
          'string', 'complex_double', 'float_double', 'stdin', 'stderr', 'stdout',
          'type', 'default']:
    badnames[n] = n + '_bn'
    invbadnames[n + '_bn'] = n


def rmbadname1(name):
    pass  # [NSGD] 函数体被裁剪


def rmbadname(names):
    pass  # [NSGD] 函数体被裁剪


def undo_rmbadname1(name):
    pass  # [NSGD] 函数体被裁剪


def undo_rmbadname(names):
    pass  # [NSGD] 函数体被裁剪


def getextension(name):
    pass  # [NSGD] 函数体被裁剪

is_f_file = re.compile(r'.*\.(for|ftn|f77|f)\Z', re.I).match
_has_f_header = re.compile(r'-\*-\s*fortran\s*-\*-', re.I).search
_has_f90_header = re.compile(r'-\*-\s*f90\s*-\*-', re.I).search
_has_fix_header = re.compile(r'-\*-\s*fix\s*-\*-', re.I).search
_free_f90_start = re.compile(r'[^c*]\s*[^\s\d\t]', re.I).match


def openhook(filename, mode):
    pass  # [NSGD] 函数体被裁剪


def is_free_format(file):
    pass  # [NSGD] 函数体被裁剪


# Read fortran (77,90) code
def readfortrancode(ffile, dowithline=show, istop=1):
    pass  # [NSGD] 函数体被裁剪

# Crack line
beforethisafter = r'\s*(?P<before>%s(?=\s*(\b(%s)\b)))' + \
    r'\s*(?P<this>(\b(%s)\b))' + \
    r'\s*(?P<after>%s)\s*\Z'
##
fortrantypes = r'character|logical|integer|real|complex|double\s*(precision\s*(complex|)|complex)|type(?=\s*\([\w\s,=(*)]*\))|byte'
typespattern = re.compile(
    beforethisafter % ('', fortrantypes, fortrantypes, '.*'), re.I), 'type'
typespattern4implicit = re.compile(beforethisafter % (
    '', fortrantypes + '|static|automatic|undefined', fortrantypes + '|static|automatic|undefined', '.*'), re.I)
#
functionpattern = re.compile(beforethisafter % (
    r'([a-z]+[\w\s(=*+-/)]*?|)', 'function', 'function', '.*'), re.I), 'begin'
subroutinepattern = re.compile(beforethisafter % (
    r'[a-z\s]*?', 'subroutine', 'subroutine', '.*'), re.I), 'begin'
# modulepattern=re.compile(beforethisafter%('[a-z\s]*?','module','module','.*'),re.I),'begin'
#
groupbegins77 = r'program|block\s*data'
beginpattern77 = re.compile(
    beforethisafter % ('', groupbegins77, groupbegins77, '.*'), re.I), 'begin'
groupbegins90 = groupbegins77 + \
    r'|module(?!\s*procedure)|python\s*module|(abstract|)\s*interface|' + \
    r'type(?!\s*\()'
beginpattern90 = re.compile(
    beforethisafter % ('', groupbegins90, groupbegins90, '.*'), re.I), 'begin'
groupends = (r'end|endprogram|endblockdata|endmodule|endpythonmodule|'
             r'endinterface|endsubroutine|endfunction')
endpattern = re.compile(
    beforethisafter % ('', groupends, groupends, r'.*'), re.I), 'end'
endifs = r'end\s*(if|do|where|select|while|forall|associate|block|' + \
         r'critical|enum|team)'
endifpattern = re.compile(
    beforethisafter % (r'[\w]*?', endifs, endifs, r'[\w\s]*'), re.I), 'endif'
#
moduleprocedures = r'module\s*procedure'
moduleprocedurepattern = re.compile(
    beforethisafter % ('', moduleprocedures, moduleprocedures, r'.*'), re.I), \
    'moduleprocedure'
implicitpattern = re.compile(
    beforethisafter % ('', 'implicit', 'implicit', '.*'), re.I), 'implicit'
dimensionpattern = re.compile(beforethisafter % (
    '', 'dimension|virtual', 'dimension|virtual', '.*'), re.I), 'dimension'
externalpattern = re.compile(
    beforethisafter % ('', 'external', 'external', '.*'), re.I), 'external'
optionalpattern = re.compile(
    beforethisafter % ('', 'optional', 'optional', '.*'), re.I), 'optional'
requiredpattern = re.compile(
    beforethisafter % ('', 'required', 'required', '.*'), re.I), 'required'
publicpattern = re.compile(
    beforethisafter % ('', 'public', 'public', '.*'), re.I), 'public'
privatepattern = re.compile(
    beforethisafter % ('', 'private', 'private', '.*'), re.I), 'private'
intrinsicpattern = re.compile(
    beforethisafter % ('', 'intrinsic', 'intrinsic', '.*'), re.I), 'intrinsic'
intentpattern = re.compile(beforethisafter % (
    '', 'intent|depend|note|check', 'intent|depend|note|check', r'\s*\(.*?\).*'), re.I), 'intent'
parameterpattern = re.compile(
    beforethisafter % ('', 'parameter', 'parameter', r'\s*\(.*'), re.I), 'parameter'
datapattern = re.compile(
    beforethisafter % ('', 'data', 'data', '.*'), re.I), 'data'
callpattern = re.compile(
    beforethisafter % ('', 'call', 'call', '.*'), re.I), 'call'
entrypattern = re.compile(
    beforethisafter % ('', 'entry', 'entry', '.*'), re.I), 'entry'
callfunpattern = re.compile(
    beforethisafter % ('', 'callfun', 'callfun', '.*'), re.I), 'callfun'
commonpattern = re.compile(
    beforethisafter % ('', 'common', 'common', '.*'), re.I), 'common'
usepattern = re.compile(
    beforethisafter % ('', 'use', 'use', '.*'), re.I), 'use'
containspattern = re.compile(
    beforethisafter % ('', 'contains', 'contains', ''), re.I), 'contains'
formatpattern = re.compile(
    beforethisafter % ('', 'format', 'format', '.*'), re.I), 'format'
# Non-fortran and f2py-specific statements
f2pyenhancementspattern = re.compile(beforethisafter % ('', 'threadsafe|fortranname|callstatement|callprotoargument|usercode|pymethoddef',
                                                        'threadsafe|fortranname|callstatement|callprotoargument|usercode|pymethoddef', '.*'), re.I | re.S), 'f2pyenhancements'
multilinepattern = re.compile(
    r"\s*(?P<before>''')(?P<this>.*?)(?P<after>''')\s*\Z", re.S), 'multiline'
##

def split_by_unquoted(line, characters):
    pass  # [NSGD] 函数体被裁剪

def _simplifyargs(argsline):
    pass  # [NSGD] 函数体被裁剪

crackline_re_1 = re.compile(r'\s*(?P<result>\b[a-z]+\w*\b)\s*=.*', re.I)


def crackline(line, reset=0):
    pass  # [NSGD] 函数体被裁剪


def markouterparen(line):
    pass  # [NSGD] 函数体被裁剪


def markoutercomma(line, comma=','):
    pass  # [NSGD] 函数体被裁剪

def unmarkouterparen(line):
    pass  # [NSGD] 函数体被裁剪


def appenddecl(decl, decl2, force=1):
    pass  # [NSGD] 函数体被裁剪

selectpattern = re.compile(
    r'\s*(?P<this>(@\(@.*?@\)@|\*[\d*]+|\*\s*@\(@.*?@\)@|))(?P<after>.*)\Z', re.I)
typedefpattern = re.compile(
    r'(?:,(?P<attributes>[\w(),]+))?(::)?(?P<name>\b[a-z$_][\w$]*\b)'
    r'(?:\((?P<params>[\w,]*)\))?\Z', re.I)
nameargspattern = re.compile(
    r'\s*(?P<name>\b[\w$]+\b)\s*(@\(@\s*(?P<args>[\w\s,]*)\s*@\)@|)\s*((result(\s*@\(@\s*(?P<result>\b[\w$]+\b)\s*@\)@|))|(bind\s*@\(@\s*(?P<bind>.*)\s*@\)@))*\s*\Z', re.I)
operatorpattern = re.compile(
    r'\s*(?P<scheme>(operator|assignment))'
    r'@\(@\s*(?P<name>[^)]+)\s*@\)@\s*\Z', re.I)
callnameargspattern = re.compile(
    r'\s*(?P<name>\b[\w$]+\b)\s*@\(@\s*(?P<args>.*)\s*@\)@\s*\Z', re.I)
real16pattern = re.compile(
    r'([-+]?(?:\d+(?:\.\d*)?|\d*\.\d+))[dD]((?:[-+]?\d+)?)')
real8pattern = re.compile(
    r'([-+]?((?:\d+(?:\.\d*)?|\d*\.\d+))[eE]((?:[-+]?\d+)?)|(\d+\.\d*))')

_intentcallbackpattern = re.compile(r'intent\s*\(.*?\bcallback\b', re.I)


def _is_intent_callback(vdecl):
    pass  # [NSGD] 函数体被裁剪


def _resolvetypedefpattern(line):
    pass  # [NSGD] 函数体被裁剪


def _resolvenameargspattern(line):
    pass  # [NSGD] 函数体被裁剪


def analyzeline(m, case, line):
    pass  # [NSGD] 函数体被裁剪


def appendmultiline(group, context_name, ml):
    pass  # [NSGD] 函数体被裁剪


def cracktypespec0(typespec, ll):
    pass  # [NSGD] 函数体被裁剪
#####
namepattern = re.compile(r'\s*(?P<name>\b\w+\b)\s*(?P<after>.*)\s*\Z', re.I)
kindselector = re.compile(
    r'\s*(\(\s*(kind\s*=)?\s*(?P<kind>.*)\s*\)|\*\s*(?P<kind2>.*?))\s*\Z', re.I)
charselector = re.compile(
    r'\s*(\((?P<lenkind>.*)\)|\*\s*(?P<charlen>.*))\s*\Z', re.I)
lenkindpattern = re.compile(
    r'\s*(kind\s*=\s*(?P<kind>.*?)\s*(@,@\s*len\s*=\s*(?P<len>.*)|)'
    r'|(len\s*=\s*|)(?P<len2>.*?)\s*(@,@\s*(kind\s*=\s*|)(?P<kind2>.*)'
    r'|(f2py_len\s*=\s*(?P<f2py_len>.*))|))\s*\Z', re.I)
lenarraypattern = re.compile(
    r'\s*(@\(@\s*(?!/)\s*(?P<array>.*?)\s*@\)@\s*\*\s*(?P<len>.*?)|(\*\s*(?P<len2>.*?)|)\s*(@\(@\s*(?!/)\s*(?P<array2>.*?)\s*@\)@|))\s*(=\s*(?P<init>.*?)|(@\(@|)/\s*(?P<init2>.*?)\s*/(@\)@|)|)\s*\Z', re.I)


def removespaces(expr):
    pass  # [NSGD] 函数体被裁剪


def markinnerspaces(line):
    pass  # [NSGD] 函数体被裁剪


def updatevars(typespec, selector, attrspec, entitydecl):
    pass  # [NSGD] 函数体被裁剪


def cracktypespec(typespec, selector):
    pass  # [NSGD] 函数体被裁剪
######


def setattrspec(decl, attr, force=0):
    pass  # [NSGD] 函数体被裁剪


def setkindselector(decl, sel, force=0):
    pass  # [NSGD] 函数体被裁剪


def setcharselector(decl, sel, force=0):
    pass  # [NSGD] 函数体被裁剪


def getblockname(block, unknown='unknown'):
    pass  # [NSGD] 函数体被裁剪

# post processing


def setmesstext(block):
    pass  # [NSGD] 函数体被裁剪


def get_usedict(block):
    pass  # [NSGD] 函数体被裁剪


def get_useparameters(block, param_map=None):
    pass  # [NSGD] 函数体被裁剪


def postcrack2(block, tab='', param_map=None):
    pass  # [NSGD] 函数体被裁剪


def postcrack(block, args=None, tab=''):
    pass  # [NSGD] 函数体被裁剪


def sortvarnames(vars):
    pass  # [NSGD] 函数体被裁剪


def analyzecommon(block):
    pass  # [NSGD] 函数体被裁剪


def analyzebody(block, args, tab=''):
    pass  # [NSGD] 函数体被裁剪


def buildimplicitrules(block):
    pass  # [NSGD] 函数体被裁剪


def myeval(e, g=None, l=None):
    pass  # [NSGD] 函数体被裁剪

getlincoef_re_1 = re.compile(r'\A\b\w+\b\Z', re.I)


def getlincoef(e, xset):
    pass  # [NSGD] 函数体被裁剪


word_pattern = re.compile(r'\b[a-z][\w$]*\b', re.I)


def _get_depend_dict(name, vars, deps):
    pass  # [NSGD] 函数体被裁剪


def _calc_depend_dict(vars):
    pass  # [NSGD] 函数体被裁剪


def get_sorted_names(vars):
    pass  # [NSGD] 函数体被裁剪


def _kind_func(string):
    pass  # [NSGD] 函数体被裁剪


def _selected_int_kind_func(r):
    pass  # [NSGD] 函数体被裁剪


def _selected_real_kind_func(p, r=0, radix=0):
    pass  # [NSGD] 函数体被裁剪


def get_parameters(vars, global_params={}):
    pass  # [NSGD] 函数体被裁剪


def _eval_length(length, params):
    pass  # [NSGD] 函数体被裁剪

_is_kind_number = re.compile(r'\d+_').match


def _eval_scalar(value, params):
    pass  # [NSGD] 函数体被裁剪


def analyzevars(block):
    pass  # [NSGD] 函数体被裁剪

analyzeargs_re_1 = re.compile(r'\A[a-z]+[\w$]*\Z', re.I)


def expr2name(a, block, args=[]):
    pass  # [NSGD] 函数体被裁剪


def analyzeargs(block):
    pass  # [NSGD] 函数体被裁剪

determineexprtype_re_1 = re.compile(r'\A\(.+?,.+?\)\Z', re.I)
determineexprtype_re_2 = re.compile(r'\A[+-]?\d+(_(?P<name>\w+)|)\Z', re.I)
determineexprtype_re_3 = re.compile(
    r'\A[+-]?[\d.]+[-\d+de.]*(_(?P<name>\w+)|)\Z', re.I)
determineexprtype_re_4 = re.compile(r'\A\(.*\)\Z', re.I)
determineexprtype_re_5 = re.compile(r'\A(?P<name>\w+)\s*\(.*?\)\s*\Z', re.I)


def _ensure_exprdict(r):
    pass  # [NSGD] 函数体被裁剪


def determineexprtype(expr, vars, rules={}):
    pass  # [NSGD] 函数体被裁剪

######


def crack2fortrangen(block, tab='\n', as_interface=False):
    pass  # [NSGD] 函数体被裁剪


def common2fortran(common, tab=''):
    pass  # [NSGD] 函数体被裁剪


def use2fortran(use, tab=''):
    pass  # [NSGD] 函数体被裁剪


def true_intent_list(var):
    pass  # [NSGD] 函数体被裁剪


def vars2fortran(block, vars, args, tab='', as_interface=False):
    pass  # [NSGD] 函数体被裁剪
######


# We expose post_processing_hooks as global variable so that
# user-libraries could register their own hooks to f2py.
post_processing_hooks = []


def crackfortran(files):
    pass  # [NSGD] 函数体被裁剪


def crack2fortran(block):
    pass  # [NSGD] 函数体被裁剪


def _is_visit_pair(obj):
    pass  # [NSGD] 函数体被裁剪


def traverse(obj, visit, parents=[], result=None, *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


def character_backward_compatibility_hook(item, parents, result,
                                          *args, **kwargs):
    pass  # [NSGD] 函数体被裁剪


post_processing_hooks.append(character_backward_compatibility_hook)
pass  # [NSGD] 未执行If逻辑
