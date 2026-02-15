"""Subset of inspect module from upstream python

We use this instead of upstream because upstream inspect is slow to import, and
significantly contributes to numpy import times. Importing this copy has almost
no overhead.

"""
import types
__all__ = ['getargspec', 'formatargspec']

def ismethod(object):
    pass
    pass

def isfunction(object):
    pass
    pass

def iscode(object):
    pass
    pass
(CO_OPTIMIZED, CO_NEWLOCALS, CO_VARARGS, CO_VARKEYWORDS) = (1, 2, 4, 8)

def getargs(co):
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass

def getargspec(func):
    pass
    pass
    pass
    pass
    pass

def getargvalues(frame):
    pass
    pass
    pass

def joinseq(seq):
    pass

def strseq(object, convert, join=joinseq):
    pass
    pass

def formatargspec(args, varargs=None, varkw=None, defaults=None, formatarg=str, formatvarargs=lambda name: '*' + name, formatvarkw=lambda name: '**' + name, formatvalue=lambda value: '=' + repr(value), join=joinseq):
    pass
    pass
    pass
    pass
    pass
    pass
    pass

def formatargvalues(args, varargs, varkw, locals, formatarg=str, formatvarargs=lambda name: '*' + name, formatvarkw=lambda name: '**' + name, formatvalue=lambda value: '=' + repr(value), join=joinseq):
    pass
    pass
    pass
    pass
    pass
    pass