#!/usr/bin/env python3
import pprint
import sys
import types
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = [
    'applyrules', 'debugcapi', 'dictappend', 'errmess', 'gentitle',
    'getargs2', 'getcallprotoargument', 'getcallstatement',
    'getfortranname', 'getpymethoddef', 'getrestdoc', 'getusercode',
    'getusercode1', 'hasbody', 'hascallstatement', 'hascommon',
    'hasexternals', 'hasinitvalue', 'hasnote', 'hasresultnote',
    'isallocatable', 'isarray', 'isarrayofstrings',
    'ischaracter', 'ischaracterarray', 'ischaracter_or_characterarray',
    'iscomplex',
    'iscomplexarray', 'iscomplexfunction', 'iscomplexfunction_warn',
    'isdouble', 'isdummyroutine', 'isexternal', 'isfunction',
    'isfunction_wrap', 'isint1', 'isint1array', 'isinteger', 'isintent_aux',
    'isintent_c', 'isintent_callback', 'isintent_copy', 'isintent_dict',
    'isintent_hide', 'isintent_in', 'isintent_inout', 'isintent_inplace',
    'isintent_nothide', 'isintent_out', 'isintent_overwrite', 'islogical',
    'islogicalfunction', 'islong_complex', 'islong_double',
    'islong_doublefunction', 'islong_long', 'islong_longfunction',
    'ismodule', 'ismoduleroutine', 'isoptional', 'isprivate', 'isrequired',
    'isroutine', 'isscalar', 'issigned_long_longarray', 'isstring',
    'isstringarray', 'isstring_or_stringarray', 'isstringfunction',
    'issubroutine',
    'issubroutine_wrap', 'isthreadsafe', 'isunsigned', 'isunsigned_char',
    'isunsigned_chararray', 'isunsigned_long_long',
    'isunsigned_long_longarray', 'isunsigned_short',
    'isunsigned_shortarray', 'l_and', 'l_not', 'l_or', 'outmess',
    'replace', 'show', 'stripcomma', 'throw_error', 'isattr_value'
]


f2py_version = __version__.version


errmess = sys.stderr.write
show = pprint.pprint

options = {}
debugoptions = []
wrapfuncs = 1


def outmess(t):
    pass  # [NSGD] 函数体被裁剪


def debugcapi(var):
    pass  # [NSGD] 函数体被裁剪


def _ischaracter(var):
    pass  # [NSGD] 函数体被裁剪


def _isstring(var):
    pass  # [NSGD] 函数体被裁剪


def ischaracter_or_characterarray(var):
    pass  # [NSGD] 函数体被裁剪


def ischaracter(var):
    pass  # [NSGD] 函数体被裁剪


def ischaracterarray(var):
    pass  # [NSGD] 函数体被裁剪


def isstring_or_stringarray(var):
    pass  # [NSGD] 函数体被裁剪


def isstring(var):
    pass  # [NSGD] 函数体被裁剪


def isstringarray(var):
    pass  # [NSGD] 函数体被裁剪


def isarrayofstrings(var):
    pass  # [NSGD] 函数体被裁剪


def isarray(var):
    pass  # [NSGD] 函数体被裁剪


def isscalar(var):
    pass  # [NSGD] 函数体被裁剪


def iscomplex(var):
    pass  # [NSGD] 函数体被裁剪


def islogical(var):
    pass  # [NSGD] 函数体被裁剪


def isinteger(var):
    pass  # [NSGD] 函数体被裁剪


def isreal(var):
    pass  # [NSGD] 函数体被裁剪


def get_kind(var):
    pass  # [NSGD] 函数体被裁剪


def isint1(var):
    pass  # [NSGD] 函数体被裁剪


