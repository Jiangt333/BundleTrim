from pathlib import Path

from core.hdd import HDDController


def _write(path: Path, source: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def _make_controller(tmp_path, protected_files=None):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    target = tmp_path / "lambda.py"
    _write(target, "def handler(event, context=None):\n    return None\n")
    return HDDController(
        target_script=str(target),
        library_paths=[str(pkg)],
        output_dir=str(tmp_path),
        protected_files={str(p) for p in (protected_files or set())},
        strategy="aggressive",
    )


def test_batch_fast_prune_all_candidates_pass_once(tmp_path):
    ctrl = _make_controller(tmp_path)
    files = [tmp_path / "pkg" / f"m{i}.py" for i in range(4)]
    for idx, path in enumerate(files):
        _write(path, f"value = {idx}\n")

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    removed, failed = ctrl._batch_fast_prune_files([str(p) for p in files])

    assert set(removed) == {str(p) for p in files}
    assert failed == []
    assert ctrl._oracle_stats["attempts"] == 1
    assert ctrl._stmt_type_stats["#99"] == {
        "type": "FastPrune(file)",
        "attempts": 4,
        "removed": 4,
        "failed": 0,
    }
    for path in files:
        assert path.read_text(encoding="utf-8").startswith("pass\n")


def test_batch_fast_prune_bisects_and_restores_multiple_failed_files(tmp_path):
    ctrl = _make_controller(tmp_path)
    files = [tmp_path / "pkg" / name for name in ["a.py", "b.py", "c.py", "d.py"]]
    for path in files:
        _write(path, f"NAME = {path.stem!r}\n")
    unsafe = {str(tmp_path / "pkg" / "b.py"), str(tmp_path / "pkg" / "d.py")}

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        for fpath in unsafe:
            if Path(fpath).read_text(encoding="utf-8").startswith("pass\n"):
                return False
        return True

    ctrl._test = oracle
    removed, failed = ctrl._batch_fast_prune_files([str(p) for p in files])

    assert set(removed) == {str(tmp_path / "pkg" / "a.py"), str(tmp_path / "pkg" / "c.py")}
    assert set(failed) == unsafe
    assert (tmp_path / "pkg" / "a.py").read_text(encoding="utf-8").startswith("pass\n")
    assert (tmp_path / "pkg" / "c.py").read_text(encoding="utf-8").startswith("pass\n")
    assert (tmp_path / "pkg" / "b.py").read_text(encoding="utf-8") == "NAME = 'b'\n"
    assert (tmp_path / "pkg" / "d.py").read_text(encoding="utf-8") == "NAME = 'd'\n"
    assert ctrl._stmt_type_stats["#99"] == {
        "type": "FastPrune(file)",
        "attempts": 4,
        "removed": 2,
        "failed": 2,
    }
    assert ctrl._oracle_stats["attempts"] > 1


def test_batch_fast_prune_skips_protected_empty_and_missing_files(tmp_path):
    protected = tmp_path / "pkg" / "protected.py"
    ctrl = _make_controller(tmp_path, protected_files={protected})
    removable = tmp_path / "pkg" / "removable.py"
    empty = tmp_path / "pkg" / "empty.py"
    missing = tmp_path / "pkg" / "missing.py"
    _write(removable, "value = 1\n")
    _write(protected, "value = 2\n")
    _write(empty, "\n")

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    removed, failed = ctrl._batch_fast_prune_files(
        [str(removable), str(protected), str(empty), str(missing)]
    )

    assert removed == [str(removable)]
    assert failed == []
    assert removable.read_text(encoding="utf-8").startswith("pass\n")
    assert protected.read_text(encoding="utf-8") == "value = 2\n"
    assert empty.read_text(encoding="utf-8") == "\n"
    assert ctrl._stmt_type_stats["#99"] == {
        "type": "FastPrune(file)",
        "attempts": 1,
        "removed": 1,
        "failed": 0,
    }
