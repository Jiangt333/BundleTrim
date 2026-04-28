#!/usr/bin/env python3
"""
统计任务 1：模块顶层嵌套 import 的深度和模式

用法:
  cd auto_dep_trimmer
  python scripts/stats/stats_task1_nested_imports.py <库目录> [<库目录2> ...]

示例:
  # 分析单个库
  python scripts/stats/stats_task1_nested_imports.py /path/to/site-packages/numpy

  # 分析多个库
  python scripts/stats/stats_task1_nested_imports.py \\
      /path/to/site-packages/numpy \\
      /path/to/site-packages/pandas

  # 分析 lambda 项目（自动识别子目录中的库）
  python scripts/stats/stats_task1_nested_imports.py ../auto_dep_trimmer_benchmark/pandas_20260410

参数:
  库目录: Python 包的根目录（包含 __init__.py 的目录），或包含 lambda.py 的项目目录

输出:
  - 复合语句类型 × 嵌套深度的交叉表
  - 每个库的总 import 数 + 嵌套 import 占比
  - 深度 ≥3 的路径明细
"""

from __future__ import annotations

import ast
import os
import sys
from collections import defaultdict
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# 复合语句类型名称
# ---------------------------------------------------------------------------
BLOCK_NAMES = {
    "top_level": "顶层直接 import",
    "If.body": "If.body",
    "If.orelse": "If.orelse",
    "For.body": "For.body",
    "For.orelse": "For.orelse",
    "While.body": "While.body",
    "While.orelse": "While.orelse",
    "With.body": "With.body",
    "Try.body": "Try.body",
    "Try.handlers": "Try.handlers[i].body",
    "Try.orelse": "Try.orelse",
    "Try.finalbody": "Try.finalbody",
    "ClassDef.body": "ClassDef.body",
}


def _block_key(node: ast.AST, field: str) -> str:
    """Return human-readable block key like 'If.body'."""
    kind = type(node).__name__
    if isinstance(node, ast.Try) and field == "handlers":
        return "Try.handlers"
    return f"{kind}.{field}"


# ---------------------------------------------------------------------------
# 深度优先遍历，收集所有 import 及其路径
# ---------------------------------------------------------------------------

def _collect_imports_in_tree(
    tree: ast.Module,
) -> List[Tuple[int, str, str, ast.AST]]:
    """
    Returns list of (depth, block_key, path_str, import_node).
    depth=1 means directly in tree.body.
    """
    results: List[Tuple[int, str, str, ast.AST]] = []

    def _visit_stmt_list(
        stmt_list: list, depth: int, parent_node: ast.AST | None,
        field_name: str, path_parts: list,
    ):
        for idx, stmt in enumerate(stmt_list):
            current_path = path_parts + [f"[{idx}]"]
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                bk = _block_key(parent_node, field_name) if parent_node else "top_level"
                path_str = " → ".join(current_path)
                results.append((depth, bk, path_str, stmt))
            # Recurse into compound blocks
            _recurse_into(stmt, depth + 1, current_path)

    def _recurse_into(node: ast.AST, depth: int, path_parts: list):
        if isinstance(node, ast.If):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["If.body"])
            _visit_stmt_list(node.orelse, depth, node, "orelse", path_parts + ["If.orelse"])
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["For.body"])
            _visit_stmt_list(node.orelse, depth, node, "orelse", path_parts + ["For.orelse"])
        elif isinstance(node, ast.While):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["While.body"])
            _visit_stmt_list(node.orelse, depth, node, "orelse", path_parts + ["While.orelse"])
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["With.body"])
        elif isinstance(node, ast.Try):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["Try.body"])
            _visit_stmt_list(node.orelse, depth, node, "orelse", path_parts + ["Try.orelse"])
            _visit_stmt_list(node.finalbody, depth, node, "finalbody", path_parts + ["Try.finalbody"])
            for hi, handler in enumerate(node.handlers):
                _visit_stmt_list(handler.body, depth, node, "handlers", path_parts + [f"Try.handlers[{hi}]"])
        elif hasattr(ast, "TryStar") and isinstance(node, ast.TryStar):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["TryStar.body"])
            _visit_stmt_list(node.orelse, depth, node, "orelse", path_parts + ["TryStar.orelse"])
            _visit_stmt_list(node.finalbody, depth, node, "finalbody", path_parts + ["TryStar.finalbody"])
            for hi, handler in enumerate(node.handlers):
                _visit_stmt_list(handler.body, depth, node, "handlers", path_parts + [f"TryStar.handlers[{hi}]"])
        elif isinstance(node, ast.ClassDef):
            _visit_stmt_list(node.body, depth, node, "body", path_parts + ["ClassDef.body"])
        # FunctionDef / AsyncFunctionDef -> NOT recursed

    _visit_stmt_list(tree.body, 1, None, "top_level", ["tree.body"])
    return results


