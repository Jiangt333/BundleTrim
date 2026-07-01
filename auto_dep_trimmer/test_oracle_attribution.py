
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from core.hdd import HDDController
from core.oracle_attribution import parse_oracle_failure


def _write(path, source):
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    with open(path, "w") as f:
        f.write(source)


def _make_controller(tmp_path, packages, target_source="def handler(event, context):\n    return 'ok'\n"):
    roots = []
    for pkg, files in packages.items():
        root = tmp_path / pkg
        for rel, source in files.items():
            _write(root / rel, source)
        roots.append(str(root))
    target = tmp_path / "lambda.py"
    _write(target, target_source)
    ctrl = HDDController(str(target), roots, symbol_graph=None, strategy="aggressive")
    ctrl.logger.setLevel(logging.DEBUG)
    return ctrl, target


def test_parse_import_error_uses_nearest_library_frame(tmp_path):
    chdb = tmp_path / "chdb"
    state = chdb / "session" / "state.py"
    _write(chdb / "__init__.py", "def query():\n    return 1\n")
    _write(state, "from chdb import query\n")
    target = tmp_path / "lambda.py"
    _write(target, "import chdb\n")
    roots = [str(chdb)]

    def resolve(path):
        ap = os.path.abspath(path)
        if ap.startswith(os.path.abspath(chdb) + os.sep):
            rel = os.path.relpath(ap, chdb)[:-3]
            parts = [p for p in rel.split(os.sep) if p != "__init__"]
            return ".".join(["chdb"] + parts) if parts else "chdb"
        return None

    err = f'''Traceback (most recent call last):
  File "{target}", line 1, in <module>
    import chdb
  File "{state}", line 1, in <module>
    from chdb import query
ImportError: cannot import name 'query' from 'chdb' ({chdb / '__init__.py'})'''
    hint = parse_oracle_failure(err, roots, str(target), resolve)
    assert hint.kind == "import_error"
    assert hint.provider_module == "chdb"
    assert hint.missing_name == "query"
    assert hint.nearest_frame.module == "chdb.session.state"
    assert hint.consumer_frame.module == "chdb.session.state"


def test_parse_circular_attribute_object_name_and_wrapped_traceback(tmp_path):
    pkg = tmp_path / "pkg"
    mod = pkg / "mod.py"
    _write(pkg / "__init__.py", "")
    _write(mod, "def f():\n    obj.handleMatch()\n")
    target = tmp_path / "lambda.py"
    _write(target, "import pkg.mod\n")

    def resolve(path):
        ap = os.path.abspath(path)
        if ap == os.path.abspath(mod):
            return "pkg.mod"
        if ap == os.path.abspath(pkg / "__init__.py"):
            return "pkg"
        return None

    circ = f'''Traceback (most recent call last):
  File "{mod}", line 1, in <module>
    from pkg.a import X
ImportError: cannot import name 'X' from partially initialized module 'pkg.a' (most likely due to a circular import)'''
    hint = parse_oracle_failure(circ, [str(pkg)], str(target), resolve)
    assert hint.kind == "circular_import"
    assert hint.provider_module == "pkg.a"
    assert hint.missing_name == "X"

    obj = f'''[AUTO_TRIM][FAIL] {{"exc_type": "AttributeError"}}
Traceback (most recent call last):
  File "{mod}", line 2, in f
    obj.handleMatch()
AttributeError: 'ImageInlineProcessor' object has no attribute 'handleMatch' '''
    hint = parse_oracle_failure(obj, [str(pkg)], str(target), resolve)
    assert hint.kind == "attribute_error"
    assert hint.provider_module is None
    assert hint.missing_name == "handleMatch"
    assert hint.consumer_frame.module == "pkg.mod"

    name = f'''Traceback (most recent call last):
  File "{mod}", line 2, in f
    return _chdb.query()
NameError: name '_chdb' is not defined'''
    hint = parse_oracle_failure(name, [str(pkg)], str(target), resolve)
    assert hint.kind == "name_error"
    assert hint.missing_name == "_chdb"


def test_oracle_origin_dep_success_does_not_need_oracle_consumer(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "pandas": {
                "__init__.py": "from pandas.compat import is_numpy_dev\n",
                "compat/__init__.py": "is_numpy_dev = False\n",
            }
        },
    )
    try:
        pandas_init = tmp_path / "pandas" / "__init__.py"
        compat_init = tmp_path / "pandas" / "compat" / "__init__.py"
        ctrl._build_cross_imports([str(pandas_init), str(compat_init)])
        err = f'''Traceback (most recent call last):
  File "{pandas_init}", line 1, in <module>
    from pandas.compat import is_numpy_dev
ImportError: cannot import name 'is_numpy_dev' from 'pandas.compat' ({compat_init})'''
        blockers = ctrl._build_blockers_for_names(
            {"missing_from_root"}, str(pandas_init), err, primary_name="missing_from_root"
        )
        assert blockers == {"<dep>:pandas.is_numpy_dev"}
        stats = ctrl.get_blocker_attribution_stats()["candidate_attribution"]
        assert stats["dep"] == 1
        assert stats["oracle_guided"] == 0
    finally:
        ctrl.cleanup()


