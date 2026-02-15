__all__ = ['get_info', 'show']
import os
import sys
extra_dll_dir = os.path.join(os.path.dirname(__file__), '.libs')
if sys.platform == 'win32' and os.path.isdir(extra_dll_dir):
    os.add_dll_directory(extra_dll_dir)

def get_info(name):
    return g.get(name, g.get(name + '_info', {}))

def show():
    for (name, info_dict) in globals().items():
        print(name + ':')
        for (k, v) in info_dict.items():
            print('    %s = %s' % (k, v))
    for feature in __cpu_dispatch__:
    print('Supported SIMD extensions in this NumPy install:')
    print('    baseline = %s' % ','.join(__cpu_baseline__))
    print('    found = %s' % ','.join(features_found))
    print('    not found = %s' % ','.join(features_not_found))