"""
Test for _wake_up_blocked fix: partial invalidation.

Simulates the scenario from the pandas trimming log:
  (__init__.py, "ArrowDtype") is blocked by 4 unified dependency blockers:
    - <dep>:pandas._testing.ArrowDtype
    - <dep>:pandas.core.reshape.merge.ArrowDtype
    - <dep>:pandas.io.json._json.ArrowDtype
    - <dep>:pandas.io.parsers.base_parser.ArrowDtype

When _testing removes ArrowDtype (wake-up 1), only that blocker should be removed.
The cache entry should survive with the other 3 blockers, so that when merge.py
later removes ArrowDtype (wake-up 2), the entry can still be found and woken.

BUG (before fix):
  wake-up 1 → _invalidate_entry → removes cache_key from ALL 4 blocker keys
  → wake-up 2 finds empty _blocked_by → silent failure → __init__.py never re-dirtied

FIX:
  wake-up 1 → only removes <dep>:pandas._testing.ArrowDtype from entry's blockers
  → entry retained in _failure_entries with remaining 3 blockers
  → wake-up 2 correctly finds and removes another blocker
  → ... after all 4 removed → full invalidate + dirty

This test directly exercises _wake_up_blocked on a minimally-configured HDDController.
"""

import ast
import logging
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from core.hdd import HDDController
from core.symbol_graph import ModuleInfo, Provider, SymbolRecord


def _make_controller():
    """Create a minimal HDDController in a temp directory for testing."""
    tmp = tempfile.mkdtemp(prefix="hdd_test_")
    lib_dir = os.path.join(tmp, "pkg")
    os.makedirs(lib_dir)
    # Create minimal files so constructor doesn't crash
    with open(os.path.join(lib_dir, "__init__.py"), "w") as f:
        f.write("pass\n")
    with open(os.path.join(tmp, "lambda.py"), "w") as f:
        f.write("import pkg\n")
    ctrl = HDDController(
        target_script=os.path.join(tmp, "lambda.py"),
        library_paths=[lib_dir],
        symbol_graph=None,
    )
    ctrl._tmpdir = tmp  # for cleanup
    _TMPDIRS.append(tmp)
    return ctrl


_TMPDIRS = []


def _write(path, source):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(source)


def _setup_pandas_arrow_static_imports(ctrl):
    root = ctrl._tmpdir
    pandas_dir = os.path.join(root, "pandas")
    init_py = os.path.join(pandas_dir, "__init__.py")
    importers = {
        "pandas._testing": os.path.join(pandas_dir, "_testing.py"),
        "pandas.core.reshape.merge": os.path.join(pandas_dir, "core", "reshape", "merge.py"),
        "pandas.io.json._json": os.path.join(pandas_dir, "io", "json", "_json.py"),
        "pandas.io.parsers.base_parser": os.path.join(pandas_dir, "io", "parsers", "base_parser.py"),
    }
    _write(init_py, "from pandas.core.api import ArrowDtype\n")
    for fpath in importers.values():
        _write(fpath, "from pandas import ArrowDtype\n")

    ctrl.library_paths = [pandas_dir]
    ctrl._package_roots = {"pandas": pandas_dir}
    ctrl._build_cross_imports([init_py, *importers.values()])
    return init_py, importers


def test_partial_wake_up():
    """Resolved static blockers should wake one-by-one using real import edges."""
    ctrl = _make_controller()
    ctrl.logger.setLevel(logging.DEBUG)
    init_py, importers = _setup_pandas_arrow_static_imports(ctrl)

    cache_key = (init_py, "ArrowDtype")
    blockers = ctrl._build_blockers(
        "ArrowDtype", init_py, "ImportError: cannot import name 'ArrowDtype'"
    )
    ctrl._cache_failure_entry(cache_key, blockers, init_py)
    assert len(blockers) == 4

    _write(importers["pandas._testing"], "pass\n")
    ctrl._invalidate_source_caches(importers["pandas._testing"])
    ctrl._wake_up_blocked("pandas._testing", "ArrowDtype")

    assert cache_key in ctrl._failure_entries
    remaining = ctrl._failure_entries[cache_key]["blockers"]
    assert len(remaining) == 3
    assert init_py not in ctrl._dirty_files

    _write(importers["pandas.core.reshape.merge"], "pass\n")
    ctrl._invalidate_source_caches(importers["pandas.core.reshape.merge"])
    ctrl._wake_up_blocked("pandas.core.reshape.merge", "ArrowDtype")

    assert cache_key in ctrl._failure_entries
    remaining = ctrl._failure_entries[cache_key]["blockers"]
    assert len(remaining) == 2
    assert init_py not in ctrl._dirty_files

    _write(importers["pandas.io.json._json"], "pass\n")
    ctrl._invalidate_source_caches(importers["pandas.io.json._json"])
    ctrl._wake_up_blocked("pandas.io.json._json", "ArrowDtype")

    assert cache_key in ctrl._failure_entries
    remaining = ctrl._failure_entries[cache_key]["blockers"]
    assert len(remaining) == 1

    _write(importers["pandas.io.parsers.base_parser"], "pass\n")
    ctrl._invalidate_source_caches(importers["pandas.io.parsers.base_parser"])
    ctrl._wake_up_blocked(
        "pandas.io.parsers.base_parser", "ArrowDtype",
        current_filepath=importers["pandas.io.parsers.base_parser"],
    )

    assert cache_key not in ctrl._failure_entries
    assert init_py in ctrl._dirty_files
    assert ctrl._woke_names.get(init_py) == {("", "ArrowDtype")}
    for blocker in blockers:
        assert cache_key not in ctrl._blocked_by.get(blocker, set())
        wake_key = ctrl._blocker_wake_key(blocker)
        assert cache_key not in ctrl._blocked_by.get(wake_key, set())

