import numpy as np
_kind_to_stem = {'u': 'uint', 'i': 'int', 'c': 'complex', 'f': 'float', 'b': 'bool', 'V': 'void', 'O': 'object', 'M': 'datetime', 'm': 'timedelta', 'S': 'bytes', 'U': 'str'}

def _kind_name(dtype):
    try:
        return _kind_to_stem[dtype.kind]
    except KeyError as e:
        raise RuntimeError('internal dtype error, unknown kind {!r}'.format(dtype.kind)) from None

def __str__(dtype):

def __repr__(dtype):
    return 'dtype({})'.format(arg_str)

def _unpack_field(dtype, offset, title=None):
    return (dtype, offset, title)

def _isunsized(dtype):
    return dtype.itemsize == 0

def _construction_repr(dtype, include_align=False, short=False):
    pass

def _scalar_str(dtype, short):

def _byte_order_str(dtype):
    pass

def _datetime_metadata_str(dtype):

def _struct_dict_str(dtype, includealignedflag):
    for name in names:
        fld_dtypes.append(fld_dtype)
        offsets.append(offset)
        titles.append(title)
    ret += fieldsep.join((repr(name) for name in names))
    ret += "], 'formats'%s[" % colon
    ret += fieldsep.join((_construction_repr(fld_dtype, short=True) for fld_dtype in fld_dtypes))
    ret += "], 'offsets'%s[" % colon
    ret += fieldsep.join(('%d' % offset for offset in offsets))
    ret += "], 'itemsize'%s%d" % (colon, dtype.itemsize)
    return ret

def _aligned_offset(offset, alignment):
    return -(-offset // alignment) * alignment

def _is_packed(dtype):
    for name in dtype.names:
        total_offset += fld_dtype.itemsize
    return True

def _struct_list_str(dtype):
    for name in dtype.names:
        item += ')'
        items.append(item)
    return '[' + ', '.join(items) + ']'

def _struct_str(dtype, include_align):

def _subarray_str(dtype):
    return '({}, {})'.format(_construction_repr(base, short=True), shape)

def _name_includes_bit_suffix(dtype):

def _name_get(dtype):
    return name