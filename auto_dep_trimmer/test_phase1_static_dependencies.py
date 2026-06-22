import ast
import json
import logging

from core.hdd import HDDController, build_unified_name_dependents
from core.symbol_graph import (
    LibrarySymbolGraph,
    collect_direct_module_attr_refs,
    collect_module_aliases,
)


def _write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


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
    aliases = collect_module_aliases(tree)
    assert aliases == {"np": "numpy"}

    records = {node.name: node for node in tree.body if hasattr(node, "name")}
    version_assign = tree.body[1]

    assert collect_direct_module_attr_refs(version_assign, aliases) == {
        ("numpy", "__version__")
    }
    assert collect_direct_module_attr_refs(records["convert"], aliases) == {
        ("numpy", "asarray")
    }
    assert collect_direct_module_attr_refs(records["shadowed"], aliases) == set()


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
    assert info.symbols["Wrapper"].external_refs == {
        ("provider", "asarray")
    }

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("consumer", "provider_version") in dependents[
        ("provider", "__version__")
    ]
    assert ("consumer", "convert") in dependents[("provider", "asarray")]
    assert edge_types[
        (("provider", "__version__"), ("consumer", "provider_version"))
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
        strategy="aggressive",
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
            "cycle": 0,
            "zero": 0,
            "total_unique": 1,
        }
        assert ctrl.get_blocker_attribution_stats()["graph"] == {
            "cross_import_scanned_files": 2,
            "cross_import_edges": 1,
            "module_attr_edges": 1,
        }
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
        "cycle": {("/tmp/b.py", "y")},
        "zero": {("/tmp/c.py", "z")},
    }
    ctrl._blocker_graph_stats = {
        "cross_import_scanned_files": 7,
        "cross_import_edges": 11,
        "module_attr_edges": 3,
    }
    ctrl._target_dir = str(tmp_path)
    ctrl.logger = logging.getLogger("phase1-test")

    expected = {
        "candidate_attribution": {
            "dep": 1,
            "cycle": 1,
            "zero": 1,
            "total_unique": 3,
        },
        "graph": {
            "cross_import_scanned_files": 7,
            "cross_import_edges": 11,
            "module_attr_edges": 3,
        },
    }
    assert ctrl.get_blocker_attribution_stats() == expected

    ctrl._write_blocker_attribution_report()
    report_path = tmp_path / "blocker_attribution_stats.json"
    assert json.loads(report_path.read_text(encoding="utf-8")) == expected
