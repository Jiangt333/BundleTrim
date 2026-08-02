

def test_dce_does_not_simplify_class_methods(tmp_path):
    from core.dead_code_elim import run_function_dead_code_elimination

    mod = tmp_path / "pkg" / "mod.py"
    mod.parent.mkdir(parents=True, exist_ok=True)
    mod.write_text(
        """
class FileHandle:
    def __init__(self):
        self.open()

    def open(self):
        self._fh = object()
        assert self._fh is not None

def unused_module_func():
    x = 1
    return 2
    y = 3
""".lstrip(),
        encoding="utf-8",
    )

    class Logger:
        def info(self, *args, **kwargs):
            pass
        def warning(self, *args, **kwargs):
            pass
        def debug(self, *args, **kwargs):
            pass

    run_function_dead_code_elimination([str(mod.parent)], Logger())
    text = mod.read_text(encoding="utf-8")
    assert "def open" in text
    assert "self._fh = object()" in text
    assert "assert self._fh is not None" in text
    assert "y = 3" not in text

