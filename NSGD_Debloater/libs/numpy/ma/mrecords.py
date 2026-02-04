#  We should make sure that no field is called '_mask','mask','_fieldmask',
#  or whatever restricted keywords.  An idea would be to no bother in the
#  first place, and then rename the invalid fields with a trailing
#  underscore. Maybe we could just overload the parser function ?

from numpy.ma import (
    MaskedArray, nomask, )
import numpy.ma as ma
import warnings

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

_byteorderconv = np.core.records._byteorderconv


_check_fill_value = ma.core._check_fill_value


__all__ = [
    'MaskedRecords', 'mrecarray', 'fromarrays', 'fromrecords',
    'fromtextfile', 'addfield',
]

reserved_fields = ['_data', '_mask', '_fieldmask', 'dtype']


def _checknames(descr, names=None):
    pass  # [NSGD] 函数体被裁剪


def _get_fieldmask(self):
    pass  # [NSGD] 函数体被裁剪


class MaskedRecords(MaskedArray):
    pass  # [NSGD] 类体被裁剪


def _mrreconstruct(subtype, baseclass, baseshape, basetype,):
    pass  # [NSGD] 函数体被裁剪

mrecarray = MaskedRecords


###############################################################################
#                             Constructors                                    #
###############################################################################


def fromarrays(arraylist, dtype=None, shape=None, formats=None,
               names=None, titles=None, aligned=False, byteorder=None,
               fill_value=None):
    pass  # [NSGD] 函数体被裁剪


def fromrecords(reclist, dtype=None, shape=None, formats=None, names=None,
                titles=None, aligned=False, byteorder=None,
                fill_value=None, mask=nomask):
    pass  # [NSGD] 函数体被裁剪


def _guessvartypes(arr):
    pass  # [NSGD] 函数体被裁剪


def openfile(fname):
    pass  # [NSGD] 函数体被裁剪


def fromtextfile(fname, delimiter=None, commentchar='#', missingchar='',
                 varnames=None, vartypes=None,
                 *, delimitor=np._NoValue):
    pass  # [NSGD] 函数体被裁剪


def addfield(mrecord, newfield, newfieldname=None):
    pass  # [NSGD] 函数体被裁剪
