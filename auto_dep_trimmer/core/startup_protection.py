import os


def is_startup_critical_file(filepath: str) -> bool:
    path = os.path.abspath(filepath)
    base = os.path.basename(path)
    if base in {"sitecustomize.py", "usercustomize.py"}:
        return True
    parent = os.path.basename(os.path.dirname(path))
    if parent == "_distutils_hack" and base == "__init__.py":
        return True
    return False
