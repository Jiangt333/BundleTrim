import ast
from core.hdd import build_unified_name_dependents
from core.symbol_graph import LibrarySymbolGraph


def _write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def test_import_time_compound_definitions_are_module_symbols(tmp_path):
    pkg = tmp_path / "pkg"
    _write(pkg / "type_src.py", "class Y:\n    pass\n")
    _write(
        pkg / "module_a.py",
        """
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pkg.type_src import Y

    def type_only_func() -> Y:
        ...

if True:
    def f():
        pass

    class C:
        class_attr = 1

    x = C()
    y: int = x

    def deco(func):
        return func

    @deco
    def decorated():
        return print(y)

def outer():
    local_value = 1
    def inner():
        return local_value
    return inner
""",
    )

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["pkg.module_a"]

    assert {"Y", "type_only_func", "f", "C", "x", "y", "deco", "decorated", "outer"} <= set(info.symbols)
    assert "local_value" not in info.symbols
    assert "inner" not in info.symbols
    assert "class_attr" not in info.symbols
    assert info.providers["Y"].kind == "import_symbol"
    assert info.providers["Y"].module_name == "pkg.type_src"
    assert info.symbols["x"].scoped_refs == {("", "C")}
    assert ("", "x") in info.symbols["y"].scoped_refs
    assert ("", "deco") in info.symbols["decorated"].scoped_refs
    assert ("", "print") in info.symbols["decorated"].scoped_refs
    assert ("", "y") in info.symbols["decorated"].scoped_refs

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("pkg.module_a", "", "x") in dependents[("pkg.module_a", "", "C")]
    assert ("pkg.module_a", "", "y") in dependents[("pkg.module_a", "", "x")]
    assert ("pkg.module_a", "", "decorated") in dependents[("pkg.module_a", "", "deco")]
    assert edge_types[(("pkg.module_a", "", "deco"), ("pkg.module_a", "", "decorated"))] == {"local-ref"}


def test_all_exports_static_and_dynamic_fallback_include_import_time_defs(tmp_path):
    pkg = tmp_path / "pkg"
    _write(
        pkg / "module_static.py",
        """
if True:
    __all__ = ("foo", "bar")
    def foo(): ...
    def bar(): ...
    def baz(): ...
""",
    )
    _write(
        pkg / "module_dynamic.py",
        """
if True:
    __all__ = ["foo"]
    __all__.append("bar")
    def foo(): ...
    def bar(): ...
    def baz(): ...
    def _hidden(): ...
""",
    )

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    static_info = graph.module_infos["pkg.module_static"]
    dynamic_info = graph.module_infos["pkg.module_dynamic"]

    assert static_info.all_exports == {"foo", "bar"}
    assert static_info.all_exports_exact is True
    assert graph.export_names("pkg.module_static") == {"foo", "bar"}
    assert dynamic_info.all_exports == {"foo"}
    assert dynamic_info.all_exports_exact is False
    assert graph.export_names("pkg.module_dynamic") == {"foo", "bar", "baz"}


