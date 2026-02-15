import contextlib
import contextvars
from .overrides import set_module
from .umath import UFUNC_BUFSIZE_DEFAULT, ERR_IGNORE, ERR_WARN, ERR_RAISE, ERR_CALL, ERR_PRINT, ERR_LOG, ERR_DEFAULT, SHIFT_DIVIDEBYZERO, SHIFT_OVERFLOW, SHIFT_UNDERFLOW, SHIFT_INVALID
from . import umath
__all__ = ['seterr', 'geterr', 'setbufsize', 'getbufsize', 'seterrcall', 'geterrcall', 'errstate', '_no_nep50_warning']
_errdict = {'ignore': ERR_IGNORE, 'warn': ERR_WARN, 'raise': ERR_RAISE, 'call': ERR_CALL, 'print': ERR_PRINT, 'log': ERR_LOG}
_errdict_rev = {value: key for (key, value) in _errdict.items()}

@set_module('numpy')
def seterr(all=None, divide=None, over=None, under=None, invalid=None):
    pyvals = umath.geterrobj()
    old = geterr()
    if divide is None:
        divide = all or old['divide']
    if over is None:
        over = all or old['over']
    if under is None:
        under = all or old['under']
    if invalid is None:
        invalid = all or old['invalid']
    maskvalue = (_errdict[divide] << SHIFT_DIVIDEBYZERO) + (_errdict[over] << SHIFT_OVERFLOW) + (_errdict[under] << SHIFT_UNDERFLOW) + (_errdict[invalid] << SHIFT_INVALID)
    pyvals[1] = maskvalue
    umath.seterrobj(pyvals)
    return old

@set_module('numpy')
def geterr():
    maskvalue = umath.geterrobj()[1]
    mask = 7
    res = {}
    val = maskvalue >> SHIFT_DIVIDEBYZERO & mask
    res['divide'] = _errdict_rev[val]
    val = maskvalue >> SHIFT_OVERFLOW & mask
    res['over'] = _errdict_rev[val]
    val = maskvalue >> SHIFT_UNDERFLOW & mask
    res['under'] = _errdict_rev[val]
    val = maskvalue >> SHIFT_INVALID & mask
    res['invalid'] = _errdict_rev[val]
    return res

@set_module('numpy')
def setbufsize(size):
    umath.seterrobj(pyvals)
    return old

@set_module('numpy')
def getbufsize():
    return umath.geterrobj()[0]

@set_module('numpy')
def seterrcall(func):
    umath.seterrobj(pyvals)
    return old

@set_module('numpy')
def geterrcall():
    return umath.geterrobj()[2]

class _unspecified:
    pass
_Unspecified = _unspecified()

@set_module('numpy')
class errstate(contextlib.ContextDecorator):

    def __init__(self, *, call=_Unspecified, **kwargs):
        self.call = call
        self.kwargs = kwargs

    def __enter__(self):
        self.oldstate = seterr(**self.kwargs)
        if self.call is not _Unspecified:

    def __exit__(self, *exc_info):
        seterr(**self.oldstate)
        if self.call is not _Unspecified:
            seterrcall(self.oldcall)

def _setdef():
    defval = [UFUNC_BUFSIZE_DEFAULT, ERR_DEFAULT, None]
    umath.seterrobj(defval)
_setdef()
NO_NEP50_WARNING = contextvars.ContextVar('_no_nep50_warning', default=False)

@set_module('numpy')
@contextlib.contextmanager
def _no_nep50_warning():
    pass