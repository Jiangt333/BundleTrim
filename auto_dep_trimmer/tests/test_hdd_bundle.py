#!/usr/bin/env python3
"""
Quick integration test for Detailed HDD: Def-Use + atomic bundle pruning.
Runs HDD only (no Tracer) on a minimal library that matches the spec example.
"""
import os
import sys
import tempfile
import shutil

# Ensure core is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

LIB_SOURCE = '''
class HeavyFeature:
    def __init__(self):
        pass

feature_inst = HeavyFeature()

def useful_func():
    return True
'''

LAMBDA_SOURCE = '''
def handler(event, context):
    from libfoo import useful_func
    return useful_func()

if __name__ == "__main__":
    handler(None, None)
'''

def main():
    tmp = tempfile.mkdtemp(prefix="hdd_test_")
    try:
        lib_dir = os.path.join(tmp, "libfoo")
        os.makedirs(lib_dir, exist_ok=True)
        with open(os.path.join(lib_dir, "__init__.py"), "w") as f:
            f.write(LIB_SOURCE.strip())
        with open(os.path.join(tmp, "lambda.py"), "w") as f:
            f.write(LAMBDA_SOURCE.strip())

        # Covered: mark the lib file as having coverage so it gets detailed HDD
        lib_init = os.path.join(lib_dir, "__init__.py")
        covered_lines_map = {lib_init: {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}}

        from core.hdd import HDDController

        hdd = HDDController(
            target_script=os.path.join(tmp, "lambda.py"),
            library_paths=[lib_dir],
            protected_files=set(),
        )
        ok = hdd.prune(covered_lines_map)
        hdd.cleanup()

        if not ok:
            print("HDD prune returned False")
            return 1

        with open(lib_init, "r") as f:
            out = f.read()

        # Expect: class and assign replaced (pass + feature_inst = None), useful_func kept
        if "pass" not in out or "feature_inst = None" not in out:
            print("Expected 'pass' and 'feature_inst = None' in output")
            print("Got:", out)
            return 1
        if "def useful_func" not in out:
            print("Expected useful_func to be kept")
            print("Got:", out)
            return 1
        if "HeavyFeature" in out or "feature_inst = HeavyFeature()" in out:
            print("Expected HeavyFeature and its use to be removed")
            print("Got:", out)
            return 1

        print("test_hdd_bundle: OK (Def-Use + atomic bundle pruning)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
