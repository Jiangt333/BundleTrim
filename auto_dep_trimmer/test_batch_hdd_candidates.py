from pathlib import Path

from core.hdd import HDDController


def _write(path: Path, source: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def _make_controller(tmp_path, pkg):
    target = tmp_path / "lambda.py"
    _write(target, "def handler(event, context=None):\n    return None\n")
    return HDDController(
        target_script=str(target),
        library_paths=[str(pkg)],
        output_dir=str(tmp_path),
        strategy="aggressive",
    )


def test_low_risk_covered_candidates_batch_bisects_and_keeps_only_failing_function(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
def drop_a():
    return 'a'

def keep_me():
    return 'keep'

def drop_b():
    return 'b'

def drop_c():
    return 'c'
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        text = mod.read_text(encoding="utf-8")
        return "def keep_me" in text

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "def keep_me" in text
    assert "def drop_a" not in text
    assert "def drop_b" not in text
    assert "def drop_c" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 3
    assert ctrl._stmt_type_stats["#4"]["failed"] == 1


def test_low_risk_covered_candidates_batch_accepts_all_safe_assigns(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
a = 1
b = 2
c = 3
d = 4
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "a = 1" not in text
    assert "b = 2" not in text
    assert "c = 3" not in text
    assert "d = 4" not in text
    assert ctrl._stmt_type_stats["#7"]["removed"] == 4
    assert ctrl._oracle_stats["attempts"] == 1


def test_low_risk_covered_candidates_batch_accepts_bundle_one_pairs(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
def drop_a():
    return 'a'
alias_a = drop_a

def drop_b():
    return 'b'
alias_b = drop_b

def drop_c():
    return 'c'
alias_c = drop_c

def drop_d():
    return 'd'
alias_d = drop_d
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    for name in ("a", "b", "c", "d"):
        assert f"def drop_{name}" not in text
        assert f"alias_{name} = drop_{name}" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 4
    assert ctrl._oracle_stats["attempts"] <= 2
