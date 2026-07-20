import ast
import json
import logging

from core.hdd import HDDController, _filter_all_strings, build_unified_name_dependents
from core.symbol_graph import (
    LibrarySymbolGraph,
    collect_direct_module_attr_refs,
    collect_scoped_alias_bindings,
)


def _write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def test_filter_all_strings_preserves_empty_public_export_assignment():
    list_stmt = ast.parse('__all__ = ["Gone"]\n').body[0]
    filtered_list = _filter_all_strings(list_stmt, {"Gone"})
    assert ast.unparse(filtered_list) == "__all__ = []"

    tuple_stmt = ast.parse('__all__ = ("Gone",)\n').body[0]
    filtered_tuple = _filter_all_strings(tuple_stmt, {"Gone"})
    assert ast.unparse(filtered_tuple) == "__all__ = ()"

    partial_stmt = ast.parse('__all__ = ["Keep", "Gone"]\n').body[0]
    filtered_partial = _filter_all_strings(partial_stmt, {"Gone"})
    assert ast.unparse(filtered_partial) == "__all__ = ['Keep']"


def test_fast_retry_ignores_all_as_primary_candidate(tmp_path):
    module_path = tmp_path / "pkg" / "__init__.py"
    _write(module_path, '__all__ = ["Gone"]\n')
    target = tmp_path / "lambda.py"
    _write(target, "def handler(event, context):\n    return None\n")

    controller = HDDController(
        target_script=str(target),
        library_paths=[str(tmp_path / "pkg")],
        output_dir=str(tmp_path),
    )
    controller._test = lambda: (_ for _ in ()).throw(AssertionError("__all__ should not be tested"))

    before = module_path.read_text(encoding="utf-8")
    controller._prune_file_retry_woke(str(module_path), {"__all__"})
    assert module_path.read_text(encoding="utf-8") == before


def test_direct_module_attribute_examples_and_shadowing():
    tree = ast.parse(
        """
import numpy as np
version = np.__version__

def convert(data):
    return np.asarray(data)

def shadowed(np):
    return np.asarray(data)
"""
    )
    aliases = collect_scoped_alias_bindings(tree)
    assert aliases[("", "np")].primary == "numpy"
    assert aliases[("", "np")].imported == {"numpy"}

    records = {node.name: node for node in tree.body if hasattr(node, "name")}
    version_assign = tree.body[1]

    assert collect_direct_module_attr_refs(version_assign, aliases) == {
        ("numpy", "__version__")
    }
    assert collect_direct_module_attr_refs(records["convert"], aliases) == {
        ("numpy", "asarray")
    }
    assert collect_direct_module_attr_refs(records["shadowed"], aliases) == set()


def test_importfrom_submodule_alias_examples_and_shadowing():
    tree = ast.parse(
        """
from pandas.core import common as com
from pandas.compat.numpy import function as nv
from pandas import DataFrame as DF

def build(data, index):
    com.require_length_match(data, index)
    nv.validate_func("sum", (), {})
    return DF(data)

def shadowed(com):
    return com.require_length_match(data, index)
"""
    )

    def resolve_imported_module(_stmt, alias_name):
        return {
            "common": "pandas.core.common",
            "function": "pandas.compat.numpy.function",
        }.get(alias_name)

    aliases = collect_scoped_alias_bindings(
        tree, resolve_imported_module=resolve_imported_module
    )
    assert aliases[("", "com")].primary == "pandas.core.common"
    assert aliases[("", "com")].imported == {"pandas.core.common"}
    assert aliases[("", "nv")].primary == "pandas.compat.numpy.function"
    assert aliases[("", "nv")].imported == {"pandas.compat.numpy.function"}

    records = {node.name: node for node in tree.body if hasattr(node, "name")}
    assert collect_direct_module_attr_refs(records["build"], aliases) == {
        ("pandas.core.common", "require_length_match"),
        ("pandas.compat.numpy.function", "validate_func"),
    }
    assert collect_direct_module_attr_refs(records["shadowed"], aliases) == set()


