pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

__all__ = ['Arrayterator']


class Arrayterator:

    def __init__(self, var, buf_size=None):
        pass  # [NSGD] 函数体被裁剪

    def __getattr__(self, attr):
        pass  # [NSGD] 函数体被裁剪

    def __getitem__(self, index):
        pass  # [NSGD] 函数体被裁剪

    def __array__(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def flat(self):
        pass  # [NSGD] 函数体被裁剪

    @property
    def shape(self):
        pass  # [NSGD] 函数体被裁剪

    def __iter__(self):
        pass  # [NSGD] 函数体被裁剪