def test_oracle_import_blocker_alive_and_wake(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "provider": {"__init__.py": "def Foo():\n    return 1\n"},
            "consumer": {"__init__.py": "from provider import Foo as Bar\n"},
        },
    )
    try:
        provider_init = tmp_path / "provider" / "__init__.py"
        consumer_init = tmp_path / "consumer" / "__init__.py"
        err = f'''Traceback (most recent call last):
  File "{consumer_init}", line 1, in <module>
    from provider import Foo as Bar
ImportError: cannot import name 'Foo' from 'provider' ({provider_init})'''
        blockers = ctrl._build_blockers_for_names({"Foo"}, str(provider_init), err, primary_name="Foo")
        assert blockers == {"<oracle-import>:consumer|provider|Foo|Bar|"}
        alive, reason = ctrl._blockers_still_alive("Foo", blockers, entry_filepath=str(provider_init))
        assert alive is True
        assert "still imported" in reason

        cache_key = (str(provider_init), "", "Foo")
        ctrl._cache_failure_entry(cache_key, blockers, str(provider_init))
        _write(consumer_init, "pass\n")
        ctrl._invalidate_source_caches(str(consumer_init))
        ctrl._wake_up_blocked("consumer", "Bar", current_filepath=str(consumer_init))
        assert cache_key not in ctrl._failure_entries
        assert str(provider_init) in ctrl._dirty_files
    finally:
        ctrl.cleanup()



def test_oracle_import_wake_key_is_scoped_for_same_named_imports(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "provider": {"__init__.py": "def Foo():\n    return 1\n"},
            "consumer": {
                "__init__.py": "class A:\n"
                "    from provider import Foo as Bar\n\n"
                "class B:\n"
                "    from provider import Foo as Bar\n"
            },
        },
    )
    try:
        provider_init = tmp_path / "provider" / "__init__.py"
        consumer_init = tmp_path / "consumer" / "__init__.py"
        blocker_a = "<oracle-import>:consumer|provider|Foo|Bar|A"
        blocker_b = "<oracle-import>:consumer|provider|Foo|Bar|B"
        cache_a = (str(provider_init), "A", "Foo")
        cache_b = (str(provider_init), "B", "Foo")
        ctrl._cache_failure_entry(cache_a, {blocker_a}, str(provider_init))
        ctrl._cache_failure_entry(cache_b, {blocker_b}, str(provider_init))

        assert ctrl._blocker_wake_key(blocker_a) == "<wake-import>:consumer:A.Bar"
        assert ctrl._blocker_wake_key(blocker_b) == "<wake-import>:consumer:B.Bar"

        ctrl._wake_up_blocked("consumer", "Bar", removed_scope="A", current_filepath=str(consumer_init))
        assert cache_a not in ctrl._failure_entries
        assert cache_b in ctrl._failure_entries
    finally:
        ctrl.cleanup()

def test_oracle_circular_import_uses_cycle_fallback(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "pkg": {
                "__init__.py": "",
                "a.py": "class X:\n    pass\n",
                "b.py": "from pkg.a import X\n",
            }
        },
    )
    try:
        a_py = tmp_path / "pkg" / "a.py"
        b_py = tmp_path / "pkg" / "b.py"
        err = f'''Traceback (most recent call last):
  File "{b_py}", line 1, in <module>
    from pkg.a import X
ImportError: cannot import name 'X' from partially initialized module 'pkg.a' (most likely due to a circular import)'''
        blockers = ctrl._build_blockers_for_names({"X"}, str(a_py), err, primary_name="X")
        assert blockers == {"<cycle>:pkg.a"}
        stats = ctrl.get_blocker_attribution_stats()["candidate_attribution"]
        assert stats["cycle"] == 1
        assert stats["oracle_guided"] == 0
    finally:
        ctrl.cleanup()


def test_oracle_attr_blocker_alive_and_wake_by_scope(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "numpy": {"__init__.py": "def other():\n    return 1\n"},
            "consumer": {"__init__.py": "import numpy as np\ndef sort_values():\n    return np.argsort([1])\n"},
        },
    )
    try:
        numpy_init = tmp_path / "numpy" / "__init__.py"
        consumer_init = tmp_path / "consumer" / "__init__.py"
        err = f'''Traceback (most recent call last):
  File "{consumer_init}", line 3, in sort_values
    return np.argsort([1])
AttributeError: module 'numpy' has no attribute 'argsort' '''
        blockers = ctrl._build_blockers_for_names({"argsort"}, str(numpy_init), err, primary_name="argsort")
        assert blockers == {"<oracle-attr>:consumer||numpy|argsort|sort_values"}
        alive, _reason = ctrl._blockers_still_alive("argsort", blockers, entry_filepath=str(numpy_init))
        assert alive is True

        cache_key = (str(numpy_init), "", "argsort")
        ctrl._cache_failure_entry(cache_key, blockers, str(numpy_init))
        _write(consumer_init, "import numpy as np\n")
        ctrl._invalidate_source_caches(str(consumer_init))
        ctrl._wake_up_blocked("consumer", "sort_values", current_filepath=str(consumer_init))
        assert cache_key not in ctrl._failure_entries
        assert str(numpy_init) in ctrl._dirty_files
    finally:
        ctrl.cleanup()



