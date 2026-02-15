import pathlib

class MismatchCAPIError(ValueError):
    pass

def get_api_versions(apiversion, codegen_dir):
    pass

def check_api_version(apiversion, codegen_dir):
    pass

def set_sig(sig):
    pass
for file in ['feature_detection_locale.h', 'feature_detection_math.h', 'feature_detection_cmath.h', 'feature_detection_misc.h', 'feature_detection_stdio.h']:
    with open(pathlib.Path(__file__).parent / file) as f:
        for line in f:
            set_sig(line)

def fname2def(name):
    pass

def sym2def(symbol):
    pass

def type2def(symbol):
    pass

def check_long_double_representation(cmd):
    pass

def pyod(filename):
    pass

def long_double_representation(lines):
    pass

def check_for_right_shift_internal_compiler_error(cmd):
    pass