def test_cross_import_edges_are_first_class_graph_edges(tmp_path):
    pkg = tmp_path / "pkg"
    _write(pkg / "module_a.py", "x = 10\n")
    _write(pkg / "module_b.py", "from pkg.module_a import x\ny = x + 1\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    assert graph.cross_imports["pkg.module_a"]["pkg.module_b"]["x"] == {("", "x")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("pkg.module_b", "", "x") in dependents[("pkg.module_a", "", "x")]
    assert edge_types[(("pkg.module_a", "", "x"), ("pkg.module_b", "", "x"))] == {"static-import"}
    assert ("pkg.module_b", "", "y") in dependents[("pkg.module_b", "", "x")]


def test_star_import_edges_resolve_export_to_actual_user(tmp_path):
    pkg = tmp_path / "pkg"
    _write(
        pkg / "module_a.py",
        """
__all__ = ("spam", "eggs")
def spam(): ...
def eggs(): ...
def ham(): ...
""",
    )
    _write(pkg / "module_b.py", "from pkg.module_a import *\nx = spam()\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    assert graph.resolve_symbol("pkg.module_b", "spam") == ("pkg.module_a", "spam")
    assert graph.cross_imports["pkg.module_a"]["pkg.module_b"]["spam"] == {("", "x")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("pkg.module_b", "", "x") in dependents[("pkg.module_a", "", "spam")]
    assert edge_types[(("pkg.module_a", "", "spam"), ("pkg.module_b", "", "x"))] == {"static-import"}


def test_attribute_decorator_dependency_is_preserved(tmp_path):
    pkg = tmp_path / "pkg"
    _write(
        pkg / "module_a.py",
        """
import functools

@functools.lru_cache()
def compute():
    return 1
""",
    )

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["pkg.module_a"]
    assert ("", "functools") in info.symbols["compute"].scoped_refs
    assert info.symbols["compute"].external_refs == {("functools", "lru_cache")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("pkg.module_a", "", "compute") in dependents[("pkg.module_a", "", "functools")]
    assert ("pkg.module_a", "", "compute") in dependents[("functools", "", "lru_cache")]
    assert edge_types[(("functools", "", "lru_cache"), ("pkg.module_a", "", "compute"))] == {"module-attr"}



def test_imported_class_member_call_edges_to_provider_member(tmp_path):
    _write(
        tmp_path / "shapes.py",
        """
class Circle:
    @staticmethod
    def area(r):
        return 3.14 * r * r
""",
    )
    _write(
        tmp_path / "consumer.py",
        """
from shapes import Circle

a = Circle.area(5)
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "shapes.py"), str(tmp_path / "consumer.py")],
        covered_lines_map={},
        target_usage={},
    )
    info = graph.module_infos["consumer"]

    assert graph.resolve_symbol("consumer", "Circle") == ("shapes", "Circle")
    assert info.symbols["a"].imported_class_member_refs == {("shapes", "Circle", "area")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("consumer", "", "a") in dependents[("shapes", "Circle", "area")]
    assert edge_types[(("shapes", "Circle", "area"), ("consumer", "", "a"))] == {"imported-class-member"}


def test_imported_class_member_alias_edges_to_provider_member(tmp_path):
    _write(
        tmp_path / "shapes.py",
        """
class Circle:
    @staticmethod
    def area(r):
        return 3.14 * r * r
""",
    )
    _write(
        tmp_path / "consumer.py",
        """
from shapes import Circle as C

a = C.area(5)
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "shapes.py"), str(tmp_path / "consumer.py")],
        covered_lines_map={},
        target_usage={},
    )
    info = graph.module_infos["consumer"]

    assert graph.resolve_symbol("consumer", "C") == ("shapes", "Circle")
    assert info.symbols["a"].imported_class_member_refs == {("shapes", "Circle", "area")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("consumer", "", "a") in dependents[("shapes", "Circle", "area")]
    assert edge_types[(("shapes", "Circle", "area"), ("consumer", "", "a"))] == {"imported-class-member"}


def test_reexported_imported_class_member_keeps_final_member_edge(tmp_path):
    shapes = tmp_path / "shapes"
    _write(
        shapes / "core.py",
        """
class Circle:
    @staticmethod
    def area(r):
        return 3.14 * r * r
""",
    )
    _write(
        shapes / "__init__.py",
        """
from .core import Circle
area = Circle.area
""",
    )
    _write(
        tmp_path / "consumer.py",
        """
from shapes import area

a = area(5)
""",
    )

    graph = LibrarySymbolGraph(
        [str(shapes), str(tmp_path / "consumer.py")],
        covered_lines_map={},
        target_usage={},
    )
    shapes_info = graph.module_infos["shapes"]

    assert graph.resolve_symbol("shapes", "Circle") == ("shapes.core", "Circle")
    assert graph.resolve_symbol("consumer", "area") == ("shapes", "area")
    assert shapes_info.symbols["area"].imported_class_member_refs == {("shapes.core", "Circle", "area")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("shapes", "", "area") in dependents[("shapes.core", "Circle", "area")]
    assert edge_types[(("shapes.core", "Circle", "area"), ("shapes", "", "area"))] == {"imported-class-member"}
    assert ("consumer", "", "area") in dependents[("shapes", "", "area")]
    assert ("consumer", "", "a") in dependents[("consumer", "", "area")]


def test_scoped_live_does_not_flatten_same_named_class_members(tmp_path):
    _write(
        tmp_path / "lib.py",
        """
class A:
    def same(self):
        return helper()

class B:
    def same(self):
        return 2

def same():
    return 3

def helper():
    return 4

value = A.same
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )

    assert graph.is_live_symbol("lib", "same", "A")
    assert not graph.is_live_symbol("lib", "same", "B")
    assert not graph.is_live_symbol("lib", "same", "")
    assert graph.is_live_symbol("lib", "helper", "")
    assert ("lib", "A", "same") in graph.live_graph_symbols
    assert ("lib", "B", "same") not in graph.live_graph_symbols
    assert ("lib", "", "same") not in graph.live_graph_symbols



def test_hdd_live_symbol_skip_is_scoped_for_same_named_class_members(tmp_path):
    from core.hdd import HDDController

    _write(
        tmp_path / "lib.py",
        """
class A:
    def same(self):
        return helper()

class B:
    def same(self):
        return 2

def helper():
    return 4

value = A.same
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )
    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(tmp_path / "lib.py")],
        symbol_graph=graph,
        strategy="conservative",
            )
    filepath = str(tmp_path / "lib.py")

    assert hdd._should_skip_candidate_name(filepath, ("A", "same"))
    assert not hdd._should_skip_candidate_name(filepath, ("B", "same"))
    assert not hdd._should_skip_candidate_name(filepath, ("", "same"))


def test_hdd_live_symbol_skip_is_disabled_for_aggressive_and_auto(tmp_path):
    from core.hdd import HDDController

    _write(
        tmp_path / "lib.py",
        """
class A:
    def same(self):
        return helper()

def helper():
    return 4

value = A.same
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )
    filepath = str(tmp_path / "lib.py")
    for strategy in ("aggressive", "auto"):
        hdd = HDDController(
            str(tmp_path / "entry.py"),
            [str(tmp_path / "lib.py")],
            symbol_graph=graph,
            strategy=strategy,
        )
        assert graph.is_live_symbol("lib", "same", "A")
        assert not hdd._should_skip_candidate_name(filepath, ("A", "same"))


def test_hdd_predicts_static_import_failure_without_oracle(tmp_path):
    from core.hdd import HDDController, _build_unified_def_use, _compute_name_bundle, _failure_cache_key

    pkg = tmp_path / "pkg"
    _write(pkg / "__init__.py", "")
    _write(
        pkg / "provider.py",
        """
def func():
    return 1
""",
    )
    _write(
        pkg / "consumer.py",
        """
from .provider import func

value = func
""",
    )

    graph = LibrarySymbolGraph(
        [str(pkg)],
        covered_lines_map={},
        target_usage={},
    )
    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(pkg)],
        symbol_graph=graph,
    )
    provider_path = str(pkg / "provider.py")
    tree = ast.parse((pkg / "provider.py").read_text(encoding="utf-8"))
    def_names, use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
    stmt = tree.body[0]
    symbol = ("", "func")
    bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)

    assert hdd._predict_static_bundle_removal_failure(
        provider_path, stmt, symbol, bundle_stmts, bundle_names, all_stmts
    )

    cache_key = _failure_cache_key(provider_path, stmt, symbol)
    entry = hdd._failure_entries[cache_key]
    assert entry["blockers"]
    assert any("pkg.consumer" in blocker for blocker in entry["blockers"])
    assert hdd._static_skip_stats["predicted_failure_skips"] == 1
    assert hdd._oracle_stats["attempts"] == 0


def test_hdd_static_predict_all_blocker_is_self_resolvable_for_literal_bundle(tmp_path):
    from core.hdd import HDDController, _build_unified_def_use, _compute_name_bundle

    pkg = tmp_path / "pkg"
    _write(
        pkg / "__init__.py",
        """
from .memory import MemorizedResult

__all__ = ["MemorizedResult"]
""",
    )
    _write(pkg / "memory.py", "class MemorizedResult:\n    pass\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    hdd = HDDController(str(tmp_path / "entry.py"), [str(pkg)], symbol_graph=graph)
    filepath = str(pkg / "__init__.py")
    tree = ast.parse((pkg / "__init__.py").read_text(encoding="utf-8"))
    def_names, use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
    stmt = tree.body[0]
    symbol = ("", "MemorizedResult")
    bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)

    assert not hdd._predict_static_bundle_removal_failure(
        filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
    )
    assert hdd._failure_entries == {}
    assert hdd._static_skip_stats["predicted_failure_skips"] == 0

    def oracle():
        hdd._oracle_stats["attempts"] += 1
        return True

    hdd._test = oracle
    hdd._prune_file(filepath)
    text = (pkg / "__init__.py").read_text(encoding="utf-8")
    assert "MemorizedResult" not in text
    assert "__all__ = []" in text
    assert hdd._oracle_stats["attempts"] >= 1


def test_hdd_static_predict_all_blocker_self_resolves_with_static_extend(tmp_path):
    from core.hdd import HDDController, _build_unified_def_use, _compute_name_bundle

    pkg = tmp_path / "pkg"
    _write(
        pkg / "__init__.py",
        """
from .foo import A

__all__ = ["A"]
__all__.extend(("subpackage",))
""",
    )
    _write(pkg / "foo.py", "class A:\n    pass\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    hdd = HDDController(str(tmp_path / "entry.py"), [str(pkg)], symbol_graph=graph)
    filepath = str(pkg / "__init__.py")
    info = graph.get_module_info_by_path(filepath)
    assert info is not None
    assert info.all_exports_exact is False

    tree = ast.parse((pkg / "__init__.py").read_text(encoding="utf-8"))
    def_names, use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
    stmt = tree.body[0]
    symbol = ("", "A")
    bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)

    assert not hdd._predict_static_bundle_removal_failure(
        filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
    )
    assert hdd._failure_entries == {}
    assert hdd._static_skip_stats["predicted_failure_skips"] == 0


def test_hdd_static_predict_keeps_external_blocker_after_all_filter(tmp_path):
    from core.hdd import HDDController, _build_unified_def_use, _compute_name_bundle, _failure_cache_key

    joblib = tmp_path / "joblib"
    _write(
        joblib / "__init__.py",
        """
from .memory import Memory

__all__ = ["Memory"]
""",
    )
    _write(joblib / "memory.py", "class Memory:\n    pass\n")
    sklearn = tmp_path / "sklearn"
    _write(sklearn / "__init__.py", "")
    _write(sklearn / "utils" / "__init__.py", "")
    _write(sklearn / "utils" / "_joblib.py", "from joblib import Memory\n")

    graph = LibrarySymbolGraph([str(joblib), str(sklearn)], covered_lines_map={}, target_usage={})
    hdd = HDDController(str(tmp_path / "entry.py"), [str(joblib), str(sklearn)], symbol_graph=graph)
    filepath = str(joblib / "__init__.py")
    tree = ast.parse((joblib / "__init__.py").read_text(encoding="utf-8"))
    def_names, use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
    stmt = tree.body[0]
    symbol = ("", "Memory")
    bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)

    assert hdd._predict_static_bundle_removal_failure(
        filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
    )
    cache_key = _failure_cache_key(filepath, stmt, symbol)
    entry = hdd._failure_entries[cache_key]
    assert any("sklearn.utils._joblib" in blocker for blocker in entry["blockers"])
    assert all("joblib.__all__" not in blocker for blocker in entry["blockers"])


def test_hdd_static_predict_dynamic_all_remains_conservative(tmp_path):
    from core.hdd import HDDController, _build_unified_def_use

    pkg = tmp_path / "pkg"
    _write(
        pkg / "__init__.py",
        """
from .memory import MemorizedResult

name = "MemorizedResult"
__all__ = []
__all__.append(name)
""",
    )
    _write(pkg / "memory.py", "class MemorizedResult:\n    pass\n")

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    hdd = HDDController(str(tmp_path / "entry.py"), [str(pkg)], symbol_graph=graph)
    filepath = str(pkg / "__init__.py")
    module = graph.get_module_info_by_path(filepath)
    assert module is not None
    assert module.all_exports_exact is False

    tree = ast.parse((pkg / "__init__.py").read_text(encoding="utf-8"))
    def_names, use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
    blockers, origins = hdd._filter_self_resolvable_bundle_blockers(
        filepath,
        {"<dep>:pkg.__all__"},
        {"<dep>:pkg.__all__": {("pkg", "", "MemorizedResult")}},
        set(all_stmts),
        {("", "MemorizedResult")},
        all_stmts,
    )

    assert blockers == {"<dep>:pkg.__all__"}
    assert origins == {"<dep>:pkg.__all__": {("pkg", "", "MemorizedResult")}}


def test_failure_attribution_filters_all_local_bundle_blocker_kinds(tmp_path):
    from core.hdd import HDDController

    pkg = tmp_path / "pkg"
    filepath = pkg / "__init__.py"
    _write(filepath, "def primary():\n    return helper()\n\ndef helper():\n    return 1\n")
    _write(tmp_path / "entry.py", "def handler(event, context):\n    return 'ok'\n")

    hdd = HDDController(str(tmp_path / "entry.py"), [str(pkg)], symbol_graph=None)
    bundle_names = {("", "primary"), ("", "helper"), ("", "local")}
    blockers = {
        "<dep>:pkg.helper",
        "<dep>:consumer.external",
        "<direct>:pkg.local",
        "<direct>:consumer.external",
        "<oracle-import>:pkg|provider|Value|helper|",
        "<oracle-module>:pkg|provider|local|",
        "<oracle-attr>:pkg||provider|value|primary",
        "<oracle-attr>:consumer||provider|value|external",
        "<oracle-name>:pkg||missing|local",
        "<oracle-name>:consumer||missing|external",
        "<cycle>:pkg",
    }
    origins = {blocker: {("pkg", "", "primary")} for blocker in blockers}

    filtered, filtered_origins = hdd._filter_self_resolvable_bundle_blockers(
        str(filepath), blockers, origins, set(), bundle_names, {}
    )

    assert filtered == {
        "<dep>:consumer.external",
        "<direct>:consumer.external",
        "<oracle-attr>:consumer||provider|value|external",
        "<oracle-name>:consumer||missing|external",
        "<cycle>:pkg",
    }
    assert set(filtered_origins) == filtered


def test_failure_attribution_builder_filters_bundle_internal_dep_and_origins(tmp_path):
    from core.hdd import HDDController

    pkg = tmp_path / "pkg"
    filepath = pkg / "__init__.py"
    _write(filepath, "def primary():\n    return helper()\n\ndef helper():\n    return 1\n")
    _write(tmp_path / "entry.py", "def handler(event, context):\n    return 'ok'\n")

    hdd = HDDController(str(tmp_path / "entry.py"), [str(pkg)], symbol_graph=None)
    hdd._find_unified_blocker_nodes = lambda *_args, **_kwargs: {
        ("pkg", "", "helper"),
        ("consumer", "", "external"),
    }

    blockers, origins = hdd._build_blockers_for_names(
        {("", "primary")},
        str(filepath),
        "",
        primary_name=("", "primary"),
        bundle_names={("", "primary"), ("", "helper")},
        return_origins=True,
    )

    assert blockers == {"<dep>:consumer.external"}
    assert origins == {"<dep>:consumer.external": {("pkg", "", "primary")}}


def test_scoped_defined_cache_distinguishes_class_members(tmp_path):
    from core.hdd import HDDController

    _write(
        tmp_path / "lib.py",
        """
class A:
    def foo(self):
        return 1

class B:
    def foo(self):
        return 2
""",
    )

    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(tmp_path / "lib.py")],
        symbol_graph=None,
    )
    filepath = str(tmp_path / "lib.py")
    assert hdd._scoped_name_defined_in_file_cached(filepath, "A", "foo")
    assert hdd._scoped_name_defined_in_file_cached(filepath, "B", "foo")
    assert not hdd._scoped_name_defined_in_file_cached(filepath, "", "foo")



def test_preslim_conservative_keeps_live_method_and_blocks_unrelated_methods(tmp_path):
    from core.rewriter import _PreSlimModuleRewriter

    _write(
        tmp_path / "lib.py",
        """
class Circle:
    def area(self):
        return helper()

class Square:
    label = "square"

    def area(self):
        return 0

def helper():
    return 1

value = Circle.area
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )
    info = graph.module_infos["lib"]
    tree = _PreSlimModuleRewriter(info, set(), graph, strategy="conservative").rewrite()
    classes = {node.name: node for node in tree.body if getattr(node, "name", None) in {"Circle", "Square"}}
    circle_area = next(stmt for stmt in classes["Circle"].body if getattr(stmt, "name", None) == "area")
    square_area = next(stmt for stmt in classes["Square"].body if getattr(stmt, "name", None) == "area")

    assert graph.is_live_symbol("lib", "area", "Circle")
    assert not graph.is_live_symbol("lib", "area", "Square")
    assert not (len(circle_area.body) == 1 and circle_area.body[0].__class__.__name__ == "Pass")
    assert not (len(square_area.body) == 1 and square_area.body[0].__class__.__name__ == "Pass")


def test_preslim_aggressive_does_not_keep_live_function_due_to_live_symbol(tmp_path):
    from core.rewriter import _PreSlimModuleRewriter

    _write(
        tmp_path / "lib.py",
        """
def live_func():
    return helper()

def helper():
    return 1

value = live_func
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )
    info = graph.module_infos["lib"]
    assert graph.is_live_symbol("lib", "live_func", "")

    aggressive_tree = _PreSlimModuleRewriter(info, set(), graph, strategy="aggressive").rewrite()
    live_func = next(node for node in aggressive_tree.body if getattr(node, "name", None) == "live_func")
    assert len(live_func.body) == 1
    assert live_func.body[0].__class__.__name__ == "Pass"


def test_preslim_covered_function_body_is_not_stubbed_in_any_strategy(tmp_path):
    from core.rewriter import _PreSlimModuleRewriter

    _write(
        tmp_path / "lib.py",
        """
def covered_func():
    return 1
""",
    )
    graph = LibrarySymbolGraph([str(tmp_path / "lib.py")], covered_lines_map={}, target_usage={})
    info = graph.module_infos["lib"]
    covered_line = next(
        stmt.lineno
        for stmt in info.tree.body
        if getattr(stmt, "name", None) == "covered_func"
    ) + 1
    for strategy in ("aggressive", "conservative"):
        tree = _PreSlimModuleRewriter(info, {covered_line}, graph, strategy=strategy).rewrite()
        covered_func = next(node for node in tree.body if getattr(node, "name", None) == "covered_func")
        assert not (len(covered_func.body) == 1 and covered_func.body[0].__class__.__name__ == "Pass")


def test_hdd_scoped_symbol_cache_keeps_scoped_refs_not_bare_names(tmp_path):
    from core.hdd import HDDController, _scoped_name

    _write(
        tmp_path / "lib.py",
        """
class A:
    def same(self):
        return 1

class B:
    def same(self):
        return 2

def same():
    return 3

value = A.same
""",
    )
    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(tmp_path / "lib.py")],
        symbol_graph=None,
    )
    info = hdd._scoped_symbols_in_file_cached(str(tmp_path / "lib.py"))

    assert _scoped_name("A", "same") in info["refs_by_symbol"][("", "value")]
    assert _scoped_name("", "same") not in info["refs_by_symbol"][("", "value")]
    assert "same" not in info["refs_by_symbol"][("", "value")]



def test_hdd_scoped_edge_alive_does_not_confuse_module_and_class_same_name(tmp_path):
    from core.hdd import HDDController

    _write(
        tmp_path / "lib.py",
        """
class A:
    def same(self):
        return 1

class B:
    def same(self):
        return 2

def same():
    return 3

value = A.same
""",
    )
    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(tmp_path / "lib.py")],
        symbol_graph=None,
    )
    hdd._package_roots = {"lib": str(tmp_path / "lib.py")}
    hdd._module_to_filepath = lambda module: str(tmp_path / "lib.py") if module == "lib" else None

    assert hdd._scoped_class_attr_edge_alive("lib", "A", "same", "lib", "", "value")
    assert not hdd._scoped_local_ref_edge_alive("lib", "", "same", "lib", "", "value")
    assert not hdd._scoped_class_attr_edge_alive("lib", "B", "same", "lib", "", "value")



def test_nested_class_member_full_scope_multi_hop_graph_and_hdd_chain(tmp_path):
    from core.hdd import HDDController

    _write(
        tmp_path / "lib.py",
        """
class Outer:
    class Inner:
        class Leaf:
            def run(self):
                return helper()

class Other:
    class Inner:
        class Leaf:
            def run(self):
                return 2

def helper():
    return 1

value = Outer.Inner.Leaf.run
""",
    )

    graph = LibrarySymbolGraph(
        [str(tmp_path / "lib.py")],
        covered_lines_map={},
        target_usage={"lib": {"value"}},
    )
    info = graph.module_infos["lib"]

    assert "Outer.Inner.Leaf" in info.class_members
    assert "Other.Inner.Leaf" in info.class_members
    assert info.class_members["Outer.Inner.Leaf"] >= {"run"}
    assert info.class_members["Other.Inner.Leaf"] >= {"run"}
    assert ("Outer.Inner.Leaf", "run") in info.scoped_symbol_refs[("", "value")]
    assert ("Other.Inner.Leaf", "run") not in info.scoped_symbol_refs[("", "value")]

    assert graph.is_live_symbol("lib", "run", "Outer.Inner.Leaf")
    assert not graph.is_live_symbol("lib", "run", "Other.Inner.Leaf")
    assert graph.is_live_symbol("lib", "helper", "")

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    provider_node = ("lib", "Outer.Inner.Leaf", "run")
    other_node = ("lib", "Other.Inner.Leaf", "run")
    value_node = ("lib", "", "value")
    assert value_node in dependents[provider_node]
    assert value_node not in dependents.get(other_node, set())
    assert edge_types[(provider_node, value_node)] >= {"class-attr"}

    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(tmp_path / "lib.py")],
        symbol_graph=graph,
            )
    hdd._package_roots = {"lib": str(tmp_path / "lib.py")}
    hdd._module_to_filepath = lambda module: str(tmp_path / "lib.py") if module == "lib" else None
    hdd._resolve_current_module_name = lambda path: "lib" if str(path) == str(tmp_path / "lib.py") else None
    try:
        filepath = str(tmp_path / "lib.py")
        scoped = hdd._scoped_symbols_in_file_cached(filepath)
        assert "Outer.Inner.Leaf" in scoped["defs_by_name"]["run"]
        assert "Other.Inner.Leaf" in scoped["defs_by_name"]["run"]
        assert ("Outer.Inner.Leaf", "run") in scoped["refs_by_symbol"][("", "value")]
        assert ("Other.Inner.Leaf", "run") not in scoped["refs_by_symbol"][("", "value")]

        blockers = hdd._build_blockers_for_names(
            {("Outer.Inner.Leaf", "run")},
            filepath,
            "AttributeError: type object 'Leaf' has no attribute 'run'",
            primary_name=("Outer.Inner.Leaf", "run"),
        )
        assert blockers == {"<dep>:lib.value"}

        cache_key = (filepath, "Outer.Inner.Leaf", "run")
        blocker = hdd._dep_blocker_id("lib", "run", scope="Outer.Inner.Leaf")
        hdd._cache_failure_entry(cache_key, {blocker}, filepath)
        assert hdd._blocker_wake_key(blocker) == "<dep>:lib:Outer.Inner.Leaf.run"
        hdd._wake_up_blocked("lib", "run", removed_scope="Other.Inner.Leaf", current_filepath=filepath)
        assert cache_key in hdd._failure_entries
        hdd._wake_up_blocked("lib", "run", removed_scope="Outer.Inner.Leaf", current_filepath=filepath)
        assert cache_key not in hdd._failure_entries
    finally:
        hdd.cleanup()

def test_import_submodule_binds_root_provider_but_tracks_full_module_attr(tmp_path):
    consumer = tmp_path / "consumer.py"
    _write(
        consumer,
        """
import os.path

y = os.path.join('/tmp', 'file')
""",
    )

    graph = LibrarySymbolGraph([str(consumer)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["consumer"]

    assert info.providers["os"].kind == "import_module"
    assert info.providers["os"].module_name == "os"
    assert info.alias_bindings[("", "os")].primary == "os"
    assert "os.path" in info.alias_bindings[("", "os")].imported
    assert info.symbols["y"].external_refs == {("os.path", "join")}

    dependents, edge_types, _nodes = build_unified_name_dependents(graph)
    assert ("consumer", "", "y") in dependents[("os.path", "", "join")]
    assert edge_types[(("os.path", "", "join"), ("consumer", "", "y"))] == {"module-attr"}


def test_import_root_module_tracks_submodule_attribute_chain(tmp_path):
    consumer = tmp_path / "consumer.py"
    _write(
        consumer,
        """
import os

p = os.path.join('a', 'b')
""",
    )

    graph = LibrarySymbolGraph([str(consumer)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["consumer"]

    assert info.providers["os"].kind == "import_module"
    assert info.providers["os"].module_name == "os"
    assert info.symbols["p"].external_refs == {("os.path", "join")}


def test_import_submodule_chain_uses_longest_available_module_prefix(tmp_path):
    consumer = tmp_path / "consumer.py"
    _write(
        consumer,
        """
import email.mime

msg = email.mime.text.MIMEText('hello')
""",
    )

    graph = LibrarySymbolGraph([str(consumer)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["consumer"]

    assert info.providers["email"].kind == "import_module"
    assert info.providers["email"].module_name == "email"
    assert "email.mime" in info.alias_bindings[("", "email")].imported
    assert info.symbols["msg"].external_refs == {("email.mime.text", "MIMEText")}


def test_relative_import_submodule_is_import_module_provider(tmp_path):
    pkg = tmp_path / "pkg"
    _write(pkg / "__init__.py", "")
    _write(pkg / "module_a.py", "def foo():\n    pass\n")
    _write(
        pkg / "module_b.py",
        """
from . import module_a
from .module_a import foo

x = module_a.foo()
y = foo()
""",
    )

    graph = LibrarySymbolGraph([str(pkg)], covered_lines_map={}, target_usage={})
    info = graph.module_infos["pkg.module_b"]

    assert info.providers["module_a"].kind == "import_module"
    assert info.providers["module_a"].module_name == "pkg.module_a"
    assert info.providers["foo"].kind == "import_symbol"
    assert info.providers["foo"].module_name == "pkg.module_a"
    assert graph.resolve_symbol("pkg.module_b", "module_a") == ("pkg.module_b", "module_a")
    assert graph.resolve_symbol("pkg.module_b", "foo") == ("pkg.module_a", "foo")
    assert info.symbols["x"].external_refs == {("pkg.module_a", "foo")}


def test_hdd_module_attr_cache_uses_chain_module_refs(tmp_path):
    from core.hdd import HDDController

    consumer = tmp_path / "consumer.py"
    _write(
        consumer,
        """
import os
import email.mime

p = os.path.join('a', 'b')
msg = email.mime.text.MIMEText('hello')
""",
    )
    graph = LibrarySymbolGraph([str(consumer)], covered_lines_map={}, target_usage={})
    hdd = HDDController(
        str(tmp_path / "entry.py"),
        [str(consumer)],
        symbol_graph=graph,
    )

    refs = hdd._scoped_module_attr_refs_in_file_cached(str(consumer))
    assert refs[("", "p")] == {("os.path", "join")}
    assert refs[("", "msg")] == {("email.mime.text", "MIMEText")}


def test_scoped_def_use_handles_deep_lambda_expression_without_recursion_error():
    from core.symbol_graph import _build_scoped_def_use

    expr = " + ".join(["s1"] * 1300)
    tree = ast.parse(
        f"""
resolvent_coeff_lambdas = {{
    (1, 0): [lambda s1: ({expr})]
}}
"""
    )

    def_names, _use_stmts, _refs_by_sid, symbol_refs = _build_scoped_def_use(tree)

    defined = {symbol for symbols in def_names.values() for symbol in symbols}
    assert ("", "resolvent_coeff_lambdas") in defined
    assert ("", "resolvent_coeff_lambdas") in symbol_refs
