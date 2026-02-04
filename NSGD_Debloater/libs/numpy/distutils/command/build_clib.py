import os
pass  # [NSGD] 闲置引用被裁剪
import shutil
from distutils.command.build_clib import build_clib as old_build_clib
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

# Fix Python distutils bug sf #1718574:
_l = old_build_clib.user_options
for _i in range(len(_l)):
    pass  # [NSGD] 未执行If逻辑
#


class build_clib(old_build_clib):
    pass  # [NSGD] 类体被裁剪
