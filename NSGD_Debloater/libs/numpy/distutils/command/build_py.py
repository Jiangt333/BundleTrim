from distutils.command.build_py import build_py as old_build_py
pass  # [NSGD] 闲置引用被裁剪

class build_py(old_build_py):
    pass  # [NSGD] 类体被裁剪
