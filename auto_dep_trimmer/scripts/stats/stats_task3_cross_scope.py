#!/usr/bin/env python3
"""
统计任务 3：跨作用域 def-use 关系

用法:
  cd auto_dep_trimmer
  python scripts/stats/stats_task3_cross_scope.py <库目录> [<库目录2> ...]

示例:
  python scripts/stats/stats_task3_cross_scope.py \\
      /path/to/site-packages/numpy \\
      /path/to/site-packages/pandas

参数:
  库目录: Python 包的根目录

输出:
  - 符号使用分布（同作用域 / 跨作用域同文件 / 未使用）
  - 跨作用域使用者位置分布（ClassDef / If / For / Try 等）
  - bundle 大小估算（平均、最大、>5条的个数）
  - 跨作用域典型案例（最多 15 条）
"""

from __future__ import annotations

import ast
import os
import sys
from collections import defaultdict
from typing import Dict, List, Set, Tuple

ScopePath = List[Tuple[str, str]]


def _names_defined_by_import(node: ast.AST) -> Set[str]:
    names = set()
    if isinstance(node, ast.Import):
        for a in node.names:
            names.add(a.asname or a.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
        for a in node.names:
            names.add(a.asname or a.name)
    return names


def _import_desc(node: ast.AST) -> str:
    if isinstance(node, ast.Import):
        names = ", ".join(a.name for a in node.names)
        return f"import {names}"
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        names = ", ".join(a.name for a in node.names)
        return f"from {'. ' * node.level}{module} import {names}"
    return ""


class ImportUseCollector(ast.NodeVisitor):
    """Collect all Load references to a set of names, with scope info."""

    def __init__(self, target_names: Set[str]):
        self.target_names = target_names
        self.uses: List[Dict] = []
        self._scope_stack: List[Tuple[str, str]] = []

    def _push_scope(self, node_type: str, field: str):
        self._scope_stack.append((node_type, field))

    def _pop_scope(self):
        self._scope_stack.pop()

    def _current_scope(self) -> ScopePath:
        return list(self._scope_stack)

    def _scope_type(self) -> str:
        if not self._scope_stack:
            return "top_level"
        node_type, field = self._scope_stack[-1]
        return f"{node_type}.{field}"

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id in self.target_names:
            self.uses.append({
                "name": node.id,
                "line": node.lineno,
                "scope": self._current_scope(),
                "scope_type": self._scope_type(),
            })
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name) and node.value.id in self.target_names:
            self.uses.append({
                "name": node.value.id,
                "line": node.lineno,
                "scope": self._current_scope(),
                "scope_type": self._scope_type(),
            })
        self.generic_visit(node)

    def _visit_compound(self, node: ast.AST, children: List[Tuple[str, list]]):
        node_type = type(node).__name__
        for field_name, stmt_list in children:
            self._push_scope(node_type, field_name)
            for stmt in stmt_list:
                self.visit(stmt)
            self._pop_scope()

    def visit_If(self, node):
        self.visit(node.test)
        self._visit_compound(node, [("body", node.body), ("orelse", node.orelse)])

    def visit_For(self, node):
        self.visit(node.target)
        self.visit(node.iter)
        self._visit_compound(node, [("body", node.body), ("orelse", node.orelse)])

    def visit_While(self, node):
        self.visit(node.test)
        self._visit_compound(node, [("body", node.body), ("orelse", node.orelse)])

    def visit_With(self, node):
        for item in node.items:
            self.visit(item)
        self._visit_compound(node, [("body", node.body)])

    def visit_Try(self, node):
        self._visit_compound(node, [
            ("body", node.body),
            ("orelse", node.orelse),
            ("finalbody", node.finalbody),
        ])
        for i, handler in enumerate(node.handlers):
            self._push_scope("ExceptHandler", f"handlers[{i}]")
            if handler.type:
                self.visit(handler.type)
            for stmt in handler.body:
                self.visit(stmt)
            self._pop_scope()

    def visit_ClassDef(self, node):
        for decorator in node.decorator_list:
            self.visit(decorator)
        for base in node.bases:
            self.visit(base)
        for keyword in node.keywords:
            self.visit(keyword.value)
        self._push_scope("ClassDef", "body")
        for stmt in node.body:
            self.visit(stmt)
        self._pop_scope()

    def visit_FunctionDef(self, node):
        for decorator in node.decorator_list:
            self.visit(decorator)
        if node.returns:
            self.visit(node.returns)
        for default in node.args.defaults:
            self.visit(default)
        for default in node.args.kw_defaults:
            if default:
                self.visit(default)

    def visit_AsyncFunctionDef(self, node):
        for decorator in node.decorator_list:
            self.visit(decorator)
        if node.returns:
            self.visit(node.returns)


