import unittest

class FakeCCompilerOpt(CCompilerOpt):
    pass

class _TestConfFeatures(FakeCCompilerOpt):
    pass

class TestConfFeatures(unittest.TestCase):
    pass