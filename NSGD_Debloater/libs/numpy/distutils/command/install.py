import sys
pass  # [NSGD] 未执行If逻辑
pass  # [NSGD] 闲置引用被裁剪

old_install = old_install_mod.install

class install(old_install):
    pass  # [NSGD] 类体被裁剪