def analyze_file(filepath: str, rel_path: str):
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()
        tree = ast.parse(source, filename=filepath)
    except Exception:
        return []

    results = []
    for idx, stmt in enumerate(tree.body):
        if not isinstance(stmt, (ast.Import, ast.ImportFrom)):
            continue
        defined_names = _names_defined_by_import(stmt)
        if not defined_names:
            continue

        collector = ImportUseCollector(defined_names)
        for other_idx, other_stmt in enumerate(tree.body):
            if other_idx == idx:
                continue
            collector.visit(other_stmt)

        uses = collector.uses
        same_scope_count = sum(1 for u in uses if not u["scope"])
        cross_scope_uses = [u for u in uses if u["scope"]]

        bundle_size = 1 + len(set(u["line"] for u in uses))

        results.append({
            "rel_path": rel_path,
            "import_line": stmt.lineno,
            "import_desc": _import_desc(stmt),
            "defined_names": defined_names,
            "total_uses": len(uses),
            "same_scope_uses": same_scope_count,
            "cross_scope_uses": cross_scope_uses,
            "bundle_size": bundle_size,
        })

    return results


def analyze_library(lib_path: str, lib_name: str):
    all_results = []
    for root, _dirs, files in os.walk(lib_path):
        skip = False
        for part in root.split(os.sep):
            if part in ("tests", "testing", "test", "__pycache__"):
                skip = True
                break
        if skip:
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            fpath = os.path.join(root, fn)
            rel = os.path.relpath(fpath, os.path.dirname(lib_path))
            results = analyze_file(fpath, rel)
            all_results.extend(results)
    return {"lib_name": lib_name, "results": all_results}


