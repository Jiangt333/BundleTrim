import unittest
pass  # [NSGD] 闲置引用被裁剪

is_standalone = __name__ == '__main__' and __package__ is None
pass  # [NSGD] 未执行If逻辑

arch_compilers = dict(
    x86 = ("gcc", "clang", "icc", "iccw", "msvc"),
    x64 = ("gcc", "clang", "icc", "iccw", "msvc"),
    ppc64 = ("gcc", "clang"),
    ppc64le = ("gcc", "clang"),
    armhf = ("gcc", "clang"),
    aarch64 = ("gcc", "clang"),
    narch = ("gcc",)
)

class FakeCCompilerOpt(CCompilerOpt):
    pass  # [NSGD] 类体被裁剪

class _TestConfFeatures(FakeCCompilerOpt):
    pass  # [NSGD] 类体被裁剪

class TestConfFeatures(unittest.TestCase):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