def test_static_import_alias_uses_local_name_for_blocker_and_wake():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")
    with open(provider_init, "w") as f:
        f.write("def Foo():\n    return 1\n")
    with open(consumer_init, "w") as f:
        f.write("from provider import Foo as Bar\n")

    ctrl.library_paths = [provider_dir, consumer_dir]
    ctrl._package_roots = {
        "provider": provider_dir,
        "consumer": consumer_dir,
    }
    ctrl._build_cross_imports([provider_init, consumer_init])

    blockers = ctrl._build_blockers("Foo", provider_init, "ImportError: cannot import name 'Foo'")
    cache_key = (provider_init, "Foo")
    ctrl._cache_failure_entry(cache_key, blockers, provider_init)

    expected = ctrl._dep_blocker_id("consumer", "Bar")
    assert blockers == {expected}
    assert ctrl._blocked_by.get("<dep>:consumer.Bar") == {cache_key}
    alive, reason = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=provider_init)
    assert alive is True
    assert "Bar" in reason

    other_dir = os.path.join(root, "other")
    os.makedirs(other_dir, exist_ok=True)
    other_init = os.path.join(other_dir, "__init__.py")
    with open(other_init, "w") as f:
        f.write("def Foo():\n    return 2\n")
    ctrl.library_paths.append(other_dir)
    ctrl._package_roots["other"] = other_dir
    with open(consumer_init, "w") as f:
        f.write("from other import Foo as Bar\n")
    ctrl._invalidate_source_caches(consumer_init)
    alive_after_retarget, _ = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=provider_init)
    assert alive_after_retarget is False

    with open(consumer_init, "w") as f:
        f.write("pass\n")
    ctrl._invalidate_source_caches(consumer_init)
    alive_after_delete, _ = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=provider_init)
    assert alive_after_delete is False

    ctrl._wake_up_blocked("consumer", "Bar", current_filepath=consumer_init)
    assert cache_key not in ctrl._failure_entries
    assert provider_init in ctrl._dirty_files
    assert ctrl._woke_names.get(provider_init) == {("", "Foo")}


def _cache_static_blocker(ctrl, entry_filepath, entry_name, blocker_module, blocker_name):
    cache_key = (entry_filepath, entry_name)
    blocker = ctrl._dep_blocker_id(blocker_module, blocker_name)
    ctrl._failure_entries[cache_key] = {
        "blockers": {blocker},
        "filepath": entry_filepath,
    }
    ctrl._blocked_by.setdefault(blocker, set()).add(cache_key)
    return cache_key


def test_partial_wake_trims_blocker_origins():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")
    _write(provider_init, "def side_a():\n    return 1\ndef side_b():\n    return 2\n")
    _write(
        consumer_init,
        "from provider import side_a as use_a, side_b as use_b\n",
    )

    ctrl.library_paths = [provider_dir, consumer_dir]
    ctrl._package_roots = {
        "provider": provider_dir,
        "consumer": consumer_dir,
    }
    ctrl._build_cross_imports([provider_init, consumer_init])

    cache_key = (provider_init, "primary")
    blockers = {
        ctrl._dep_blocker_id("consumer", "use_a"),
        ctrl._dep_blocker_id("consumer", "use_b"),
    }
    origins = {
        ctrl._dep_blocker_id("consumer", "use_a"): {("provider", "side_a")},
        ctrl._dep_blocker_id("consumer", "use_b"): {("provider", "side_b")},
    }
    ctrl._cache_failure_entry(
        cache_key, blockers, provider_init, blocker_origins=origins
    )

    ctrl._wake_up_blocked("consumer", "use_a", current_filepath=consumer_init)

    assert cache_key in ctrl._failure_entries
    assert ctrl._failure_entries[cache_key]["blockers"] == {
        ctrl._dep_blocker_id("consumer", "use_b")
    }
    assert ctrl._failure_entries[cache_key]["blocker_origins"] == {
        ctrl._dep_blocker_id("consumer", "use_b"): {("provider", None, "side_b")}
    }
    assert cache_key not in ctrl._blocked_by.get(
        ctrl._dep_blocker_id("consumer", "use_a"), set()
    )
    assert cache_key in ctrl._blocked_by.get(
        ctrl._dep_blocker_id("consumer", "use_b"), set()
    )

    ctrl._wake_up_blocked("consumer", "use_b", current_filepath=consumer_init)

    assert cache_key not in ctrl._failure_entries
    assert provider_init in ctrl._dirty_files
    assert ctrl._woke_names.get(provider_init) == {("", "primary")}


