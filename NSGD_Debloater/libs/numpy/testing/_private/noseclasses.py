import doctest
import nose

class NumpyDocTestFinder(doctest.DocTestFinder):
    pass

class NumpyOutputChecker(doctest.OutputChecker):
    pass

class NumpyDocTestCase(npd.DocTestCase):
    pass

class NumpyDoctest(npd.Doctest):
    pass

class Unplugger:
    pass

class KnownFailurePlugin(ErrorClassPlugin):
    pass

class FPUModeCheckPlugin(Plugin):
    pass

class NumpyTestProgram(nose.core.TestProgram):
    pass