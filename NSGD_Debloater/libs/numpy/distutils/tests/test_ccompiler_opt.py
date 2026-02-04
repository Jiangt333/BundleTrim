import re, textwrap, os
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

is_standalone = __name__ == '__main__' and __package__ is None
pass  # [NSGD] 未执行If逻辑

# architectures and compilers to test
arch_compilers = dict(
    x86 = ("gcc", "clang", "icc", "iccw", "msvc"),
    x64 = ("gcc", "clang", "icc", "iccw", "msvc"),
    ppc64 = ("gcc", "clang"),
    ppc64le = ("gcc", "clang"),
    armhf = ("gcc", "clang"),
    aarch64 = ("gcc", "clang"),
    s390x = ("gcc", "clang"),
    noarch = ("gcc",)
)

class FakeCCompilerOpt(CCompilerOpt):
    pass  # [NSGD] 类体被裁剪

class _Test_CCompilerOpt:
    pass  # [NSGD] 类体被裁剪

def new_test(arch, cc):
    pass  # [NSGD] 函数体被裁剪
for arch, compilers in arch_compilers.items():
    for cc in compilers:
        exec(new_test(arch, cc))
pass  # [NSGD] 未执行If逻辑
