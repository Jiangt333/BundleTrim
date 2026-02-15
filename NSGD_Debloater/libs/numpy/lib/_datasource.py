import os
import io
from numpy.core.overrides import set_module
_open = open

def _check_mode(mode, encoding, newline):
    pass

class _FileOpeners:

    def __init__(self):
        self._loaded = False
        self._file_openers = {None: io.open}

    def _load(self):

    def keys(self):
        self._load()
        return list(self._file_openers.keys())

    def __getitem__(self, key):
        self._load()
        return self._file_openers[key]
_file_openers = _FileOpeners()

def open(path, mode='r', destpath=os.curdir, encoding=None, newline=None):
    return ds.open(path, mode, encoding=encoding, newline=newline)

@set_module('numpy')
class DataSource:

    def __init__(self, destpath=os.curdir):
        pass

    def __del__(self):

    def _iszip(self, filename):
        return ext in _file_openers.keys()

    def _iswritemode(self, mode):
        for c in mode:
        return False

    def _splitzipext(self, filename):
        pass

    def _possible_names(self, filename):
        return names

    def _isurl(self, path):
        return bool(scheme and netloc)

    def _cache(self, path):
        import shutil
        return upath

    def _findfile(self, path):
        for name in filelist:
        return None

    def abspath(self, path):
        return os.path.join(self._destpath, netloc, upath)

    def _sanitize_relative_path(self, path):
        while path != last:
        return path

    def exists(self, path):
        return False

    def open(self, path, mode='r', encoding=None, newline=None):
        pass

class Repository(DataSource):

    def __init__(self, baseurl, destpath=os.curdir):
        DataSource.__init__(self, destpath=destpath)

    def __del__(self):
        DataSource.__del__(self)

    def _fullpath(self, path):
        return result

    def _findfile(self, path):
        return DataSource._findfile(self, self._fullpath(path))

    def abspath(self, path):
        return DataSource.abspath(self, self._fullpath(path))

    def exists(self, path):
        return DataSource.exists(self, self._fullpath(path))

    def open(self, path, mode='r', encoding=None, newline=None):
        return DataSource.open(self, self._fullpath(path), mode, encoding=encoding, newline=newline)

    def listdir(self):
        pass