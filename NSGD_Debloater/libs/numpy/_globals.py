import enum
__ALL__ = ['ModuleDeprecationWarning', 'VisibleDeprecationWarning', '_NoValue', '_CopyMode']
if '_is_loaded' in globals():
    raise RuntimeError('Reloading numpy._globals is not allowed')

class ModuleDeprecationWarning(DeprecationWarning):
    pass
ModuleDeprecationWarning.__module__ = 'numpy'

class VisibleDeprecationWarning(UserWarning):
    pass
VisibleDeprecationWarning.__module__ = 'numpy'

class _NoValueType:

    def __new__(cls):
        if not cls.__instance:
            cls.__instance = super().__new__(cls)
        return cls.__instance

    def __repr__(self):
        return '<no value>'

class _CopyMode(enum.Enum):

    def __bool__(self):
        raise ValueError(f'{self} is neither True nor False.')
_CopyMode.__module__ = 'numpy'