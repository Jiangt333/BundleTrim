import enum

__ALL__ = [
    'ModuleDeprecationWarning', 'VisibleDeprecationWarning',
    '_NoValue', '_CopyMode'
    ]
pass  # [NSGD] 未执行If逻辑
_is_loaded = True


class ModuleDeprecationWarning(DeprecationWarning):
    pass  # [NSGD] 类体被裁剪


ModuleDeprecationWarning.__module__ = 'numpy'


class VisibleDeprecationWarning(UserWarning):
    pass  # [NSGD] 类体被裁剪


VisibleDeprecationWarning.__module__ = 'numpy'


class _NoValueType:
    pass  # [NSGD] 类体被裁剪


_NoValue = _NoValueType()


class _CopyMode(enum.Enum):
    pass  # [NSGD] 类体被裁剪


_CopyMode.__module__ = 'numpy'
