"""
Deprecated entry point: use the integrated CLI instead:

  python main.py --target-dir <DIR> --with-llm

This module forwards to main.main() after injecting --with-llm if missing.
"""
import os
import sys

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def main():
    argv = list(sys.argv)
    if "--with-llm" not in argv:
        # Insert after script name
        if len(argv) < 2:
            argv.append("--with-llm")
        else:
            argv.insert(1, "--with-llm")
    sys.argv = argv
    from main import main as main_entry

    main_entry()


if __name__ == "__main__":
    main()
