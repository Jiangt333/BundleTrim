import numpy as np


_kind_to_stem = {
    'u': 'uint',
    'i': 'int',
    'c': 'complex',
    'f': 'float',
    'b': 'bool',
    'V': 'void',
    'O': 'object',
    'M': 'datetime',
    'm': 'timedelta',
    'S': 'bytes',
    'U': 'str',
}


def _kind_name(dtype):
    try:
        return _kind_to_stem[dtype.kind]
    except KeyError as e:
        raise RuntimeError(
            "internal dtype error, unknown kind {!r}"
            .format(dtype.kind)
        ) from None


def __str__(dtype):
    pass  # [NSGD] 函数体被裁剪


def __repr__(dtype):
    pass  # [NSGD] 函数体被裁剪


def _unpack_field(dtype, offset, title=None):
    pass  # [NSGD] 函数体被裁剪


def _isunsized(dtype):
    pass  # [NSGD] 函数体被裁剪


def _construction_repr(dtype, include_align=False, short=False):
    pass  # [NSGD] 函数体被裁剪


def _scalar_str(dtype, short):
    pass  # [NSGD] 函数体被裁剪


def _byte_order_str(dtype):
    pass  # [NSGD] 函数体被裁剪


def _datetime_metadata_str(dtype):
    pass  # [NSGD] 函数体被裁剪


def _struct_dict_str(dtype, includealignedflag):
    pass  # [NSGD] 函数体被裁剪


def _aligned_offset(offset, alignment):
    pass  # [NSGD] 函数体被裁剪


def _is_packed(dtype):
    pass  # [NSGD] 函数体被裁剪


def _struct_list_str(dtype):
    pass  # [NSGD] 函数体被裁剪


def _struct_str(dtype, include_align):
    pass  # [NSGD] 函数体被裁剪


def _subarray_str(dtype):
    pass  # [NSGD] 函数体被裁剪


def _name_includes_bit_suffix(dtype):
    pass  # [NSGD] 函数体被裁剪


def _name_get(dtype):
    pass  # [NSGD] 函数体被裁剪