def test_multi_removed_defined_names_wake_each_alias():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")

    bar_key = _cache_static_blocker(ctrl, provider_init, "Foo", "consumer", "Bar")
    baz_key = _cache_static_blocker(ctrl, provider_init, "Qux", "consumer", "Baz")

    before_tree = ast.parse("from provider import Foo as Bar, Qux as Baz\n")
    after_tree = ast.parse("pass\n")
    before_defs = ctrl._defined_names_for_wake(before_tree)

    ctrl._wake_removed_defined_names(
        "consumer", before_defs, after_tree, current_filepath=consumer_init, context="test"
    )

    assert bar_key not in ctrl._failure_entries
    assert baz_key not in ctrl._failure_entries
    assert provider_init in ctrl._dirty_files
    assert ctrl._woke_names.get(provider_init) == {("", "Foo"), ("", "Qux")}


def test_removed_defined_names_does_not_wake_when_name_still_defined():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")

    cache_key = _cache_static_blocker(ctrl, provider_init, "Foo", "consumer", "Bar")

    before_tree = ast.parse("from provider import Foo as Bar\n")
    after_tree = ast.parse("Bar = None\n")
    before_defs = ctrl._defined_names_for_wake(before_tree)

    ctrl._wake_removed_defined_names(
        "consumer", before_defs, after_tree, current_filepath=consumer_init, context="test"
    )

    assert cache_key in ctrl._failure_entries
    assert provider_init not in ctrl._dirty_files
    assert ctrl._blocked_by.get("<dep>:consumer.Bar") == {cache_key}


def test_removed_defined_names_wakes_side_effect_removed_names():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")

    a_key = _cache_static_blocker(ctrl, provider_init, "ProviderA", "consumer", "A")
    b_key = _cache_static_blocker(ctrl, provider_init, "ProviderB", "consumer", "B")

    before_tree = ast.parse("A = 1\nB = 2\n")
    after_tree = ast.parse("pass\npass\n")
    before_defs = ctrl._defined_names_for_wake(before_tree)

    ctrl._wake_removed_defined_names(
        "consumer", before_defs, after_tree,
        candidate_names={"A"}, current_filepath=consumer_init, context="test"
    )

    assert a_key not in ctrl._failure_entries
    assert b_key not in ctrl._failure_entries
    assert provider_init in ctrl._dirty_files
    assert ctrl._woke_names.get(provider_init) == {("", "ProviderA"), ("", "ProviderB")}


def test_type_checking_side_effect_import_name_wakes_static_blocker():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    pandas_dir = os.path.join(root, "pandas")
    frequencies_dir = os.path.join(pandas_dir, "tseries")
    os.makedirs(frequencies_dir, exist_ok=True)
    pandas_init = os.path.join(pandas_dir, "__init__.py")
    frequencies_py = os.path.join(frequencies_dir, "frequencies.py")
    _write(pandas_init, "from pandas.core.api import TimedeltaIndex\n")
    _write(frequencies_py, "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from pandas import TimedeltaIndex\n")

    cache_key = (pandas_init, "TimedeltaIndex")
    blocker = ctrl._dep_blocker_id("pandas.tseries.frequencies", "TimedeltaIndex")
    ctrl._cache_failure_entry(cache_key, {blocker}, pandas_init)

    before_tree = ast.parse(
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n"
        "    from pandas import TimedeltaIndex\n"
    )
    after_tree = ast.parse("pass\n")
    before_defs = ctrl._defined_names_for_wake(before_tree)

    ctrl._wake_removed_defined_names(
        "pandas.tseries.frequencies", before_defs, after_tree,
        candidate_names={"TYPE_CHECKING"}, current_filepath=frequencies_py, context="test"
    )

    assert cache_key not in ctrl._failure_entries
    assert pandas_init in ctrl._dirty_files
    assert ctrl._woke_names.get(pandas_init) == {("", "TimedeltaIndex")}
    assert cache_key not in ctrl._blocked_by.get(
        "<dep>:pandas.tseries.frequencies.TimedeltaIndex", set()
    )


def test_unified_dep_keeps_nested_type_checking_import_blocker():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    pandas_dir = os.path.join(root, "pandas")
    freq_dir = os.path.join(pandas_dir, "tseries")
    os.makedirs(freq_dir, exist_ok=True)
    pandas_init = os.path.join(pandas_dir, "__init__.py")
    frequencies_py = os.path.join(freq_dir, "frequencies.py")
    _write(pandas_init, "def TimedeltaIndex():\n    return 1\n")
    _write(
        frequencies_py,
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n"
        "    from pandas import TimedeltaIndex\n",
    )

    ctrl.library_paths = [pandas_dir]
    ctrl._package_roots = {"pandas": pandas_dir}
    ctrl._build_cross_imports([pandas_init, frequencies_py])

    blockers = ctrl._build_blockers(
        "TimedeltaIndex", pandas_init, "ImportError: cannot import name 'TimedeltaIndex'"
    )
    assert blockers == {"<dep>:pandas.tseries.frequencies.TimedeltaIndex"}




