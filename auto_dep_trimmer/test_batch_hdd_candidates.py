import ast
from pathlib import Path

from core.hdd import (
    HDDController,
    _build_unified_def_use,
    _collect_mapping_like_class_scopes,
    _is_mapping_protocol_class_method,
)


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


def test_imports_do_not_enter_batch_but_still_prune_individually(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
import os
import sys
from math import sin
from math import cos
from math import tan
from math import sqrt
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "import os" not in text
    assert "import sys" not in text
    assert "from math import" not in text
    assert ctrl._stmt_type_stats["#1"]["removed"] == 2
    assert ctrl._stmt_type_stats["#2"]["removed"] == 4
    assert ctrl._oracle_stats["attempts"] == 6


def test_classdef_does_not_enter_batch_but_still_prunes_individually(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
class DropA:
    pass

class DropB:
    pass

class DropC:
    pass

class DropD:
    pass
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    for name in ("DropA", "DropB", "DropC", "DropD"):
        assert f"class {name}" not in text
    assert ctrl._stmt_type_stats["#6"]["removed"] == 4
    assert ctrl._oracle_stats["attempts"] == 4


def test_class_body_methods_do_not_enter_batch_but_still_prune_individually(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
class Holder:
    def drop_a(self):
        return 'a'

    def drop_b(self):
        return 'b'

    def drop_c(self):
        return 'c'

    def drop_d(self):
        return 'd'
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)
    ctrl._allow_class_def_dd = lambda filepath: False
    ctrl._allow_class_body_method_dd = lambda filepath: True

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "class Holder" in text
    for name in ("drop_a", "drop_b", "drop_c", "drop_d"):
        assert f"def {name}" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 4
    assert ctrl._oracle_stats["attempts"] == 4


def test_all_and_star_import_do_not_enter_batch(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
__all__ = ['a']
from math import *
def drop_a():
    return 'a'
def drop_b():
    return 'b'
def drop_c():
    return 'c'
def drop_d():
    return 'd'
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "__all__" in text
    assert "from math import *" not in text
    for name in ("drop_a", "drop_b", "drop_c", "drop_d"):
        assert f"def {name}" not in text
    assert ctrl._stmt_type_stats["#3"]["removed"] == 1
    assert ctrl._stmt_type_stats["#4"]["removed"] == 4

def test_class_body_special_dunder_assignments_are_not_hdd_candidates(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
class Holder:
    __slots__ = ("x",)
    __match_args__ = ("x",)

    def drop_me(self):
        return "drop"
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)
    ctrl._allow_class_def_dd = lambda filepath: False
    ctrl._allow_class_body_method_dd = lambda filepath: True

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "__slots__ = (" in text
    assert "__match_args__ = (" in text
    assert "__slots__ = None" not in text
    assert "__match_args__ = None" not in text
    assert "def drop_me" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 1
    assert ctrl._stmt_type_stats.get("#7", {}).get("removed", 0) == 0

def test_enum_class_members_are_not_hdd_candidates(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
import enum

class Kind(enum.IntEnum):
    A = 1
    B = 2

    def drop_me(self):
        return "drop"
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)
    ctrl._allow_class_def_dd = lambda filepath: False
    ctrl._allow_class_body_method_dd = lambda filepath: True

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "A = 1" in text
    assert "B = 2" in text
    assert "A = None" not in text
    assert "B = None" not in text
    assert "def drop_me" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 1
    assert ctrl._stmt_type_stats.get("#7", {}).get("removed", 0) == 0

def test_package_init_star_import_is_not_hdd_candidate(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "__init__.py"
    _write(
        mod,
        """
from .impl import *

def drop_me():
    return "drop"
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "from .impl import *" in text
    assert "def drop_me" not in text
    assert ctrl._stmt_type_stats.get("#3", {}).get("removed", 0) == 0
    assert ctrl._stmt_type_stats["#4"]["removed"] == 1



def test_protocol_class_methods_are_not_hdd_candidates(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
class FileLike:
    def read(self, size=-1):
        return b"data"

    def write(self, data):
        return len(data)

    def drop_me(self):
        return "drop"
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)
    ctrl._allow_class_def_dd = lambda filepath: False
    ctrl._allow_class_body_method_dd = lambda filepath: True

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "def read" in text
    assert "def write" in text
    assert "def drop_me" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 1


def test_mutable_mapping_copy_is_recognized_as_protocol_method():
    source = """
from collections.abc import MutableMapping


class CaseInsensitiveDict(MutableMapping):
    def copy(self):
        return type(self)()
""".lstrip()
    tree = ast.parse(source)
    mapping_scopes = _collect_mapping_like_class_scopes(tree)
    def_names, _use_stmts, _stmt_location, _all_stmts, _class_body_sids = _build_unified_def_use(tree)
    copy_stmt = next(stmt for stmt in ast.walk(tree) if isinstance(stmt, ast.FunctionDef) and stmt.name == "copy")
    copy_symbol = next(iter(def_names[id(copy_stmt)]))

    assert "CaseInsensitiveDict" in mapping_scopes
    assert _is_mapping_protocol_class_method(copy_symbol, copy_stmt, mapping_scopes)


def test_mapping_protocol_methods_are_not_hdd_candidates(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(
        mod,
        """
class CaseInsensitiveDict(dict):
    def __getitem__(self, key):
        return None

    def __setitem__(self, key, value):
        pass

    def __delitem__(self, key):
        pass

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0

    def copy(self):
        return type(self)()

    def drop_me(self):
        return "drop"
""".lstrip(),
    )
    ctrl = _make_controller(tmp_path, pkg)
    ctrl._allow_class_def_dd = lambda filepath: False
    ctrl._allow_class_body_method_dd = lambda filepath: True

    def oracle():
        ctrl._oracle_stats["attempts"] += 1
        return True

    ctrl._test = oracle
    ctrl._prune_file(str(mod))

    text = mod.read_text(encoding="utf-8")
    assert "def copy" in text
    assert "def drop_me" not in text
    assert ctrl._stmt_type_stats["#4"]["removed"] == 1
