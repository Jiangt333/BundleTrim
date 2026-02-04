from setuptools.command.develop import develop as old_develop

class develop(old_develop):
    pass  # [NSGD] 类体被裁剪