def _module_info(module_name, filepath, source):
    tree = ast.parse(source)
    info = ModuleInfo(module_name=module_name, filepath=filepath, tree=tree)
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                local = alias.asname or alias.name
                info.providers[local] = Provider(
                    kind="import_symbol",
                    module_name=node.module,
                    symbol_name=alias.name,
                    node=node,
                )
                info.symbols[local] = SymbolRecord(local, node, scoped_refs=set())
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            refs = {("", n.id) for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            info.providers[node.name] = Provider("local_symbol", module_name, node.name, node)
            info.symbols[node.name] = SymbolRecord(node.name, node, scoped_refs=refs)
    return info


def test_unified_dep_prefers_nearest_live_downstream_symbol():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")
    provider_src = "def Foo():\n    return 1\n"
    consumer_src = "from provider import Foo\ndef use():\n    return Foo\n"
    _write(provider_init, provider_src)
    _write(consumer_init, consumer_src)

    ctrl.library_paths = [provider_dir, consumer_dir]
    ctrl._package_roots = {"provider": provider_dir, "consumer": consumer_dir}
    ctrl._symbol_graph = _FakeSymbolGraph({"consumer": {"use"}})
    ctrl._symbol_graph.module_infos = {
        "consumer": _module_info("consumer", consumer_init, consumer_src),
    }
    ctrl._build_cross_imports([provider_init, consumer_init])

    blockers = ctrl._build_blockers("Foo", provider_init, "ImportError")
    assert blockers == {"<dep>:consumer.use"}


def test_unified_dep_uses_nearest_existing_node_when_branch_has_no_live():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    provider_dir = os.path.join(root, "provider")
    consumer_dir = os.path.join(root, "consumer")
    os.makedirs(provider_dir, exist_ok=True)
    os.makedirs(consumer_dir, exist_ok=True)
    provider_init = os.path.join(provider_dir, "__init__.py")
    consumer_init = os.path.join(consumer_dir, "__init__.py")
    _write(provider_init, "def Foo():\n    return 1\n")
    _write(consumer_init, "from provider import Foo as Bar\n")

    ctrl.library_paths = [provider_dir, consumer_dir]
    ctrl._package_roots = {"provider": provider_dir, "consumer": consumer_dir}
    ctrl._build_cross_imports([provider_init, consumer_init])

    blockers = ctrl._build_blockers("Foo", provider_init, "ImportError")
    assert blockers == {"<dep>:consumer.Bar"}


def test_unified_dep_does_not_jump_to_same_origin_sibling_imports():
    ctrl = _make_controller()
    root = ctrl._tmpdir
    paths = {}
    for name in ["origin", "a", "b", "rootpkg"]:
        pkg_dir = os.path.join(root, name)
        os.makedirs(pkg_dir, exist_ok=True)
        paths[name] = os.path.join(pkg_dir, "__init__.py")
    _write(paths["origin"], "def X():\n    return 1\n")
    _write(paths["a"], "from origin import X\n")
    b_src = "from origin import X\ndef use():\n    return X\n"
    _write(paths["b"], b_src)
    _write(paths["rootpkg"], "from a import X\n")

    ctrl.library_paths = [os.path.dirname(paths[n]) for n in ["origin", "a", "b", "rootpkg"]]
    ctrl._package_roots = {n: os.path.dirname(paths[n]) for n in ["origin", "a", "b", "rootpkg"]}
    ctrl._symbol_graph = _FakeSymbolGraph({"b": {"use"}})
    ctrl._symbol_graph.module_infos = {"b": _module_info("b", paths["b"], b_src)}
    ctrl._build_cross_imports(list(paths.values()))

    blockers = ctrl._build_blockers("X", paths["a"], "ImportError")
    assert blockers == {"<dep>:rootpkg.X"}
    assert "<dep>:b.use" not in blockers

def test_cached_failure_retries_immediately_when_blocker_dead():
    ctrl = _make_controller()
    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "mod.py"), "foo")
    ctrl._failure_entries[cache_key] = {
        "blockers": {"<dep>:pkg.root"},
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<dep>:pkg.root"] = {cache_key}
    ctrl._blockers_still_alive = lambda name, blockers, entry_filepath=None: (False, "dead")

    should_skip = ctrl._cached_failure_should_skip(cache_key, ctrl._failure_entries[cache_key], cache_key[0], "foo", 1, 1)

    assert should_skip is False
    assert cache_key not in ctrl._failure_entries


class _FakeSymbolGraph:
    def __init__(self, live_names_by_module):
        self.live_graph_symbols = {
            (module, "", name)
            for module, names in live_names_by_module.items()
            for name in names
        }
        self.module_infos = {}

    def is_live_symbol(self, module, name, scope=""):
        return (module, scope or "", name) in self.live_graph_symbols


def _setup_self_blocker_datetimes(ctrl, source=None):
    datetimes_py = os.path.join(ctrl._tmpdir, "pkg", "tools", "datetimes.py")
    _write(
        datetimes_py,
        source
        or """
def _assemble_from_unit_mappings(value):
    return value

to_datetime = _assemble_from_unit_mappings
""".lstrip(),
    )
    ctrl._symbol_graph = _FakeSymbolGraph(
        {"pkg.tools.datetimes": {"_assemble_from_unit_mappings"}}
    )
    ctrl._invalidate_source_caches(datetimes_py)
    return datetimes_py


def test_self_resolvable_same_file_bundle_blocker():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(ctrl)
    blocker = ctrl._direct_blocker_id("pkg.tools.datetimes", "_assemble_from_unit_mappings")

    resolved, retry_names, detail = ctrl._self_resolvable_blockers(
        (datetimes_py, "to_datetime"), {blocker}
    )

    assert resolved is True
    assert retry_names == {("", "to_datetime"), ("", "_assemble_from_unit_mappings")}
    assert detail == "_assemble_from_unit_mappings"


def test_self_resolvable_rejects_same_file_non_bundle_blocker():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(
        ctrl,
        """
def _unrelated(value):
    return value

def to_datetime(value):
    return value
""".lstrip(),
    )
    ctrl._symbol_graph = _FakeSymbolGraph({"pkg.tools.datetimes": {"_unrelated"}})
    blocker = ctrl._direct_blocker_id("pkg.tools.datetimes", "_unrelated")

    resolved, external, _detail = ctrl._self_resolvable_blockers(
        (datetimes_py, "to_datetime"), {blocker}
    )

    assert resolved is False
    assert external == {blocker}


def test_self_resolvable_rejects_cross_file_blocker():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(ctrl)
    other_py = os.path.join(ctrl._tmpdir, "pkg", "other.py")
    _write(other_py, "def _assemble_from_unit_mappings(value):\n    return value\n")
    ctrl._symbol_graph = _FakeSymbolGraph(
        {"pkg.other": {"_assemble_from_unit_mappings"}}
    )
    blocker = ctrl._direct_blocker_id("pkg.other", "_assemble_from_unit_mappings")

    resolved, external, _detail = ctrl._self_resolvable_blockers(
        (datetimes_py, "to_datetime"), {blocker}
    )

    assert resolved is False
    assert external == {blocker}


def test_self_resolvable_wake_promotes_partial_to_full_wake():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(ctrl)
    api_py = os.path.join(ctrl._tmpdir, "pkg", "api.py")
    _write(api_py, "from pkg.tools.datetimes import to_datetime\n")
    cache_key = (datetimes_py, "to_datetime")
    self_blocker = ctrl._direct_blocker_id("pkg.tools.datetimes", "_assemble_from_unit_mappings")
    static_blocker = ctrl._dep_blocker_id("pkg.api", "to_datetime")
    ctrl._cache_failure_entry(cache_key, {self_blocker, static_blocker}, datetimes_py)

    ctrl._wake_up_blocked("pkg.api", "to_datetime", current_filepath=api_py)

    assert cache_key not in ctrl._failure_entries
    assert datetimes_py in ctrl._dirty_files
    assert ctrl._woke_names[datetimes_py] == {
        ("", "to_datetime"),
        ("", "_assemble_from_unit_mappings"),
    }
    assert cache_key not in ctrl._blocked_by.get(self_blocker, set())
    assert cache_key not in ctrl._blocked_by.get(static_blocker, set())


def test_same_file_wake_returns_local_retry_names_without_dirtying_file():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(ctrl)
    cache_key = (datetimes_py, "to_datetime")
    self_blocker = ctrl._direct_blocker_id("pkg.tools.datetimes", "_assemble_from_unit_mappings")
    ctrl._cache_failure_entry(cache_key, {self_blocker}, datetimes_py)

    local_woke = ctrl._wake_up_blocked(
        "pkg.tools.datetimes",
        "_assemble_from_unit_mappings",
        current_filepath=datetimes_py,
    )

    assert local_woke == {("", "to_datetime")}
    assert cache_key not in ctrl._failure_entries
    assert datetimes_py not in ctrl._dirty_files
    assert datetimes_py not in ctrl._woke_names


def test_fast_retry_consumes_same_file_wake_queue():
    ctrl = _make_controller()
    target = os.path.join(ctrl._tmpdir, "pkg", "local_chain.py")
    _write(
        target,
        """
def root():
    return 1

def mid():
    return 2

def keep():
    return 3
""".lstrip(),
    )
    ctrl._package_roots = {"pkg": os.path.join(ctrl._tmpdir, "pkg")}
    ctrl._test = lambda: True

    original_wake = ctrl._wake_removed_defined_names

    def fake_wake(module, before_defs, tree, candidate_names=None, current_filepath=None, context=""):
        removed = set(before_defs) - ctrl._defined_names_for_wake(tree)
        if removed == {("", "root")}:
            return {("", "mid")}
        return original_wake(
            module, before_defs, tree, candidate_names, current_filepath, context
        ) or set()

    ctrl._wake_removed_defined_names = fake_wake

    ctrl._prune_file_retry_woke(target, {"root"})

    with open(target) as f:
        result = f.read()
    assert "def root" not in result
    assert "def mid" not in result
    assert "def keep" in result



def test_fast_retry_consumes_nested_class_member_wake_scope():
    ctrl = _make_controller()
    target = os.path.join(ctrl._tmpdir, "pkg", "nested.py")
    _write(
        target,
        """
class Outer:
    class Inner:
        class Leaf:
            def run(self):
                return 1

class Other:
    class Inner:
        class Leaf:
            def run(self):
                return 2
""".lstrip(),
    )
    ctrl._package_roots = {"pkg": os.path.join(ctrl._tmpdir, "pkg")}

    class _RiskProfile:
        def allow_method_dd_for_file(self, filepath, path_to_module=None):
            return True

    ctrl._risk_profile = _RiskProfile()
    ctrl._test = lambda: True

    ctrl._prune_file_retry_woke(target, {("Outer.Inner.Leaf", "run")})

    with open(target) as f:
        result = f.read()
    assert "return 1" not in result
    assert "return 2" in result
    assert "class Other" in result

def test_self_resolvable_sweep_does_not_requeue_dep_self_blocker():
    ctrl = _make_controller()
    datetimes_py = _setup_self_blocker_datetimes(ctrl)
    cache_key = (datetimes_py, "to_datetime")
    self_blocker = ctrl._direct_blocker_id("pkg.tools.datetimes", "_assemble_from_unit_mappings")
    ctrl._cache_failure_entry(cache_key, {self_blocker}, datetimes_py)

    woke = ctrl._sweep_unblocked_failures()

    assert woke is False
    assert cache_key in ctrl._failure_entries
    assert datetimes_py not in ctrl._dirty_files
    assert datetimes_py not in ctrl._woke_names


def test_zero_blocker_downstream_query_filters_self_and_requires_live_node():
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\nB = A\n")
    cache_key = (mod_path, "", "A")
    entry = {"blockers": set(), "filepath": mod_path}
    checked = []

    def fake_find(module, name, origin_scope=None):
        assert module == "pkg.mod"
        assert name == "A"
        assert origin_scope == ""
        return [
            ("pkg.mod", "", "A"),
            ("pkg.mod", "", "B"),
            ("pkg.other", "", "C"),
        ]

    def fake_exists(module, name, scope=None):
        checked.append((module, scope or "", name))
        return module == "pkg.other" and name == "C"

    ctrl._find_unified_blocker_nodes = fake_find
    ctrl._node_currently_exists = fake_exists

    assert ctrl._zero_blocker_has_downstream(cache_key, entry) is True
    assert ("pkg.mod", "", "A") not in checked
    assert ("pkg.mod", "", "B") in checked
    assert ("pkg.other", "", "C") in checked


def test_zero_blocker_with_downstream_skips_until_sweep():
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\n")
    cache_key = (mod_path, "", "A")
    ctrl._zero_blocker_has_downstream = lambda _ck, _entry: True

    ctrl._cache_failure_entry(cache_key, set(), mod_path)

    assert ctrl._failure_entries[cache_key]["zero_has_downstream"] is True
    should_skip = ctrl._cached_failure_should_skip(
        cache_key, ctrl._failure_entries[cache_key], mod_path, "A", 1, 1
    )
    assert should_skip is True
    assert cache_key in ctrl._failure_entries
    assert ctrl._zero_retry_stats["zero_downstream_retry_attempts"] == 0
    assert ctrl._zero_retry_stats["zero_deferred_until_sweep"] == 1


def test_isolated_zero_blocker_skips_until_sweep():
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\n")
    cache_key = (mod_path, "", "A")
    ctrl._zero_blocker_has_downstream = lambda _ck, _entry: False

    ctrl._cache_failure_entry(cache_key, set(), mod_path)

    assert ctrl._failure_entries[cache_key]["zero_has_downstream"] is False
    should_skip = ctrl._cached_failure_should_skip(
        cache_key, ctrl._failure_entries[cache_key], mod_path, "A", 1, 1
    )
    assert should_skip is True
    assert cache_key in ctrl._failure_entries
    assert ctrl._zero_retry_stats["zero_deferred_until_sweep"] == 1


def test_zero_blocker_normal_rounds_do_not_recheck_downstream():
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\n")
    cache_key = (mod_path, "", "A")
    ctrl._zero_blocker_has_downstream = lambda _ck, _entry: False

    ctrl._cache_failure_entry(cache_key, set(), mod_path)
    assert ctrl._failure_entries[cache_key]["zero_has_downstream"] is False

    def unexpected_downstream_query(_ck, _entry):
        raise AssertionError("Normal retry scheduling must not query downstream users")

    ctrl._zero_blocker_has_downstream = unexpected_downstream_query
    for round_num in range(1, 4):
        assert ctrl._cached_failure_should_skip(
            cache_key, ctrl._failure_entries[cache_key], mod_path, "A", 1, round_num
        ) is True
    assert cache_key in ctrl._failure_entries
    assert ctrl._zero_retry_stats["zero_downstream_retry_attempts"] == 0
    assert ctrl._zero_retry_stats["zero_deferred_until_sweep"] == 3


@pytest.mark.parametrize("has_downstream", [False, True])
def test_zero_blocker_final_sweep_requeues_same_key_once(has_downstream):
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\n")
    cache_key = (mod_path, "", "A")
    ctrl._zero_blocker_has_downstream = lambda _ck, _entry: has_downstream

    ctrl._cache_failure_entry(cache_key, set(), mod_path)
    ctrl._progress_version = 1

    assert ctrl._sweep_unblocked_failures() is True
    assert cache_key not in ctrl._failure_entries
    assert ctrl._woke_names[mod_path] == {("", "A")}
    assert ctrl._zero_retry_stats["zero_final_sweep_attempts"] == 1

    ctrl._dirty_files.clear()
    ctrl._woke_names.clear()
    ctrl._cache_failure_entry(cache_key, set(), mod_path)
    ctrl._progress_version = 2

    assert ctrl._sweep_unblocked_failures() is False
    assert cache_key in ctrl._failure_entries
    assert mod_path not in ctrl._dirty_files
    assert mod_path not in ctrl._woke_names
    assert ctrl._zero_retry_stats["zero_final_sweep_attempts"] == 1


def test_stagnant_sweep_only_requeues_unswept_zero_blockers():
    ctrl = _make_controller()
    mod_path = os.path.join(ctrl._tmpdir, "pkg", "mod.py")
    _write(mod_path, "A = 1\nB = 2\n")
    zero_key = (mod_path, "", "A")
    known_key = (mod_path, "", "B")
    ctrl._cache_failure_entry(zero_key, set(), mod_path)
    ctrl._cache_failure_entry(known_key, {"<dep>:pkg.consumer.B"}, mod_path)

    # No accepted deletion: still give A its one sweep retry, while preserving
    # the existing stagnation behavior for candidates with known blockers.
    assert ctrl._progress_version == 0
    assert ctrl._sweep_unblocked_failures() is True
    assert ctrl._woke_names[mod_path] == {("", "A")}
    assert known_key in ctrl._failure_entries


if __name__ == "__main__":
    import shutil

    # Setup logging to stdout
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s - %(message)s",
        stream=sys.stdout,
    )

    try:
        test_partial_wake_up()
        test_static_import_alias_uses_local_name_for_blocker_and_wake()
        test_multi_removed_defined_names_wake_each_alias()
        test_removed_defined_names_does_not_wake_when_name_still_defined()
        test_removed_defined_names_wakes_side_effect_removed_names()
        test_type_checking_side_effect_import_name_wakes_static_blocker()
        test_unified_dep_keeps_nested_type_checking_import_blocker()
        test_unified_dep_prefers_nearest_live_downstream_symbol()
        test_unified_dep_uses_nearest_existing_node_when_branch_has_no_live()
        test_unified_dep_does_not_jump_to_same_origin_sibling_imports()
        test_cached_failure_retries_immediately_when_blocker_dead()
        test_self_resolvable_same_file_bundle_blocker()
        test_self_resolvable_rejects_same_file_non_bundle_blocker()
        test_self_resolvable_rejects_cross_file_blocker()
        test_self_resolvable_wake_promotes_partial_to_full_wake()
        test_same_file_wake_returns_local_retry_names_without_dirtying_file()
        test_fast_retry_consumes_same_file_wake_queue()
        test_self_resolvable_sweep_does_not_requeue_dep_self_blocker()
    finally:
        for d in _TMPDIRS:
            shutil.rmtree(d, ignore_errors=True)


