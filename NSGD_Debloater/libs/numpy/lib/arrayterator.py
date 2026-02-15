from operator import mul
from functools import reduce
__all__ = ['Arrayterator']

class Arrayterator:

    def __init__(self, var, buf_size=None):

    def __getattr__(self, attr):
        return getattr(self.var, attr)

    def __getitem__(self, index):
        for slice_ in index:
        for (i, (start, stop, step, slice_)) in enumerate(zip(self.start, self.stop, self.step, index)):
        return out

    def __array__(self):
        return self.var[slice_]

    @property
    def flat(self):
        for block in self:
            yield from block.flat

    @property
    def shape(self):
        return tuple(((stop - start - 1) // step + 1 for (start, stop, step) in zip(self.start, self.stop, self.step)))

    def __iter__(self):
        while True:
            for i in range(ndims - 1, -1, -1):
            yield self.var[slice_]
            for i in range(ndims - 1, 0, -1):