def test_scoped_alias_bindings_resolve_class_body_alias():
    tree = ast.parse(
        """
class A:
    import numpy as np
    x = np.array([1])
"""
    )
    aliases = collect_scoped_alias_bindings(tree)
    assert aliases[("A", "np")].primary == "numpy"
    assert aliases[("A", "np")].imported == {"numpy"}
    assert collect_direct_module_attr_refs(tree.body[0], aliases) == {
        ("numpy", "array")
    }


def test_scoped_alias_bindings_prefer_inner_class_alias_over_module_alias():
    tree = ast.parse(
        """
import pandas as np

class A:
    import numpy as np
    x = np.array([1])
"""
    )
    aliases = collect_scoped_alias_bindings(tree)
    assert aliases[("", "np")].primary == "pandas"
    assert aliases[("A", "np")].primary == "numpy"
    assert collect_direct_module_attr_refs(tree.body[1], aliases) == {
        ("numpy", "array")
    }


def test_scoped_alias_bindings_resolve_nested_class_alias():
    tree = ast.parse(
        """
class A:
    class B:
        import scipy as sp
        x = sp.linalg
"""
    )
    aliases = collect_scoped_alias_bindings(tree)
    assert aliases[("A.B", "sp")].primary == "scipy"
    assert collect_direct_module_attr_refs(tree.body[0], aliases) == {
        ("scipy", "linalg")
    }


def test_symbol_graph_adds_module_attribute_dependents(tmp_path):
    provider = tmp_path / "provider"
    consumer = tmp_path / "consumer"
    _write(
        provider / "__init__.py",
        """
__version__ = "1.0"

def asarray(value):
    return value
""",
    )
    _write(
        consumer / "__init__.py",
        """
import provider as np

provider_version = np.__version__

def convert(data):
    return np.asarray(data)

class Wrapper:
    def convert(self, data):
        return np.asarray(data)
""",
    )

    graph = LibrarySymbolGraph(
        [str(provider), str(consumer)],
        covered_lines_map={},
        target_usage={},
    )

    info = graph.module_infos["consumer"]
    assert info.symbols["provider_version"].external_refs == {
        ("provider", "__version__")
    }
    assert info.symbols["convert"].external_refs == {
        ("provider", "asarray")
    }
    assert info.symbols["Wrapper"].external_refs == set()
    assert info.scoped_external_refs[("Wrapper", "convert")] == {
        ("provider", "asarray")
    }

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("consumer", "", "provider_version") in dependents[
        ("provider", "", "__version__")
    ]
    assert ("consumer", "", "convert") in dependents[("provider", "", "asarray")]
    assert ("consumer", "Wrapper", "convert") in dependents[
        ("provider", "", "asarray")
    ]
    assert edge_types[
        (("provider", "", "__version__"), ("consumer", "", "provider_version"))
    ] == {"module-attr"}