def test_deterministic_fast_retry_order():
    ctrl = _make_controller()
    module_path = os.path.join(ctrl._tmpdir, "pkg", "ordered.py")
    _write(module_path, "a = 1\nz = 2\n")

    attempted = []

    def record_and_skip(_filepath, name):
        attempted.append(name)
        return "test-only"

    ctrl._should_skip_candidate_name = record_and_skip
    ctrl._prune_file_retry_woke(module_path, {"z", "a"})

    assert attempted == [("", "a"), ("", "z")]


def test_deterministic_sweep_order_and_single_stagnant_stop():
    ctrl = _make_controller()
    a_path = os.path.join(ctrl._tmpdir, "pkg", "a.py")
    z_path = os.path.join(ctrl._tmpdir, "pkg", "z.py")
    _write(a_path, "a = 1\n")
    _write(z_path, "z = 1\n")

    # Insert in reverse order; sweep must still enqueue by stable cache key.
    ctrl._failure_entries[(z_path, "z")] = {
        "blockers": set(), "filepath": z_path,
    }
    ctrl._failure_entries[(a_path, "a")] = {
        "blockers": set(), "filepath": a_path,
    }
    ctrl._progress_version = 1

    assert ctrl._sweep_unblocked_failures() is True
    assert list(ctrl._woke_names) == [a_path, z_path]

    # A has already received its sweep retry. If it fails again without any
    # verified deletion, stop instead of requeueing the same candidate.
    ctrl._dirty_files.clear()
    ctrl._woke_names.clear()
    stalled_key = (a_path, "a")
    ctrl._failure_entries[stalled_key] = {
        "blockers": set(), "filepath": a_path,
    }
    assert ctrl._sweep_unblocked_failures() is False
    assert stalled_key in ctrl._failure_entries


