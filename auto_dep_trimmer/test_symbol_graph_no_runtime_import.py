import ast

from core.symbol_graph import (
    AliasBinding,
    _module_name_available,
    collect_direct_module_attr_refs,
)


def test_module_name_available_is_purely_static():
    assert _module_name_available("pkg.sub", known_modules={"pkg.sub"}) is True
    assert _module_name_available("pkg.sub", imported_modules={"pkg.sub"}) is True
    assert _module_name_available("pkg.sub", known_modules={"pkg.other"}, imported_modules={"pkg"}) is False


def test_collect_direct_module_attr_refs_avoids_runtime_module_probe():
    node = ast.parse("import pkg as p\np.x.y.attr\n")
    refs = collect_direct_module_attr_refs(
        node,
        alias_bindings={
            ("", "p"): AliasBinding(
                primary="pkg",
                imported={"pkg", "pkg.x", "pkg.x.y"},
            ),
        },
        known_modules={"pkg", "pkg.x", "pkg.x.y"},
    )
    assert ("pkg.x.y", "attr") in refs