def test_symbol_graph_adds_importfrom_module_attribute_dependents(tmp_path):
    pandas = tmp_path / "pandas"
    _write(pandas / "__init__.py", "")
    _write(pandas / "core" / "__init__.py", "")
    _write(
        pandas / "core" / "common.py",
        """
def require_length_match(data, index):
    return None
""",
    )
    _write(pandas / "compat" / "__init__.py", "")
    _write(pandas / "compat" / "numpy" / "__init__.py", "")
    _write(
        pandas / "compat" / "numpy" / "function.py",
        """
def validate_func(name, args, kwargs):
    return None
""",
    )
    _write(
        pandas / "core" / "series.py",
        """
from pandas.core import common as com
from pandas.compat.numpy import function as nv
from pandas import DataFrame as DF

class Series:
    def __init__(self, data, index):
        com.require_length_match(data, index)
        nv.validate_func("sum", (), {})
        self.data = data
""",
    )

    graph = LibrarySymbolGraph([str(pandas)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["pandas.core.series"]
    assert info.alias_bindings[("", "com")].primary == "pandas.core.common"
    assert info.alias_bindings[("", "nv")].primary == "pandas.compat.numpy.function"
    assert info.symbols["Series"].external_refs == set()
    assert info.scoped_external_refs[("Series", "__init__")] == {
        ("pandas.core.common", "require_length_match"),
        ("pandas.compat.numpy.function", "validate_func"),
    }

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("pandas.core.series", "Series", "__init__") in dependents[
        ("pandas.core.common", "", "require_length_match")
    ]
    assert ("pandas.core.series", "Series", "__init__") in dependents[
        ("pandas.compat.numpy.function", "", "validate_func")
    ]
    assert edge_types[
        (
            ("pandas.core.common", "", "require_length_match"),
            ("pandas.core.series", "Series", "__init__"),
        )
    ] == {"module-attr"}


def test_module_attribute_edge_liveness_tracks_current_source(tmp_path):
    provider = tmp_path / "provider"
    consumer = tmp_path / "consumer"
    provider_init = provider / "__init__.py"
    consumer_init = consumer / "__init__.py"
    _write(provider_init, '__version__ = "1.0"\n')
    _write(
        consumer_init,
        "import provider as np\nprovider_version = np.__version__\n",
    )

    ctrl = HDDController.__new__(HDDController)
    ctrl.library_paths = [str(provider), str(consumer)]
    ctrl._package_roots = {
        "provider": str(provider),
        "consumer": str(consumer),
    }
    ctrl._module_attr_ref_cache = {}

    assert ctrl._module_attr_edge_alive(
        "provider", "__version__", "consumer", "provider_version"
    )

    _write(consumer_init, "provider_version = 'fixed'\n")
    ctrl._module_attr_ref_cache.clear()
    assert not ctrl._module_attr_edge_alive(
        "provider", "__version__", "consumer", "provider_version"
    )


def test_hdd_attributes_failed_provider_removal_to_dependent_symbol(tmp_path):
    provider = tmp_path / "provider"
    consumer = tmp_path / "consumer"
    target = tmp_path / "lambda.py"
    provider_init = provider / "__init__.py"
    _write(provider_init, "__version__ = \"1.0\"\n")
    _write(
        consumer / "__init__.py",
        "import provider as np\nprovider_version: str = np.__version__\n",
    )
    _write(target, "def handler(event, context):\n    return \"ok\"\n")

    graph = LibrarySymbolGraph(
        [str(provider), str(consumer)],
        covered_lines_map={},
        target_usage={},
    )
    ctrl = HDDController(
        str(target),
        [str(provider), str(consumer)],
        symbol_graph=graph,
            )
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "__version__",
            str(provider_init),
            "AttributeError: module provider has no attribute __version__",
        )

        assert blockers == {"<dep>:consumer.provider_version"}
        assert ctrl.get_blocker_attribution_stats()["candidate_attribution"] == {
            "dep": 1,
            "direct": 0,
            "oracle_guided": 0,
            "cycle": 0,
            "zero": 0,
            "total_unique": 1,
        }
        assert ctrl.get_blocker_attribution_stats()["graph"] == {
            "cross_import_scanned_files": 2,
            "cross_import_edges": 1,
            "module_attr_edges": 1,
            "class_member_edges": 0,
            "class_attr_edges": 0,
            "annotation_edges": 0,
            "reexport_edges": 1,
        }
    finally:
        ctrl.cleanup()


def test_failed_bundle_blame_includes_side_effect_removed_name(tmp_path):
    provider = tmp_path / "provider"
    consumer = tmp_path / "consumer"
    target = tmp_path / "lambda.py"
    provider_init = provider / "__init__.py"
    _write(
        provider_init,
        """
def primary():
    return side()

def side():
    return 1
""",
    )
    _write(consumer / "__init__.py", "from provider import side\n")
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph(
        [str(provider), str(consumer)],
        covered_lines_map={},
        target_usage={},
    )
    ctrl = HDDController(
        str(target),
        [str(provider), str(consumer)],
        symbol_graph=graph,
            )
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        before_defs = {"primary", "side"}
        trial_tree = ast.parse("pass\n")

        blame = ctrl._blame_names_for_failed_trial(
            "primary",
            before_defs,
            trial_tree,
            {"primary", "side"},
            "RuntimeError: failed",
        )
        assert blame == {("", "primary"), ("", "side")}
        blockers, origins = ctrl._build_blockers_for_names(
            blame,
            str(provider_init),
            "RuntimeError: failed",
            primary_name="primary",
            return_origins=True,
        )
        assert blockers == {"<dep>:consumer.side"}
        assert origins == {"<dep>:consumer.side": {("provider", "", "side")}}
        assert ctrl._blockers_still_alive(
            "primary", blockers, entry_filepath=str(provider_init)
        )[0] is False
        alive, reason = ctrl._blockers_still_alive(
            "primary",
            blockers,
            entry_filepath=str(provider_init),
            blocker_origins=origins,
        )
        assert alive is True
        assert "provider.side" in reason

        cache_key = (str(provider_init), "primary")
        ctrl._cache_failure_entry(
            cache_key, blockers, str(provider_init), blocker_origins=origins
        )
        assert ctrl._cached_failure_should_skip(
            cache_key, ctrl._failure_entries[cache_key], str(provider_init), "primary", 1, 1
        ) is True
        assert cache_key in ctrl._failure_entries

        woke = ctrl._wake_up_blocked(
            "consumer", "side", current_filepath=str(consumer / "__init__.py")
        )
        assert woke == set()
        assert cache_key not in ctrl._failure_entries
        assert str(provider_init) in ctrl._dirty_files
        assert ctrl._woke_names.get(str(provider_init)) == {("", "primary")}

        hinted, narrowed = ctrl._blame_names_for_failed_trial(
            "primary",
            before_defs,
            trial_tree,
            {"primary", "side"},
            "ImportError: cannot import name 'side' from 'provider'",
            return_hint_narrowed=True,
        )
        assert narrowed is True
        assert hinted == {("", "side")}
    finally:
        ctrl.cleanup()


def test_hint_blame_without_downstream_uses_hinted_name_as_blocker(tmp_path):
    provider = tmp_path / "provider"
    target = tmp_path / "lambda.py"
    provider_init = provider / "__init__.py"
    _write(
        provider_init,
        """
def primary():
    return side()

def side():
    return 1
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph(
        [str(provider)],
        covered_lines_map={},
        target_usage={},
    )
    ctrl = HDDController(
        str(target),
        [str(provider)],
        symbol_graph=graph,
            )
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        before_defs = {"primary", "side"}
        trial_tree = ast.parse("pass\n")
        oracle_error = "ImportError: cannot import name 'side' from 'provider'"

        hinted, narrowed = ctrl._blame_names_for_failed_trial(
            "primary",
            before_defs,
            trial_tree,
            {"primary", "side"},
            oracle_error,
            return_hint_narrowed=True,
        )
        assert narrowed is True
        assert hinted == {("", "side")}

        blockers = ctrl._build_blockers_for_names(
            hinted,
            str(provider_init),
            oracle_error,
            primary_name="primary",
            direct_fallback_names=hinted - {"primary"},
        )
        assert blockers == {"<direct>:provider.side"}
        assert ctrl._blockers_still_alive(
            "primary", blockers, entry_filepath=str(provider_init)
        )[0]

        cache_key = (str(provider_init), "", "primary")
        ctrl._cache_failure_entry(cache_key, blockers, str(provider_init))
        assert cache_key in ctrl._blocked_by["<direct>:provider.side"]

        _write(provider_init, "def primary():\n    return 1\n")
        ctrl._invalidate_source_caches(str(provider_init))
        woke = ctrl._wake_up_blocked("provider", "side", current_filepath=str(provider_init))
        assert woke == {("", "primary")}
        assert cache_key not in ctrl._failure_entries
    finally:
        ctrl.cleanup()


def test_hdd_attributes_importfrom_module_alias_failure_to_dependent_symbol(tmp_path):
    pandas = tmp_path / "pandas"
    target = tmp_path / "lambda.py"
    common_py = pandas / "core" / "common.py"
    series_py = pandas / "core" / "series.py"
    _write(pandas / "__init__.py", "")
    _write(pandas / "core" / "__init__.py", "")
    _write(
        common_py,
        """
def require_length_match(data, index):
    return None
""",
    )
    _write(
        series_py,
        """
from pandas.core import common as com

class Series:
    def __init__(self, data, index):
        com.require_length_match(data, index)
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(pandas)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(
        str(target),
        [str(pandas)],
        symbol_graph=graph,
            )
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "require_length_match",
            str(common_py),
            "AttributeError: module pandas.core.common has no attribute require_length_match",
        )

        assert blockers == {"<dep>:pandas.core.series:Series.__init__"}
        assert ctrl._module_attr_edge_alive(
            "pandas.core.common",
            "require_length_match",
            "pandas.core.series",
            "__init__",
            dependent_scope="Series",
        )

        _write(
            series_py,
            """
class Series:
    def __init__(self, data, index):
        self.data = data
""",
        )
        ctrl._module_attr_ref_cache.clear()
        assert not ctrl._module_attr_edge_alive(
            "pandas.core.common",
            "require_length_match",
            "pandas.core.series",
            "__init__",
            dependent_scope="Series",
        )
    finally:
        ctrl.cleanup()


def test_hdd_attributes_same_class_member_failure_to_dependent_method(tmp_path):
    pkg = tmp_path / "pkg"
    target = tmp_path / "lambda.py"
    mod_py = pkg / "ops.py"
    _write(pkg / "__init__.py", "")
    _write(
        mod_py,
        """
class OpsMixin:
    def _arith_method(self, other):
        return other

    def __pow__(self, other):
        return self._arith_method(other)
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(str(target), [str(pkg)], symbol_graph=graph)
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "_arith_method",
            str(mod_py),
            "AttributeError: 'OpsMixin' object has no attribute '_arith_method'",
        )
        assert blockers == {"<dep>:pkg.ops:OpsMixin.__pow__"}
        assert ctrl.get_blocker_attribution_stats()["graph"]["class_member_edges"] == 1
        assert ctrl._scoped_class_member_edge_alive("pkg.ops", "OpsMixin", "_arith_method", "pkg.ops", "OpsMixin", "__pow__")

        _write(
            mod_py,
            """
class OpsMixin:
    def _arith_method(self, other):
        return other

    def __pow__(self, other):
        return other
""",
        )
        ctrl._invalidate_source_caches(str(mod_py))
        assert not ctrl._scoped_class_member_edge_alive("pkg.ops", "OpsMixin", "_arith_method", "pkg.ops", "OpsMixin", "__pow__")
    finally:
        ctrl.cleanup()


def test_hdd_attributes_property_backing_field_failure_to_property(tmp_path):
    pkg = tmp_path / "pkg"
    target = tmp_path / "lambda.py"
    mod_py = pkg / "categorical.py"
    _write(pkg / "__init__.py", "")
    _write(
        mod_py,
        """
class Categorical:
    _codes = ()

    @property
    def codes(self):
        return self._codes
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(str(target), [str(pkg)], symbol_graph=graph)
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "_codes",
            str(mod_py),
            "AttributeError: 'Categorical' object has no attribute '_codes'",
        )
        assert blockers == {"<dep>:pkg.categorical:Categorical.codes"}
    finally:
        ctrl.cleanup()


def test_hdd_attributes_explicit_class_attr_failure_to_consumer(tmp_path):
    pkg = tmp_path / "pkg"
    target = tmp_path / "lambda.py"
    mod_py = pkg / "frame.py"
    _write(pkg / "__init__.py", "")
    _write(
        mod_py,
        """
class DataFrame:
    @classmethod
    def _from_mgr(cls, mgr):
        return cls()

def make_frame(mgr):
    return DataFrame._from_mgr(mgr)
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(str(target), [str(pkg)], symbol_graph=graph)
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "_from_mgr",
            str(mod_py),
            "AttributeError: type object 'DataFrame' has no attribute '_from_mgr'",
        )
        assert blockers == {"<dep>:pkg.frame.make_frame"}
        assert ctrl._scoped_class_attr_edge_alive("pkg.frame", "DataFrame", "_from_mgr", "pkg.frame", "", "make_frame")

        _write(
            mod_py,
            """
class DataFrame:
    @classmethod
    def _from_mgr(cls, mgr):
        return cls()

def make_frame(mgr):
    return DataFrame()
""",
        )
        ctrl._invalidate_source_caches(str(mod_py))
        assert not ctrl._scoped_class_attr_edge_alive("pkg.frame", "DataFrame", "_from_mgr", "pkg.frame", "", "make_frame")
    finally:
        ctrl.cleanup()


def test_relative_init_reexport_uses_package_aware_import_resolution(tmp_path):
    numpy = tmp_path / "numpy"
    target = tmp_path / "lambda.py"
    version_py = numpy / "version.py"
    init_py = numpy / "__init__.py"
    _write(init_py, "from .version import __version__\n")
    _write(version_py, "__version__ = '1.0'\n")
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(numpy)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(str(target), [str(numpy)], symbol_graph=graph)
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "__version__",
            str(version_py),
            "ImportError: cannot import name '__version__' from 'numpy.version'",
        )
        assert blockers == {"<dep>:numpy.__version__"}
        assert ctrl._static_import_edge_alive("numpy", "numpy.version", "__version__", "__version__")[0]

        _write(init_py, "\n")
        ctrl._import_edge_cache.clear()
        assert not ctrl._static_import_edge_alive("numpy", "numpy.version", "__version__", "__version__")[0]
    finally:
        ctrl.cleanup()


def test_hdd_attributes_future_annotations_failure_to_annotated_symbol(tmp_path):
    pkg = tmp_path / "pkg"
    target = tmp_path / "lambda.py"
    mod_py = pkg / "model.py"
    _write(pkg / "__init__.py", "")
    _write(
        mod_py,
        """
from __future__ import annotations

class Model:
    value: MissingType
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    ctrl = HDDController(str(target), [str(pkg)], symbol_graph=graph)
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        blockers = ctrl._build_blockers(
            "annotations",
            str(mod_py),
            "NameError: name 'MissingType' is not defined",
        )
        assert blockers == {"<dep>:pkg.model.Model"}
        assert ctrl.get_blocker_attribution_stats()["graph"]["annotation_edges"] == 1
    finally:
        ctrl.cleanup()


def test_all_current_library_files_are_scanned(tmp_path):
    package = tmp_path / "pkg"
    single = tmp_path / "standalone.py"
    _write(package / "__init__.py", "")
    _write(package / "covered.py", "")
    _write(package / "uncovered_survivor.py", "from pkg import covered\n")
    _write(single, "VALUE = 1\n")

    ctrl = HDDController.__new__(HDDController)
    ctrl.library_paths = [str(package), str(single)]

    assert ctrl._iter_current_library_py_files() == sorted(
        [
            str(package / "__init__.py"),
            str(package / "covered.py"),
            str(package / "uncovered_survivor.py"),
            str(single),
        ]
    )


def test_blocker_attribution_report_shape(tmp_path):
    ctrl = HDDController.__new__(HDDController)
    ctrl._blocker_attribution_seen = {
        "dep": {("/tmp/a.py", "x")},
        "direct": {("/tmp/d.py", "w")},
        "oracle_guided": {("/tmp/o.py", "q")},
        "cycle": {("/tmp/b.py", "y")},
        "zero": {("/tmp/c.py", "z")},
    }
    ctrl._blocker_graph_stats = {
        "cross_import_scanned_files": 7,
        "cross_import_edges": 11,
        "module_attr_edges": 3,
        "class_member_edges": 5,
        "class_attr_edges": 2,
        "annotation_edges": 1,
        "reexport_edges": 11,
    }
    ctrl._target_dir = str(tmp_path)
    ctrl.logger = logging.getLogger("phase1-test")
    ctrl._zero_retry_stats = {
        "zero_downstream_true": 2,
        "zero_downstream_false": 3,
        "zero_downstream_retry_attempts": 4,
        "zero_isolated_skipped": 5,
        "zero_final_sweep_attempts": 6,
    }

    expected = {
        "candidate_attribution": {
            "cycle": 1,
            "dep": 1,
            "direct": 1,
            "oracle_guided": 1,
            "zero": 1,
            "total_unique": 5,
        },
        "graph": {
            "cross_import_scanned_files": 7,
            "cross_import_edges": 11,
            "module_attr_edges": 3,
            "class_member_edges": 5,
            "class_attr_edges": 2,
            "annotation_edges": 1,
            "reexport_edges": 11,
        },
        "zero_retry": {
            "zero_downstream_true": 2,
            "zero_downstream_false": 3,
            "zero_downstream_retry_attempts": 4,
            "zero_isolated_skipped": 5,
            "zero_final_sweep_attempts": 6,
        },
        "static_skip": {},
    }
    assert ctrl.get_blocker_attribution_stats() == expected

    ctrl._write_blocker_attribution_report()
    report_path = tmp_path / "blocker_attribution_stats.json"
    assert json.loads(report_path.read_text(encoding="utf-8")) == expected

def test_scope_aware_origin_filters_same_module_same_name_class_members(tmp_path):
    provider = tmp_path / "provider"
    target = tmp_path / "lambda.py"
    provider_init = provider / "__init__.py"
    _write(
        provider_init,
        """
class A:
    def shift(self):
        return 1

    def use_a(self):
        return self.shift()

class B:
    def shift(self):
        return 2

    def use_b(self):
        return self.shift()
""",
    )
    _write(target, "def handler(event, context):\n    return 'ok'\n")

    graph = LibrarySymbolGraph(
        [str(provider)],
        covered_lines_map={},
        target_usage={},
    )
    ctrl = HDDController(
        str(target),
        [str(provider)],
        symbol_graph=graph,
            )
    try:
        ctrl._build_cross_imports(ctrl._iter_current_library_py_files())
        a_blockers = ctrl._current_dep_blocker_ids_for_subject(
            "provider", "shift", origin_scope="A"
        )
        b_blockers = ctrl._current_dep_blocker_ids_for_subject(
            "provider", "shift", origin_scope="B"
        )

        assert a_blockers == {"<dep>:provider:A.use_a"}
        assert b_blockers == {"<dep>:provider:B.use_b"}

        alive, reason = ctrl._blockers_still_alive(
            "primary",
            {"<dep>:provider:A.use_a"},
            entry_filepath=str(provider_init),
            blocker_origins={"<dep>:provider:A.use_a": {("provider", "A", "shift")}},
        )
        assert alive is True
        assert "provider.A.shift" in reason

        alive, reason = ctrl._blockers_still_alive(
            "primary",
            {"<dep>:provider:B.use_b"},
            entry_filepath=str(provider_init),
            blocker_origins={"<dep>:provider:B.use_b": {("provider", "A", "shift")}},
        )
        assert alive is False
        assert "provider.A.shift" in reason
    finally:
        ctrl.cleanup()
