from pathlib import Path
from types import SimpleNamespace

from core.rewriter import PreSlimRewriter


class FakeSymbolGraph:
    def __init__(self, files):
        self.files = {str(path): SimpleNamespace(module_name=path.stem, tree=None) for path in files}

    def get_module_info_by_path(self, filename):
        return self.files.get(str(filename))

    def module_live_graph_symbols(self, module_name):
        return {"live"}

    def is_live_symbol(self, module_name, name, scope=""):
        return False


def _write_candidate(path: Path, marker: str) -> None:
    path.write_text(
        f"def target():\n"
        f"    return {marker!r}\n",
        encoding="utf-8",
    )


def _make_rewriter(tmp_path, files, validate, monkeypatch=None, search_limit=None):
    if monkeypatch is not None and search_limit is not None:
        monkeypatch.setattr(PreSlimRewriter, "PRESLIM_SEARCH_ORACLE_LIMIT", search_limit)
    return PreSlimRewriter(
        [str(tmp_path)],
        {str(path): set() for path in files},
        FakeSymbolGraph(files),
        validate_callback=validate,
        strategy="aggressive",
    )


def _is_stubbed(path: Path) -> bool:
    return "pass" in path.read_text(encoding="utf-8")


def test_preslim_accepts_whole_batch_without_binary_search(tmp_path):
    files = [tmp_path / "a.py", tmp_path / "b.py"]
    for path in files:
        _write_candidate(path, path.stem)
    calls = {"n": 0}

    def validate():
        calls["n"] += 1
        return True, {"external_wait_seconds": 0.0}

    stats = _make_rewriter(tmp_path, files, validate).rewrite()

    assert calls["n"] == 1
    assert stats["files_accepted"] == 2
    assert stats["files_rollback"] == 0
    assert stats["batch_initial_failed"] == 0
    assert stats["batch_search_oracle_calls"] == 0
    assert all(_is_stubbed(path) for path in files)


def test_preslim_binary_search_restores_single_bad_file(tmp_path):
    good1 = tmp_path / "good1.py"
    bad = tmp_path / "bad.py"
    good2 = tmp_path / "good2.py"
    files = [good1, bad, good2]
    for path in files:
        _write_candidate(path, path.stem)

    def validate():
        if _is_stubbed(bad):
            return False, {"exception_type": "RuntimeError", "reason_snippet": "bad stub"}
        return True, {"external_wait_seconds": 0.0}

    stats = _make_rewriter(tmp_path, files, validate).rewrite()

    assert stats["batch_initial_failed"] == 1
    assert stats["files_accepted"] == 2
    assert stats["files_rollback"] == 1
    assert _is_stubbed(good1)
    assert not _is_stubbed(bad)
    assert _is_stubbed(good2)


def test_preslim_binary_search_finds_bad_files_in_both_halves(tmp_path):
    files = [tmp_path / name for name in ["good_left.py", "bad_left.py", "good_right.py", "bad_right.py"]]
    for path in files:
        _write_candidate(path, path.stem)
    bad_files = {tmp_path / "bad_left.py", tmp_path / "bad_right.py"}

    def validate():
        if any(_is_stubbed(path) for path in bad_files):
            return False, {"exception_type": "RuntimeError", "reason_snippet": "bad stub"}
        return True, {"external_wait_seconds": 0.0}

    stats = _make_rewriter(tmp_path, files, validate).rewrite()

    assert stats["files_accepted"] == 2
    assert stats["files_rollback"] == 2
    assert _is_stubbed(tmp_path / "good_left.py")
    assert not _is_stubbed(tmp_path / "bad_left.py")
    assert _is_stubbed(tmp_path / "good_right.py")
    assert not _is_stubbed(tmp_path / "bad_right.py")


def test_preslim_binary_search_budget_exhaustion_restores_unverified_group(tmp_path, monkeypatch):
    files = [tmp_path / name for name in ["bad.py", "good1.py", "good2.py"]]
    for path in files:
        _write_candidate(path, path.stem)
    bad = tmp_path / "bad.py"

    def validate():
        if _is_stubbed(bad):
            return False, {"exception_type": "RuntimeError", "reason_snippet": "bad stub"}
        return True, {"external_wait_seconds": 0.0}

    stats = _make_rewriter(tmp_path, files, validate, monkeypatch=monkeypatch, search_limit=1).rewrite()

    assert stats["budget_exhausted"] == 1
    assert stats["batch_search_oracle_calls"] == 1
    assert stats["files_accepted"] == 0
    assert stats["files_rollback"] == 3
    assert all(not _is_stubbed(path) for path in files)
