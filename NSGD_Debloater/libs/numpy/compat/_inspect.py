import types

__all__ = ['getargspec', 'formatargspec']

# ----------------------------------------------------------- type-checking
def ismethod(object):
    pass  # [NSGD] 函数体被裁剪

def isfunction(object):
    pass  # [NSGD] 函数体被裁剪

def iscode(object):
    pass  # [NSGD] 函数体被裁剪

# ------------------------------------------------ argument list extraction
# These constants are from Python's compile.h.
CO_OPTIMIZED, CO_NEWLOCALS, CO_VARARGS, CO_VARKEYWORDS = 1, 2, 4, 8

def getargs(co):
    pass  # [NSGD] 函数体被裁剪

def getargspec(func):
    pass  # [NSGD] 函数体被裁剪

def getargvalues(frame):
    pass  # [NSGD] 函数体被裁剪

def joinseq(seq):
    pass  # [NSGD] 函数体被裁剪

def strseq(object, convert, join=joinseq):
    pass  # [NSGD] 函数体被裁剪

def formatargspec(args, varargs=None, varkw=None, defaults=None,
                  formatarg=str,
                  formatvarargs=lambda name: '*' + name,
                  formatvarkw=lambda name: '**' + name,
                  formatvalue=lambda value: '=' + repr(value),
                  join=joinseq):
    pass  # [NSGD] 函数体被裁剪

def formatargvalues(args, varargs, varkw, locals,
                    formatarg=str,
                    formatvarargs=lambda name: '*' + name,
                    formatvarkw=lambda name: '**' + name,
                    formatvalue=lambda value: '=' + repr(value),
                    join=joinseq):
    pass  # [NSGD] 函数体被裁剪