def islong_long(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_char(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_short(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_long_long(var):
    pass  # [NSGD] 函数体被裁剪


def isdouble(var):
    pass  # [NSGD] 函数体被裁剪


def islong_double(var):
    pass  # [NSGD] 函数体被裁剪


def islong_complex(var):
    pass  # [NSGD] 函数体被裁剪


def iscomplexarray(var):
    pass  # [NSGD] 函数体被裁剪


def isint1array(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_chararray(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_shortarray(var):
    pass  # [NSGD] 函数体被裁剪


def isunsignedarray(var):
    pass  # [NSGD] 函数体被裁剪


def isunsigned_long_longarray(var):
    pass  # [NSGD] 函数体被裁剪


def issigned_chararray(var):
    pass  # [NSGD] 函数体被裁剪


def issigned_shortarray(var):
    pass  # [NSGD] 函数体被裁剪


def issigned_array(var):
    pass  # [NSGD] 函数体被裁剪


def issigned_long_longarray(var):
    pass  # [NSGD] 函数体被裁剪


def isallocatable(var):
    pass  # [NSGD] 函数体被裁剪


def ismutable(var):
    pass  # [NSGD] 函数体被裁剪


def ismoduleroutine(rout):
    pass  # [NSGD] 函数体被裁剪


def ismodule(rout):
    pass  # [NSGD] 函数体被裁剪


def isfunction(rout):
    pass  # [NSGD] 函数体被裁剪


def isfunction_wrap(rout):
    pass  # [NSGD] 函数体被裁剪


def issubroutine(rout):
    pass  # [NSGD] 函数体被裁剪


def issubroutine_wrap(rout):
    pass  # [NSGD] 函数体被裁剪

def isattr_value(var):
    pass  # [NSGD] 函数体被裁剪


def hasassumedshape(rout):
    pass  # [NSGD] 函数体被裁剪


def requiresf90wrapper(rout):
    pass  # [NSGD] 函数体被裁剪


def isroutine(rout):
    pass  # [NSGD] 函数体被裁剪


def islogicalfunction(rout):
    pass  # [NSGD] 函数体被裁剪


def islong_longfunction(rout):
    pass  # [NSGD] 函数体被裁剪


def islong_doublefunction(rout):
    pass  # [NSGD] 函数体被裁剪


def iscomplexfunction(rout):
    pass  # [NSGD] 函数体被裁剪


def iscomplexfunction_warn(rout):
    pass  # [NSGD] 函数体被裁剪


def isstringfunction(rout):
    pass  # [NSGD] 函数体被裁剪


def hasexternals(rout):
    pass  # [NSGD] 函数体被裁剪


def isthreadsafe(rout):
    pass  # [NSGD] 函数体被裁剪


def hasvariables(rout):
    pass  # [NSGD] 函数体被裁剪


def isoptional(var):
    pass  # [NSGD] 函数体被裁剪


def isexternal(var):
    pass  # [NSGD] 函数体被裁剪


def isrequired(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_in(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_inout(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_out(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_hide(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_nothide(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_c(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_cache(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_copy(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_overwrite(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_callback(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_inplace(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_aux(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_aligned4(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_aligned8(var):
    pass  # [NSGD] 函数体被裁剪


def isintent_aligned16(var):
    pass  # [NSGD] 函数体被裁剪


isintent_dict = {isintent_in: 'INTENT_IN', isintent_inout: 'INTENT_INOUT',
                 isintent_out: 'INTENT_OUT', isintent_hide: 'INTENT_HIDE',
                 isintent_cache: 'INTENT_CACHE',
                 isintent_c: 'INTENT_C', isoptional: 'OPTIONAL',
                 isintent_inplace: 'INTENT_INPLACE',
                 isintent_aligned4: 'INTENT_ALIGNED4',
                 isintent_aligned8: 'INTENT_ALIGNED8',
                 isintent_aligned16: 'INTENT_ALIGNED16',
                 }


def isprivate(var):
    pass  # [NSGD] 函数体被裁剪


def hasinitvalue(var):
    pass  # [NSGD] 函数体被裁剪


def hasinitvalueasstring(var):
    pass  # [NSGD] 函数体被裁剪


def hasnote(var):
    pass  # [NSGD] 函数体被裁剪


def hasresultnote(rout):
    pass  # [NSGD] 函数体被裁剪


def hascommon(rout):
    pass  # [NSGD] 函数体被裁剪


def containscommon(rout):
    pass  # [NSGD] 函数体被裁剪


def containsmodule(block):
    pass  # [NSGD] 函数体被裁剪


def hasbody(rout):
    pass  # [NSGD] 函数体被裁剪


def hascallstatement(rout):
    pass  # [NSGD] 函数体被裁剪


def istrue(var):
    pass  # [NSGD] 函数体被裁剪


def isfalse(var):
    pass  # [NSGD] 函数体被裁剪


class F2PYError(Exception):
    pass  # [NSGD] 类体被裁剪


class throw_error:
    pass  # [NSGD] 类体被裁剪


def l_and(*f):
    pass  # [NSGD] 函数体被裁剪


def l_or(*f):
    pass  # [NSGD] 函数体被裁剪


def l_not(f):
    pass  # [NSGD] 函数体被裁剪


def isdummyroutine(rout):
    pass  # [NSGD] 函数体被裁剪


def getfortranname(rout):
    pass  # [NSGD] 函数体被裁剪


def getmultilineblock(rout, blockname, comment=1, counter=0):
    pass  # [NSGD] 函数体被裁剪


def getcallstatement(rout):
    pass  # [NSGD] 函数体被裁剪


def getcallprotoargument(rout, cb_map={}):
    pass  # [NSGD] 函数体被裁剪


def getusercode(rout):
    pass  # [NSGD] 函数体被裁剪


def getusercode1(rout):
    pass  # [NSGD] 函数体被裁剪


def getpymethoddef(rout):
    pass  # [NSGD] 函数体被裁剪


def getargs(rout):
    pass  # [NSGD] 函数体被裁剪


def getargs2(rout):
    pass  # [NSGD] 函数体被裁剪


def getrestdoc(rout):
    pass  # [NSGD] 函数体被裁剪


def gentitle(name):
    pass  # [NSGD] 函数体被裁剪


def flatlist(lst):
    pass  # [NSGD] 函数体被裁剪


def stripcomma(s):
    pass  # [NSGD] 函数体被裁剪


def replace(str, d, defaultsep=''):
    pass  # [NSGD] 函数体被裁剪


def dictappend(rd, ar):
    pass  # [NSGD] 函数体被裁剪


def applyrules(rules, d, var={}):
    pass  # [NSGD] 函数体被裁剪