def test_deterministic_star_topological_order():
    ctrl = _make_controller()
    graph_one = {
        "b.py": {"d.py"},
        "a.py": {"c.py"},
        "d.py": set(),
        "c.py": set(),
    }
    graph_two = {
        "c.py": set(),
        "d.py": set(),
        "a.py": {"c.py"},
        "b.py": {"d.py"},
    }

    expected = ["c.py", "d.py", "a.py", "b.py"]
    assert ctrl._topo_sort_files(graph_one) == expected
    assert ctrl._topo_sort_files(graph_two) == expected


def test_deploy_sets_parent_python_hash_seed():
    root = os.path.dirname(__file__)
    dockerfile = os.path.join(root, "docker", "Dockerfile.trimmed")
    deploy_script = os.path.join(root, "scripts", "docker_deploy.py")

    with open(dockerfile) as f:
        docker_text = f.read()
    with open(deploy_script) as f:
        deploy_text = f.read()

    assert "ENV PYTHONHASHSEED=0" in docker_text
    assert '"PYTHONHASHSEED": "0"' in deploy_text
    assert '"--env-file", env_file' in deploy_text
    assert 'env_args += ["-e", key]' not in deploy_text
    assert "PYTHONHASHSEED=0 python -u /tmp/run_autotrim_with_timing.py" in deploy_text
    assert 'cmd = ["python", "-u", "main.py", "--target-dir"' in deploy_text


