#!/usr/bin/env python3
"""Export the unified local-name blocker dependency graph for libraries.

This is read-only with respect to the input library directory.  It builds the
same dependency -> dependent graph HDD uses for blocker attribution.
"""
import argparse
import ast
import json
import os
import sys
from datetime import datetime

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.hdd import build_unified_name_dependents
from core.symbol_graph import LibrarySymbolGraph


def _node_id(node):
    return f"{node[0]}.{node[1]}"


def _default_output(first_library):
    base = os.path.basename(first_library.rstrip(os.sep))
    if base.endswith(".py"):
        base = os.path.splitext(base)[0]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = os.path.join(_ROOT, "log")
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, f"name_dep_graph_{base}_{stamp}.json")


def _resolve_import_target(stmt, current_module, filepath):
    if stmt.level == 0:
        return stmt.module
    if not current_module:
        return None
    parts = current_module.split(".")
    if stmt.level > len(parts):
        return None
    base = ".".join(parts[:len(parts) - stmt.level])
    if stmt.module:
        return f"{base}.{stmt.module}" if base else stmt.module
    return base


def _build_cross_imports(graph):
    """Mirror HDDController._build_cross_imports without mutating inputs."""
    cross_imports = {}
    total_edges = 0
    for filepath, importer_mod in graph.path_to_module.items():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=filepath)
        except Exception:
            continue
        for stmt in ast.walk(tree):
            if not isinstance(stmt, (ast.Import, ast.ImportFrom)):
                continue
            for alias in stmt.names:
                if isinstance(stmt, ast.Import):
                    target_mod = alias.name.split(".")[0]
                    source_name = alias.name.split(".")[0]
                    local_name = alias.asname or source_name
                else:
                    target_mod = _resolve_import_target(stmt, importer_mod, filepath)
                    source_name = alias.name
                    local_name = alias.asname or source_name
                if target_mod and target_mod != importer_mod:
                    cross_imports.setdefault(target_mod, {}).setdefault(
                        importer_mod, {}
                    ).setdefault(source_name, set()).add(local_name)
                    total_edges += 1
    return cross_imports, total_edges


def main():
    parser = argparse.ArgumentParser(
        description="Export unified local-name blocker dependency graph as JSON."
    )
    parser.add_argument(
        "libraries",
        nargs="+",
        help="Library package/file paths to analyze, e.g. /path/to/pandas",
    )
    parser.add_argument("-o", "--output", help="Output JSON path")
    parser.add_argument(
        "--probe",
        action="append",
        default=[],
        help="Print dependents for a node like pandas.core.api.NaT; repeatable.",
    )
    args = parser.parse_args()

    library_paths = [os.path.abspath(p) for p in args.libraries]
    graph = LibrarySymbolGraph(library_paths, covered_lines_map={}, target_usage={})
    cross_imports, cross_import_edge_count = _build_cross_imports(graph)
    dependents, edge_types, nodes = build_unified_name_dependents(graph, cross_imports)

    edges = []
    for dependency, deps in sorted(dependents.items(), key=lambda item: _node_id(item[0])):
        for dependent in sorted(deps, key=_node_id):
            types = sorted(edge_types.get((dependency, dependent), []))
            edges.append(
                {
                    "dependency": {"module": dependency[0], "name": dependency[1], "id": _node_id(dependency)},
                    "dependent": {"module": dependent[0], "name": dependent[1], "id": _node_id(dependent)},
                    "types": types,
                }
            )

    data = {
        "library_paths": library_paths,
        "module_count": len(graph.module_infos),
        "cross_import_target_count": len(cross_imports),
        "cross_import_edge_count": cross_import_edge_count,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": [
            {"module": mod, "name": name, "id": _node_id((mod, name))}
            for mod, name in sorted(nodes, key=_node_id)
        ],
        "edges": edges,
    }

    output = os.path.abspath(args.output or _default_output(library_paths[0]))
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Wrote {output}")
    print(
        f"modules={data['module_count']} "
        f"cross_import_targets={data['cross_import_target_count']} "
        f"cross_import_edges={data['cross_import_edge_count']} "
        f"nodes={data['node_count']} edges={data['edge_count']}"
    )
    for probe in args.probe:
        if "." not in probe:
            print(f"probe {probe}: invalid, expected module.name")
            continue
        mod, name = probe.rsplit(".", 1)
        deps = sorted(dependents.get((mod, name), set()), key=_node_id)
        print(f"probe {probe}: {len(deps)} dependents")
        for dep in deps[:50]:
            types = sorted(edge_types.get(((mod, name), dep), []))
            print(f"  -> {_node_id(dep)} [{','.join(types)}]")
        if len(deps) > 50:
            print(f"  ... +{len(deps) - 50} more")


if __name__ == "__main__":
    main()