def print_library_report(stats: dict):
    results = stats["results"]
    lib_name = stats["lib_name"]

    total_symbols = sum(len(r["defined_names"]) for r in results)

    only_same_scope = 0
    has_cross_scope = 0
    unused = 0
    all_cross_scope_details = []
    bundle_sizes = []

    for r in results:
        cross = r["cross_scope_uses"]
        same = r["same_scope_uses"]
        total = r["total_uses"]

        if total == 0:
            unused += len(r["defined_names"])
        elif len(cross) > 0:
            has_cross_scope += len(r["defined_names"])
            all_cross_scope_details.append(r)
        else:
            only_same_scope += len(r["defined_names"])

        bundle_sizes.append(r["bundle_size"])

    use_type_dist = defaultdict(int)
    for r in all_cross_scope_details:
        for use in r["cross_scope_uses"]:
            scope = use["scope"]
            if scope:
                last_node, _ = scope[-1]
                use_type_dist[last_node] += 1

    print(f"\n{'='*70}")
    print(f"  库: {lib_name}")
    print(f"{'='*70}")
    print(f"\n  顶层 import 语句数: {len(results)}")
    print(f"  定义的符号总数: {total_symbols}")
    print(f"\n  符号使用分布:")
    print(f"    仅同作用域使用:        {only_same_scope} 个符号")
    print(f"    跨作用域（同文件）:    {has_cross_scope} 个符号")
    print(f"    完全未使用:            {unused} 个符号")

    if use_type_dist:
        print(f"\n  跨作用域使用者位置分布:")
        for ut, count in sorted(use_type_dist.items(), key=lambda x: -x[1]):
            print(f"    {ut}: {count} 处引用")

    if bundle_sizes:
        avg_bundle = sum(bundle_sizes) / len(bundle_sizes)
        max_bundle = max(bundle_sizes)
        large_bundles = sum(1 for b in bundle_sizes if b > 5)
        print(f"\n  跨作用域 bundle 大小估算:")
        print(f"    平均 bundle 大小: {avg_bundle:.1f} 条语句")
        print(f"    最大 bundle 大小: {max_bundle} 条语句")
        print(f"    其中 bundle > 5 条语句的: {large_bundles} 个 import")

    if all_cross_scope_details:
        sorted_details = sorted(all_cross_scope_details, key=lambda r: len(r["cross_scope_uses"]), reverse=True)
        print(f"\n  跨作用域典型案例 (最多 15 条):")
        for r in sorted_details[:15]:
            print(f"    {r['rel_path']}:{r['import_line']}: {r['import_desc']}")
            for use in r["cross_scope_uses"][:3]:
                scope_desc = " -> ".join(f"{n}.{f}" for n, f in use["scope"])
                print(f"      -> 使用者: {scope_desc} (行 {use['line']}, 名称={use['name']})")
            if len(r["cross_scope_uses"]) > 3:
                print(f"      ... 还有 {len(r['cross_scope_uses']) - 3} 处引用")
            print(f"      bundle 大小: {r['bundle_size']}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python stats_task3_cross_scope.py <target_dir> [<target_dir2> ...]")
        sys.exit(1)

    from datetime import datetime

    # Redirect stdout to both console and file
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"task3_cross_scope_{timestamp}.log")

    class Tee:
        def __init__(self, *streams):
            self.streams = streams
        def write(self, data):
            for s in self.streams:
                s.write(data)
        def flush(self):
            for s in self.streams:
                s.flush()

    log_f = open(log_file, "w", encoding="utf-8")
    old_stdout = sys.stdout
    sys.stdout = Tee(old_stdout, log_f)

    print(f"=== 统计任务 3: 跨作用域 def-use 关系 ===")
    print(f"时间: {timestamp}")
    print(f"目标: {' '.join(sys.argv[1:])}")
    print(f"输出文件: {log_file}")

    all_stats = []
    for target in sys.argv[1:]:
        target = os.path.abspath(target)
        if not os.path.isdir(target):
            continue
        lib_name = os.path.basename(target)
        stats = analyze_library(target, lib_name)
        print_library_report(stats)
        all_stats.append(stats)

    if len(all_stats) > 1:
        total_all_symbols = 0
        total_all_same = 0
        total_all_cross = 0
        total_all_unused = 0

        print(f"\n{'='*70}")
        print("  汇总")
        print(f"{'='*70}")
        print(f"  {'库名':<20} {'符号总数':>8} {'同作用域':>8} {'跨作用域':>8} {'未使用':>8} {'跨作用域占比':>10}")
        print(f"  {'-'*70}")
        for s in all_stats:
            r = s["results"]
            total_symbols = sum(len(x["defined_names"]) for x in r)
            unused = sum(len(x["defined_names"]) for x in r if x["total_uses"] == 0)
            cross = sum(len(x["defined_names"]) for x in r if len(x["cross_scope_uses"]) > 0)
            same = total_symbols - unused - cross
            pct = f"{cross/total_symbols*100:.1f}%" if total_symbols else "N/A"
            print(f"  {s['lib_name']:<20} {total_symbols:>8} {same:>8} {cross:>8} {unused:>8} {pct:>10}")
            total_all_symbols += total_symbols
            total_all_same += same
            total_all_cross += cross
            total_all_unused += unused

        print(f"  {'-'*70}")
        total_pct = f"{total_all_cross/total_all_symbols*100:.1f}%" if total_all_symbols else "N/A"
        print(f"  {'合计':<20} {total_all_symbols:>8} {total_all_same:>8} {total_all_cross:>8} {total_all_unused:>8} {total_pct:>10}")

    print(f"\n=== 统计 3 完成 ===")
    print(f"结果已保存到: {log_file}")

    sys.stdout = old_stdout
    log_f.close()


if __name__ == "__main__":
    main()
