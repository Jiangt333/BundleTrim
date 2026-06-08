"""
Test for _wake_up_blocked fix: partial invalidation.

Simulates the scenario from the pandas_20260518 trimming log:
  (__init__.py, "ArrowDtype") is blocked by 4 static-import blockers:
    - <static-import>:pandas._testing.ArrowDtype
    - <static-import>:pandas.core.reshape.merge.ArrowDtype
    - <static-import>:pandas.io.json._json.ArrowDtype
    - <static-import>:pandas.io.parsers.base_parser.ArrowDtype

When _testing removes ArrowDtype (wake-up 1), only that blocker should be removed.
The cache entry should survive with the other 3 blockers, so that when merge.py
later removes ArrowDtype (wake-up 2), the entry can still be found and woken.

BUG (before fix):
  wake-up 1 → _invalidate_entry → removes cache_key from ALL 4 blocker keys
  → wake-up 2 finds empty _blocked_by → silent failure → __init__.py never re-dirtied

FIX:
  wake-up 1 → only removes <static-import>:pandas._testing.ArrowDtype from entry's blockers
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

sys.path.insert(0, os.path.dirname(__file__))

from core.hdd import HDDController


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


def test_partial_wake_up():
    """
    Simulate the ArrowDtype bug scenario.
    """
    ctrl = _make_controller()
    # Enable INFO logging to see WAKE messages
    ctrl.logger.setLevel(logging.DEBUG)

    # Setup: a cache entry for (__init__.py, "ArrowDtype") with 4 blockers
    init_py = os.path.join(ctrl._tmpdir, "pandas", "__init__.py")
    cache_key = (init_py, "ArrowDtype")

    blocker_keys = [
        "<static-import>:pandas._testing.ArrowDtype",
        "<static-import>:pandas.core.reshape.merge.ArrowDtype",
        "<static-import>:pandas.io.json._json.ArrowDtype",
        "<static-import>:pandas.io.parsers.base_parser.ArrowDtype",
    ]

    blockers = set(blocker_keys)
    ctrl._failure_entries[cache_key] = {
        "blockers": blockers,
        "epoch": 4,
        "filepath": init_py,
    }
    for bk in blocker_keys:
        ctrl._blocked_by.setdefault(bk, set()).add(cache_key)

    print("=== Initial state ===")
    print(f"_failure_entries: {list(ctrl._failure_entries.keys())}")
    for bk in sorted(blocker_keys):
        print(f"  _blocked_by[{bk}] = {ctrl._blocked_by.get(bk, set())}")
    print()

    # --- Wake-up 1: _testing removes ArrowDtype ---
    print("=== Wake-up 1: _testing removes ArrowDtype ===")
    ctrl._wake_up_blocked("pandas._testing", "ArrowDtype")

    # After wake-up 1: entry should STILL be in _failure_entries (partial wake)
    still_in_cache = cache_key in ctrl._failure_entries
    print(f"Entry still in _failure_entries: {still_in_cache}")
    if still_in_cache:
        remaining = ctrl._failure_entries[cache_key]["blockers"]
        print(f"Remaining blockers ({len(remaining)}): {sorted(remaining)}")
    print()

    # Check: remaining blockers should be 3 (testing removed, merge/json/parsers remain)
    assert still_in_cache, (
        "BUG: cache entry was fully invalidated after wake-up 1! "
        "Should still have 3 remaining blockers."
    )
    remaining = ctrl._failure_entries[cache_key]["blockers"]
    assert "<static-import>:pandas._testing.ArrowDtype" not in remaining, (
        f"Testing blocker should be removed, but remaining={remaining}"
    )
    assert len(remaining) == 3, (
        f"Expected 3 remaining blockers, got {len(remaining)}: {remaining}"
    )
    print("✓ Wake-up 1 correctly removed only the _testing blocker\n")

    # Check _blocked_by state
    print("_blocked_by state after wake-up 1:")
    for bk in sorted(blocker_keys):
        print(f"  _blocked_by[{bk}] = {ctrl._blocked_by.get(bk, 'KEY GONE')}")
    print()

    # --- Wake-up 2: merge removes ArrowDtype ---
    print("=== Wake-up 2: merge removes ArrowDtype ===")
    ctrl._wake_up_blocked("pandas.core.reshape.merge", "ArrowDtype")

    still_in_cache2 = cache_key in ctrl._failure_entries
    print(f"Entry still in _failure_entries: {still_in_cache2}")
    if still_in_cache2:
        remaining2 = ctrl._failure_entries[cache_key]["blockers"]
        print(f"Remaining blockers ({len(remaining2)}): {sorted(remaining2)}")
    print()

    assert still_in_cache2, (
        "BUG: cache entry invalidated after wake-up 2! "
        "Should still have 2 remaining blockers."
    )
    remaining2 = ctrl._failure_entries[cache_key]["blockers"]
    assert "<static-import>:pandas.core.reshape.merge.ArrowDtype" not in remaining2
    assert len(remaining2) == 2

    # Verify _dirty_files is NOT set (partial wake — not fully resolved yet)
    assert init_py not in ctrl._dirty_files, (
        f"BUG: file dirtied before all blockers resolved! _dirty_files={ctrl._dirty_files}"
    )
    print("✓ Wake-up 2 correctly removed only the merge blocker")
    print("✓ __init__.py NOT dirtied (still has 2 blockers)\n")

    # --- Wake-up 3: json._json removes ArrowDtype ---
    print("=== Wake-up 3: json._json removes ArrowDtype ===")
    ctrl._wake_up_blocked("pandas.io.json._json", "ArrowDtype")

    still_in_cache3 = cache_key in ctrl._failure_entries
    remaining3 = ctrl._failure_entries[cache_key]["blockers"] if still_in_cache3 else set()
    print(f"Remaining blockers: {len(remaining3)}: {sorted(remaining3)}")
    assert still_in_cache3
    assert len(remaining3) == 1
    print("✓ Wake-up 3: 1 blocker remaining\n")

    # --- Wake-up 4: base_parser removes ArrowDtype (LAST blocker) ---
    print("=== Wake-up 4: base_parser removes ArrowDtype (FINAL) ===")
    # Pass current_filepath to simulate being called from base_parser.py pruning
    ctrl._wake_up_blocked(
        "pandas.io.parsers.base_parser", "ArrowDtype",
        current_filepath="/tmp/pandas/io/parsers/base_parser.py"
    )

    # After wake-up 4: entry should be FULLY invalidated
    still_in_cache4 = cache_key in ctrl._failure_entries
    print(f"Entry still in _failure_entries: {still_in_cache4}")

    assert not still_in_cache4, (
        "BUG: cache entry NOT invalidated after all blockers resolved!"
    )
    # Check that the file was dirtied for re-processing
    assert init_py in ctrl._dirty_files, (
        f"BUG: file NOT dirtied after all blockers resolved! _dirty_files={ctrl._dirty_files}"
    )
    assert ctrl._woke_names.get(init_py) == {"ArrowDtype"}, (
        f"BUG: _woke_names not set! _woke_names={ctrl._woke_names}"
    )
    print("✓ All 4 blockers resolved → entry invalidated, file dirtied")
    print("✓ __init__.py will be re-processed\n")

    # --- Bonus: verify that _blocked_by is clean ---
    for bk in blocker_keys:
        assert cache_key not in ctrl._blocked_by.get(bk, set()), (
            f"Leaked reference in _blocked_by[{bk}]"
        )
    print("✓ No leaked references in _blocked_by")

    print("\n=== ALL CHECKS PASSED ===")


def test_cycle_wake_up():
    """
    When the same cache_key is woken by a <cycle> blocker, only the cycle
    blocker should be removed.  <live> blockers should remain untouched.
    """
    ctrl = _make_controller()
    ctrl.logger.setLevel(logging.DEBUG)

    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "__init__.py"), "some_import")
    blockers = {
        "<live>:pkg.core.SomeClass",
        "<cycle>:pkg",
    }
    ctrl._failure_entries[cache_key] = {
        "blockers": blockers,
        "epoch": 0,
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<live>:pkg.core.SomeClass"] = {cache_key}
    ctrl._blocked_by["<cycle>:pkg"] = {cache_key}

    print("=== Cycle wake-up test ===")
    print(f"Initial blockers: {ctrl._failure_entries[cache_key]['blockers']}")

    # Wake-up: the cycle is resolved (some_import in __init__ no longer
    # causes circular import)
    ctrl._wake_up_blocked("pkg", "some_import")

    still_there = cache_key in ctrl._failure_entries
    print(f"Entry still in _failure_entries: {still_there}")
    if still_there:
        rem = ctrl._failure_entries[cache_key]["blockers"]
        print(f"Remaining blockers: {rem}")

    assert still_there, "Should still have the <live> blocker"
    assert ctrl._failure_entries[cache_key]["blockers"] == {"<live>:pkg.core.SomeClass"}
    assert cache_key not in ctrl._dirty_files  # not fully resolved

    # Now resolve the <live> blocker
    ctrl._wake_up_blocked("pkg.core", "SomeClass",
                          current_filepath="/tmp/other_file.py")
    assert cache_key not in ctrl._failure_entries  # fully invalidated
    assert cache_key[0] in ctrl._dirty_files

    print("✓ Cycle + live partial wake-up works correctly\n")
    print("=== ALL CHECKS PASSED ===")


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
    ctrl._cache_failure_entry(cache_key, blockers, provider_init, epoch=0)

    assert blockers == {"<static-import>:consumer.Bar"}
    alive, reason = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=provider_init)
    assert alive is True
    assert "Bar" in reason

    with open(consumer_init, "w") as f:
        f.write("pass\n")
    ctrl._invalidate_source_caches(consumer_init)
    alive_after_delete, _ = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=provider_init)
    assert alive_after_delete is False

    ctrl._wake_up_blocked("consumer", "Bar", current_filepath=consumer_init)
    assert cache_key not in ctrl._failure_entries
    assert provider_init in ctrl._dirty_files
    assert ctrl._woke_names.get(provider_init) == {"Foo"}


def _cache_static_blocker(ctrl, entry_filepath, entry_name, blocker_module, blocker_name):
    cache_key = (entry_filepath, entry_name)
    blocker = f"<static-import>:{blocker_module}.{blocker_name}"
    ctrl._failure_entries[cache_key] = {
        "blockers": {blocker},
        "epoch": 0,
        "filepath": entry_filepath,
    }
    ctrl._blocked_by.setdefault(blocker, set()).add(cache_key)
    return cache_key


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
    assert ctrl._woke_names.get(provider_init) == {"Foo", "Qux"}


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
    assert ctrl._blocked_by.get("<static-import>:consumer.Bar") == {cache_key}


def test_removed_defined_names_candidate_filter_prevents_unrelated_wake():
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
    assert b_key in ctrl._failure_entries
    assert ctrl._blocked_by.get("<static-import>:consumer.B") == {b_key}
    assert ctrl._woke_names.get(provider_init) == {"ProviderA"}


def test_cached_failure_uses_global_epoch_threshold():
    ctrl = _make_controller()
    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "mod.py"), "foo")
    ctrl._hdd_epoch = 10
    ctrl._failure_entries[cache_key] = {
        "blockers": {"<live>:pkg.root"},
        "epoch": 3,
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<live>:pkg.root"] = {cache_key}
    ctrl._blockers_still_alive = lambda name, blockers, entry_filepath=None: (True, "alive")

    should_skip = ctrl._cached_failure_should_skip(cache_key, ctrl._failure_entries[cache_key], cache_key[0], "foo", 1, 99)

    assert should_skip is True
    assert cache_key in ctrl._failure_entries


def test_cached_failure_force_retries_after_global_epoch_threshold():
    ctrl = _make_controller()
    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "mod.py"), "foo")
    ctrl._hdd_epoch = 11
    ctrl._failure_entries[cache_key] = {
        "blockers": {"<live>:pkg.root"},
        "epoch": 3,
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<live>:pkg.root"] = {cache_key}
    ctrl._blockers_still_alive = lambda name, blockers, entry_filepath=None: (True, "alive")

    should_skip = ctrl._cached_failure_should_skip(cache_key, ctrl._failure_entries[cache_key], cache_key[0], "foo", 1, 1)

    assert should_skip is False
    assert cache_key not in ctrl._failure_entries
    assert cache_key not in ctrl._blocked_by.get("<live>:pkg.root", set())


def test_cached_failure_retries_immediately_when_blocker_dead():
    ctrl = _make_controller()
    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "mod.py"), "foo")
    ctrl._hdd_epoch = 3
    ctrl._failure_entries[cache_key] = {
        "blockers": {"<live>:pkg.root"},
        "epoch": 3,
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<live>:pkg.root"] = {cache_key}
    ctrl._blockers_still_alive = lambda name, blockers, entry_filepath=None: (False, "dead")

    should_skip = ctrl._cached_failure_should_skip(cache_key, ctrl._failure_entries[cache_key], cache_key[0], "foo", 1, 1)

    assert should_skip is False
    assert cache_key not in ctrl._failure_entries


def test_cached_failure_conservative_uses_same_global_epoch_rule():
    ctrl = _make_controller()
    ctrl._strategy = "conservative"
    cache_key = (os.path.join(ctrl._tmpdir, "pkg", "mod.py"), "foo")
    ctrl._hdd_epoch = 11
    ctrl._failure_entries[cache_key] = {
        "blockers": {"<live>:pkg.root"},
        "epoch": 3,
        "filepath": cache_key[0],
    }
    ctrl._blocked_by["<live>:pkg.root"] = {cache_key}
    ctrl._blockers_still_alive = lambda name, blockers, entry_filepath=None: (True, "alive")

    should_skip = ctrl._cached_failure_should_skip(cache_key, ctrl._failure_entries[cache_key], cache_key[0], "foo", 1, 1)

    assert should_skip is False
    assert cache_key not in ctrl._failure_entries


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
        test_cycle_wake_up()
        test_static_import_alias_uses_local_name_for_blocker_and_wake()
        test_multi_removed_defined_names_wake_each_alias()
        test_removed_defined_names_does_not_wake_when_name_still_defined()
        test_removed_defined_names_candidate_filter_prevents_unrelated_wake()
        test_cached_failure_uses_global_epoch_threshold()
        test_cached_failure_force_retries_after_global_epoch_threshold()
        test_cached_failure_retries_immediately_when_blocker_dead()
        test_cached_failure_conservative_uses_same_global_epoch_rule()
    finally:
        for d in _TMPDIRS:
            shutil.rmtree(d, ignore_errors=True)