def _import_desc(node: ast.AST) -> str:
    if isinstance(node, ast.Import):
        names = ", ".join(a.name for a in node.names)
        return f"import {names}"
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        names = ", ".join(a.name for a in node.names)
        return f"from {'. ' * node.level}{module} import {names}"
    return ""


# ---------------------------------------------------------------------------
# Per-file analysis
# ---------------------------------------------------------------------------

def analyze_file(filepath: str, rel_path: str):
    """Analyze one .py file. Returns list of (depth, block_key, path_str, import_desc, rel_path)."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()
        tree = ast.parse(source, filename=filepath)
    except Exception:
        return []
    results = []
    for depth, bk, path_str, node in _collect_imports_in_tree(tree):
        results.append((depth, bk, path_str, _import_desc(node), rel_path))
    return results


# ---------------------------------------------------------------------------
# Library-level stats
# ---------------------------------------------------------------------------

def analyze_library(lib_path: str, lib_name: str):
    """Walk all .py files under lib_path, collect nested import stats."""
    all_rows: List[Tuple[int, str, str, str, str]] = []

    for root, _dirs, files in os.walk(lib_path):
        # Skip test directories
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
            rows = analyze_file(fpath, rel)
            all_rows.extend(rows)

    total_imports = len(all_rows)
    top_level_count = sum(1 for d, *_ in all_rows if d == 1)
    nested_count = total_imports - top_level_count

    # block_key x depth cross table
    cross: Dict[str, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for depth, bk, *_ in all_rows:
        depth_bin = depth if depth <= 3 else 4
        cross[bk][depth_bin] += 1

    # depth distribution
    depth_dist: Dict[int, int] = defaultdict(int)
    for depth, *_ in all_rows:
        depth_bin = depth if depth <= 3 else 4
        depth_dist[depth_bin] += 1

    # deep paths (depth >= 3)
    deep_paths = [
        (depth, bk, path_str, desc, rel_path)
        for depth, bk, path_str, desc, rel_path in all_rows
        if depth >= 3
    ]

    return {
        "lib_name": lib_name,
        "total_imports": total_imports,
        "top_level_count": top_level_count,
        "nested_count": nested_count,
        "nested_pct": (nested_count / total_imports * 100) if total_imports else 0,
        "cross": dict(cross),
        "depth_dist": dict(depth_dist),
        "deep_paths": deep_paths,
    }


def print_library_report(stats: dict):
    print(f"\n{'='*70}")
    print(f"  库: {stats['lib_name']}")
    print(f"{'='*70}")
    print(f"  总 import 数:       {stats['total_imports']}")
    print(f"  顶层直接 import:    {stats['top_level_count']}")
    print(f"  嵌套 import:        {stats['nested_count']} ({stats['nested_pct']:.1f}%)")
    print()

    # Cross table
    print("  --- 复合语句类型 x 嵌套深度 交叉表 ---")
    print(f"  {'类型':<25} {'depth=1':>8} {'depth=2':>8} {'depth=3':>8} {'depth>=4':>8} {'合计':>8}")
    print(f"  {'-'*65}")

    all_keys = set(stats["cross"].keys())
    ordered_keys = ["top_level"]
    for k in sorted(all_keys):
        if k != "top_level":
            ordered_keys.append(k)

    for bk in ordered_keys:
        label = BLOCK_NAMES.get(bk, bk)
        row = stats["cross"].get(bk, {})
        d1 = row.get(1, 0)
        d2 = row.get(2, 0)
        d3 = row.get(3, 0)
        d4 = row.get(4, 0)
        total = d1 + d2 + d3 + d4
        if total > 0:
            print(f"  {label:<25} {d1:>8} {d2:>8} {d3:>8} {d4:>8} {total:>8}")

    dd = stats["depth_dist"]
    print(f"  {'-'*65}")
    print(f"  {'合计':<25} {dd.get(1,0):>8} {dd.get(2,0):>8} {dd.get(3,0):>8} {dd.get(4,0):>8} {sum(dd.values()):>8}")

    # Deep paths
    deep = stats["deep_paths"]
    if deep:
        print(f"\n  --- 深度 >= 3 的路径明细 (共 {len(deep)} 条，展示前 30 条) ---")
        for depth, bk, path_str, desc, rel_path in deep[:30]:
            print(f"  文件: {rel_path}")
            print(f"    深度={depth}  类型={bk}")
            print(f"    路径: {path_str}")
            print(f"    {desc}")
            print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def find_library_dirs(target_dir: str) -> List[Tuple[str, str]]:
    """Find library directories under target_dir that look like Python packages."""
    results = []
    for entry in sorted(os.listdir(target_dir)):
        full = os.path.join(target_dir, entry)
        if not os.path.isdir(full):
            continue
        has_py = False
        for root, _, files in os.walk(full):
            for f in files:
                if f.endswith(".py"):
                    has_py = True
                    break
            if has_py:
                break
        if has_py:
            results.append((full, entry))
    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python stats_task1_nested_imports.py <target_dir> [<target_dir2> ...]")
        print("  target_dir: library root dir or lambda project dir with library subdirs")
        sys.exit(1)

    import io
    from datetime import datetime

    # Redirect stdout to both console and file
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"task1_nested_imports_{timestamp}.log")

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

    print(f"=== 统计任务 1: 嵌套 import 深度 ===")
    print(f"时间: {timestamp}")
    print(f"目标: {' '.join(sys.argv[1:])}")
    print(f"输出文件: {log_file}")

    all_stats = []

    for target in sys.argv[1:]:
        target = os.path.abspath(target)
        if not os.path.isdir(target):
            print(f"Warning: {target} is not a directory, skipping.")
            continue

        if os.path.exists(os.path.join(target, "lambda.py")):
            lib_dirs = find_library_dirs(target)
            if not lib_dirs:
                print(f"Warning: No library dirs found in {target}")
                continue
            for lib_path, lib_name in lib_dirs:
                stats = analyze_library(lib_path, lib_name)
                print_library_report(stats)
                all_stats.append(stats)
        else:
            lib_name = os.path.basename(target)
            stats = analyze_library(target, lib_name)
            print_library_report(stats)
            all_stats.append(stats)

    # Summary across libraries
    if len(all_stats) > 1:
        print(f"\n{'='*70}")
        print("  汇总")
        print(f"{'='*70}")
        total_all = sum(s["total_imports"] for s in all_stats)
        total_nested = sum(s["nested_count"] for s in all_stats)
        total_top = sum(s["top_level_count"] for s in all_stats)
        print(f"  总 import 数:       {total_all}")
        print(f"  顶层直接 import:    {total_top} ({total_top/total_all*100:.1f}%)" if total_all else f"  顶层直接 import:    0")
        if total_all:
            print(f"  嵌套 import:        {total_nested} ({total_nested/total_all*100:.1f}%)")
        print()
        print(f"  {'库名':<30} {'总数':>6} {'顶层':>6} {'嵌套':>6} {'嵌套占比':>8} {'depth>=3':>8}")
        print(f"  {'-'*70}")
        for s in all_stats:
            deep_count = len(s["deep_paths"])
            print(f"  {s['lib_name']:<30} {s['total_imports']:>6} {s['top_level_count']:>6} {s['nested_count']:>6} {s['nested_pct']:>7.1f}% {deep_count:>8}")

    print(f"\n=== 统计 1 完成 ===")
    print(f"结果已保存到: {log_file}")

    sys.stdout = old_stdout
    log_f.close()


if __name__ == "__main__":
    main()
