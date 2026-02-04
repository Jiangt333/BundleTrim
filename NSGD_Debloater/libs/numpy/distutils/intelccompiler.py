import platform

from distutils.unixccompiler import UnixCCompiler
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 未执行If逻辑


class IntelCCompiler(UnixCCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelItaniumCCompiler(IntelCCompiler):
    pass  # [NSGD] 类体被裁剪


class IntelEM64TCCompiler(UnixCCompiler):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