def test_deploy_runtime_summary_uses_stable_python_timing():
    root = os.path.dirname(__file__)
    deploy_script = os.path.join(root, "scripts", "docker_deploy.py")

    with open(deploy_script) as f:
        deploy_text = f.read()

    assert "resource.getrusage(resource.RUSAGE_CHILDREN)" in deploy_text
    assert 'f.write(f"user_seconds={usage.ru_utime:.6f}' in deploy_text
    assert 'f.write(f"system_seconds={usage.ru_stime:.6f}' in deploy_text
    assert 'f.write(f"elapsed_seconds={elapsed:.6f}' in deploy_text
    assert 'awk -F= \'$1 == "elapsed_seconds" {print $2}\'' in deploy_text
    assert "Measured elapsed time (seconds): ${elapsed_seconds:-N/A}" in deploy_text
    assert "Timing detail: /host_logs/autotrim_time.txt" in deploy_text
    assert "/usr/bin/time -v" not in deploy_text
    assert "GNU time elapsed" not in deploy_text



def test_spacy_model_install_prefers_local_wheel_and_retries_remote():
    root = os.path.dirname(__file__)
    trimmed = os.path.join(root, "docker", "Dockerfile.trimmed")
    trimmed_final = os.path.join(root, "docker", "Dockerfile.trimmed_final")
    deploy_script = os.path.join(root, "scripts", "docker_deploy.py")

    with open(trimmed) as f:
        trimmed_text = f.read()
    with open(trimmed_final) as f:
        trimmed_final_text = f.read()
    with open(deploy_script) as f:
        deploy_text = f.read()

    expected_dir = "[ -d ${LAMBDA_TASK_ROOT}/en_core_web_sm ]"
    expected_local = "[ -f ${LAMBDA_TASK_ROOT}/en_core_web_sm-3.7.1-py3-none-any.whl ]"
    expected_retry = "for i in 1 2 3 4 5; do pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl"
    assert expected_dir in trimmed_text
    assert expected_local in trimmed_text
    assert expected_retry in trimmed_text
    assert expected_dir in trimmed_final_text
    assert expected_local in trimmed_final_text
    assert expected_retry in trimmed_final_text
    assert '"en_core_web_sm-3.7.1-py3-none-any.whl"' in deploy_text
    assert 'def _copy_local_spacy_model_into_context' in deploy_text
    assert 'def _candidate_local_spacy_model_paths' in deploy_text



def test_dockerfiles_use_resilient_pip_requirement_installs():
    root = os.path.dirname(__file__)
    for name in ("Dockerfile.trimmed", "Dockerfile.baseline"):
        dockerfile = os.path.join(root, "docker", name)
        with open(dockerfile) as f:
            docker_text = f.read()
        assert "pip install --retries 10 --timeout 120 -r ${LAMBDA_TASK_ROOT}/requirements.txt" in docker_text

def test_oracle_does_not_patch_s3_side_effects():
    root = os.path.dirname(__file__)
    files = [
        os.path.join(root, "utils", "lambda_main.py"),
        os.path.join(root, "scripts", "docker_deploy.py"),
    ]
    forbidden = (
        "AUTOTRIM_REAL_S3_UPLOAD_ONCE",
        ".autotrim_real_s3_validated",
        "_patch_validated_s3_side_effects",
        "_mark_real_s3_validated",
        "_s3_upload_once_enabled",
        "S3_VALIDATED_MARKER",
        "uploadToS3",
    )
    for path in files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for token in forbidden:
            assert token not in text