def test_oracle_attr_blocker_is_exact_for_same_named_methods(tmp_path):
    ctrl, _target = _make_controller(
        tmp_path,
        {
            "numpy": {"__init__.py": "def other():\n    return 1\n"},
            "consumer": {
                "__init__.py": "import numpy as np\n\n"
                "class A:\n"
                "    def foo(self):\n"
                "        return np.argsort([1])\n\n"
                "class B:\n"
                "    def foo(self):\n"
                "        return np.argsort([2])\n"
            },
        },
    )
    try:
        numpy_init = tmp_path / "numpy" / "__init__.py"
        consumer_init = tmp_path / "consumer" / "__init__.py"
        err = f'''Traceback (most recent call last):
  File "{consumer_init}", line 5, in foo
    return np.argsort([1])
AttributeError: module 'numpy' has no attribute 'argsort' '''
        blockers = ctrl._build_blockers_for_names({"argsort"}, str(numpy_init), err, primary_name="argsort")
        assert blockers == {"<oracle-attr>:consumer|A|numpy|argsort|foo"}
        alive, _reason = ctrl._blockers_still_alive("argsort", blockers, entry_filepath=str(numpy_init))
        assert alive is True

        cache_key = (str(numpy_init), "", "argsort")
        ctrl._cache_failure_entry(cache_key, blockers, str(numpy_init))
        _write(
            consumer_init,
            "import numpy as np\n\n"
            "class A:\n"
            "    def foo(self):\n"
            "        return 1\n\n"
            "class B:\n"
            "    def foo(self):\n"
            "        return np.argsort([2])\n",
        )
        ctrl._invalidate_source_caches(str(consumer_init))
        alive, _reason = ctrl._blockers_still_alive("argsort", blockers, entry_filepath=str(numpy_init))
        assert alive is False

        ctrl._cache_failure_entry(cache_key, blockers, str(numpy_init))
        ctrl._wake_up_blocked("consumer", "foo", removed_scope="B", current_filepath=str(consumer_init))
        assert cache_key in ctrl._failure_entries
        ctrl._wake_up_blocked("consumer", "foo", removed_scope="A", current_filepath=str(consumer_init))
        assert cache_key not in ctrl._failure_entries
    finally:
        ctrl.cleanup()

def test_oracle_name_module_target_and_unsupported_fallbacks(tmp_path):
    ctrl, target = _make_controller(
        tmp_path,
        {
            "chdb": {"__init__.py": "def query():\n    return _chdb.query()\n"},
            "consumer": {"__init__.py": "import pyarrow\n"},
            "pyarrow": {"__init__.py": "VALUE = 1\n"},
        },
        target_source="import chdb\nsess = chdb.Session()\n",
    )
    try:
        chdb_init = tmp_path / "chdb" / "__init__.py"
        consumer_init = tmp_path / "consumer" / "__init__.py"
        pyarrow_init = tmp_path / "pyarrow" / "__init__.py"

        name_err = f'''Traceback (most recent call last):
  File "{chdb_init}", line 2, in query
    return _chdb.query()
NameError: name '_chdb' is not defined'''
        blockers = ctrl._build_blockers_for_names({"_chdb"}, str(chdb_init), name_err, primary_name="_chdb")
        assert blockers == {"<oracle-name>:chdb||_chdb|query"}

        bad_name = f'''Traceback (most recent call last):
  File "{chdb_init}", line 2, in query
    return 1
NameError: name '_chdb' is not defined'''
        assert ctrl._build_blockers_for_names({"_chdb"}, str(chdb_init), bad_name, primary_name="_chdb") == set()

        mod_err = f'''Traceback (most recent call last):
  File "{consumer_init}", line 1, in <module>
    import pyarrow
ModuleNotFoundError: No module named 'pyarrow' '''
        blockers = ctrl._build_blockers_for_names({"pyarrow"}, str(pyarrow_init), mod_err, primary_name="pyarrow")
        assert blockers == {"<oracle-module>:consumer|pyarrow|pyarrow|"}

        external = mod_err.replace("pyarrow", "external_pkg")
        assert ctrl._build_blockers_for_names({"external_pkg"}, str(chdb_init), external, primary_name="external_pkg") == set()

        target_err = f'''Traceback (most recent call last):
  File "{target}", line 2, in <module>
    sess = chdb.Session()
AttributeError: module 'chdb' has no attribute 'Session' '''
        assert ctrl._build_blockers_for_names({"Session"}, str(chdb_init), target_err, primary_name="Session") == set()

        value_err = f'''Traceback (most recent call last):
  File "{chdb_init}", line 2, in query
    return _chdb.query()
ValueError: bad'''
        assert ctrl._build_blockers_for_names({"_chdb"}, str(chdb_init), value_err, primary_name="_chdb") == set()
    finally:
        ctrl.cleanup()
