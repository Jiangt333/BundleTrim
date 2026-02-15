import re
__all__ = ['NumpyVersion']

class NumpyVersion:

    def __init__(self, vstring):

    def _compare_version(self, other):
        return vercmp

    def _compare_pre_release(self, other):
        return vercmp

    def _compare(self, other):
        return vercmp

    def __lt__(self, other):
        return self._compare(other) < 0

    def __le__(self, other):
        return self._compare(other) <= 0

    def __eq__(self, other):
        return self._compare(other) == 0

    def __ne__(self, other):
        return self._compare(other) != 0

    def __gt__(self, other):
        return self._compare(other) > 0

    def __ge__(self, other):
        return self._compare(other) >= 0

    def __repr__(self):
        return 'NumpyVersion(%s)' % self.vstring