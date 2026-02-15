for f in __all__:
    __import__(__name__ + '.' + f)
del f, ref_dir
__all__.extend(['__doc__'])