"""
Ensure lambda.py can be run as a script for tracer/oracle (python lambda.py).
If 'if __name__ == "__main__":' is missing, inject a block that loads data.json and calls handler().
"""
import re
import os


# Default handler name used by most serverless lambdas
DEFAULT_HANDLER = "handler"

# Standard data.json key for test list (serverless-bench format)
TESTS_KEY = "tests"
EVENT_KEY = "event"


def _has_main_guard(source: str) -> bool:
    """Return True if source contains if __name__ == "__main__": (or single-quote variant)."""
    # Allow for variations: __name__ == "__main__" or '__main__', with or without spaces
    pattern = r'if\s+__name__\s*==\s*["\']__main__["\']\s*:'
    return bool(re.search(pattern, source))


def _has_import_json(source: str) -> bool:
    """Return True if 'import json' or 'from json import' appears at module level."""
    return bool(re.search(r"^\s*import\s+json\b", source, re.MULTILINE)) or bool(
        re.search(r"^\s*from\s+json\s+import\b", source, re.MULTILINE)
    )


def ensure_lambda_main(
    lambda_path: str,
    handler_name: str = DEFAULT_HANDLER,
    test_file: str = "data.json",
) -> bool:
    """
    If lambda_path does not contain 'if __name__ == "__main__":', append a block that:
    - loads test_file (default data.json) and calls handler_name for each test event.
    Returns True if the file was modified, False if it already had a main guard.
    """
    with open(lambda_path, "r", encoding="utf-8") as f:
        source = f.read()

    if _has_main_guard(source):
        return False

    need_import_json = not _has_import_json(source)
    lines = []
    if need_import_json:
        lines.append("import json")
    lines.append("")
    lines.append('if __name__ == "__main__":')
    lines.append(f'    with open({repr(test_file)}, "r", encoding="utf-8") as f:')
    lines.append("        data = json.load(f)")
    lines.append("    tests = data.get(\"tests\", [data]) if isinstance(data, dict) else [data]")
    lines.append("    for entry in tests:")
    lines.append("        event = entry.get(\"event\", entry) if isinstance(entry, dict) else entry")
    lines.append(f"        {handler_name}(event)")
    block = "\n".join(lines)

    # If we need to add import json, insert at the beginning after any shebang/docstring
    if need_import_json:
        source = source.lstrip()
        if source.startswith("#!"):
            idx = source.find("\n") + 1
            source = source[:idx] + "import json\n" + source[idx:]
        else:
            source = "import json\n" + source
    # Append main block
    to_write = source.rstrip()
    if not to_write.endswith("\n"):
        to_write += "\n"
    to_write += "\n" + block + "\n"

    with open(lambda_path, "w", encoding="utf-8") as f:
        f.write(to_write)
    return True
