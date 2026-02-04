import textwrap

# We put them here since they could be easily reused outside numpy.distutils

def check_inline(cmd):
    pass  # [NSGD] 函数体被裁剪


def check_restrict(cmd):
    pass  # [NSGD] 函数体被裁剪


def check_compiler_gcc(cmd):
    pass  # [NSGD] 函数体被裁剪


def check_gcc_version_at_least(cmd, major, minor=0, patchlevel=0):
    pass  # [NSGD] 函数体被裁剪


def check_gcc_function_attribute(cmd, attribute, name):
    pass  # [NSGD] 函数体被裁剪


def check_gcc_function_attribute_with_intrinsics(cmd, attribute, name, code,
                                                include):
    pass  # [NSGD] 函数体被裁剪


def check_gcc_variable_attribute(cmd, attribute):
    pass  # [NSGD] 函数体被裁剪
