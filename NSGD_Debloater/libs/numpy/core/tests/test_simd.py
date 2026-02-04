# NOTE: Please avoid the use of numpy.testing since NPYV intrinsics
# may be involved in their functionality.
import pytest, math, re
import itertools
import operator
from numpy.core._simd import targets, clear_floatstatus, 
pass  # [NSGD] 闲置引用被裁剪

def check_floatstatus(divbyzero=False, overflow=False,
                      underflow=False, invalid=False,
                      all=False):
    pass  # [NSGD] 函数体被裁剪

class _Test_Utility:
    pass  # [NSGD] 类体被裁剪

class _SIMD_BOOL(_Test_Utility):
    pass  # [NSGD] 类体被裁剪

class _SIMD_INT(_Test_Utility):
    pass  # [NSGD] 类体被裁剪


class _SIMD_FP32(_Test_Utility):
    pass  # [NSGD] 类体被裁剪

class _SIMD_FP64(_Test_Utility):
    pass  # [NSGD] 类体被裁剪

class _SIMD_FP(_Test_Utility):
    pass  # [NSGD] 类体被裁剪

class _SIMD_ALL(_Test_Utility):
    pass  # [NSGD] 类体被裁剪

bool_sfx = ("b8", "b16", "b32", "b64")
int_sfx = ("u8", "s8", "u16", "s16", "u32", "s32", "u64", "s64")
fp_sfx  = ("f32", "f64")
all_sfx = int_sfx + fp_sfx
tests_registry = {
    bool_sfx: _SIMD_BOOL,
    int_sfx : _SIMD_INT,
    fp_sfx  : _SIMD_FP,
    ("f32",): _SIMD_FP32,
    ("f64",): _SIMD_FP64,
    all_sfx : _SIMD_ALL
}
for target_name, npyv in targets.items():
    simd_width = npyv.simd if npyv else ''
    pretty_name = target_name.split('__') # multi-target separator
    pass  # [NSGD] 未执行If逻辑

    skip = ""
    skip_sfx = dict()
    pass  # [NSGD] 未执行If逻辑

    for sfxes, cls in tests_registry.items():
        for sfx in sfxes:
            skip_m = skip_sfx.get(sfx, skip)
            inhr = (cls,)
            attr = dict(npyv=targets[target_name], sfx=sfx, target_name=target_name)
            tcls = type(f"Test{cls.__name__}_{simd_width}_{target_name}_{sfx}", inhr, attr)
            pass  # [NSGD] 未执行If逻辑
            globals()[tcls.__name__] = tcls
