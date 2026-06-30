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
    assert info.symbols["x"].refs == {"C"}
    assert info.symbols["y"].refs == {"x"}
    assert "deco" in info.symbols["decorated"].refs
    assert "print" in info.symbols["decorated"].refs
    assert "y" in info.symbols["decorated"].refs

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
    assert info.symbols["compute"].refs == {"functools"}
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
