#!/usr/bin/env python3
"""
统计任务 2：模块级函数调用是否触发 import 链

用法:
  cd auto_dep_trimmer
  python scripts/stats/stats_task2_modlevel_calls.py <库目录> [<库目录2> ...]

示例:
  # 基本用法（全库视角）
  python scripts/stats/stats_task2_modlevel_calls.py \\
      /path/to/site-packages/numpy \\
      /path/to/site-packages/pandas

  # 含 Handler 视角（需要 coverage.json）
  python scripts/stats/stats_task2_modlevel_calls.py \\
      /path/to/site-packages/pandas \\
      --with-coverage ../auto_dep_trimmer_benchmark/pandas_20260410/coverage.json

参数:
  库目录: Python 包的根目录
  --with-coverage: 可选，coverage.json 路径，用于过滤 Handler 执行路径上的调用

输出:
  - 全库视角：模块级函数调用总数 + 函数体内有 import 的数量
  - Handler 视角（可选）：仅 Handler 执行路径上的调用统计
  - 详情列表（函数体内有 import 的调用 + 所有调用概览）
"""

from __future__ import annotations

import ast
import os
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple


def _get_call_name(node: ast.Call) -> Optional[str]:
    """Extract simple function name from a Call node, e.g. 'foo' from foo()."""
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _collect_module_level_calls(tree: ast.Module) -> List[Tuple[str, int]]:
    """Find function calls at tree.body level. Returns [(func_name, line_no)]."""
    calls = []
    for stmt in tree.body:
        # Direct expression statement with a call: foo()
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            name = _get_call_name(stmt.value)
            if name:
                calls.append((name, stmt.lineno))
        # Assignment with a call on RHS: x = foo()
        elif isinstance(stmt, ast.Assign):
            if isinstance(stmt.value, ast.Call):
                name = _get_call_name(stmt.value)
                if name:
                    calls.append((name, stmt.lineno))
    return calls


def _find_function_body_imports(tree: ast.Module, func_name: str) -> List[str]:
    """Find import statements inside a function definition."""
    imports = []
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name == func_name:
            for node in ast.walk(stmt):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports.append(_import_desc(node))
            break
    return imports


def _import_desc(node: ast.AST) -> str:
    if isinstance(node, ast.Import):
        names = ", ".join(a.name for a in node.names)
        return f"import {names}"
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        names = ", ".join(a.name for a in node.names)
        return f"from {'. ' * node.level}{module} import {names}"
    return ""


def _get_function_line_range(tree: ast.Module, func_name: str) -> Optional[Tuple[int, int]]:
    """Get the line range of a top-level function definition."""
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name == func_name:
            end_lineno = getattr(stmt, "end_lineno", None) or stmt.lineno
            return (stmt.lineno, end_lineno)
    return None


def analyze_file(filepath: str, rel_path: str):
    """Analyze one .py file."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()
        tree = ast.parse(source, filename=filepath)
    except Exception:
        return []

    calls = _collect_module_level_calls(tree)
    results = []
    for func_name, line_no in calls:
        body_imports = _find_function_body_imports(tree, func_name)
        line_range = _get_function_line_range(tree, func_name)
        results.append({
            "func_name": func_name,
            "call_line": line_no,
            "func_line_range": line_range,
            "has_imports": len(body_imports) > 0,
            "imports": body_imports,
            "rel_path": rel_path,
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
    return {
        "lib_name": lib_name,
        "results": all_results,
        "total_calls": len(all_results),
        "calls_with_imports": sum(1 for r in all_results if r["has_imports"]),
    }


def filter_by_coverage(results: list, covered_files: Dict[str, Set[int]]):
    """Filter results to only include calls where the function body was covered."""
    filtered = []
    for r in results:
        if not r["func_line_range"]:
            continue
        filepath = None
        for cf in covered_files:
            if cf.endswith(r["rel_path"]):
                filepath = cf
                break
        if not filepath:
            continue
        covered_lines = covered_files[filepath]
        start, end = r["func_line_range"]
        if covered_lines.intersection(range(start, end + 1)):
            filtered.append(r)
    return filtered


def print_library_report(stats: dict, handler_results: Optional[list] = None):
    print(f"\n{'='*70}")
    print(f"  库: {stats['lib_name']}")
    print(f"{'='*70}")

    # Full library view
    print(f"\n  === 全库视角 ===")
    print(f"  模块级函数调用总数: {stats['total_calls']}")
    print(f"  其中函数体内有 import 的: {stats['calls_with_imports']}")

    if stats['calls_with_imports'] > 0:
        print(f"\n  详情（函数体内有 import 的调用）:")
        for r in stats["results"]:
            if r["has_imports"]:
                print(f"    {r['rel_path']}: {r['func_name']}() (调用行 {r['call_line']})")
                for imp in r["imports"]:
                    print(f"      -> {imp}")
                print()

    # Handler view
    if handler_results is not None:
        total_handler = len(handler_results)
        handler_with_imports = sum(1 for r in handler_results if r["has_imports"])
        print(f"\n  === Handler 视角 ===")
        print(f"  Handler 执行路径上的模块级调用: {total_handler}")
        print(f"  其中函数体内有 import 的: {handler_with_imports}")
        if handler_with_imports > 0:
            print(f"\n  详情:")
            for r in handler_results:
                if r["has_imports"]:
                    print(f"    {r['rel_path']}: {r['func_name']}() (调用行 {r['call_line']})")
                    for imp in r["imports"]:
                        print(f"      -> {imp}")
                    print()

    # Show all calls summary
    print(f"\n  所有模块级调用:")
    for r in stats["results"]:
        marker = " [有import]" if r["has_imports"] else ""
        print(f"    {r['rel_path']}:{r['call_line']}: {r['func_name']}(){marker}")


def find_library_dirs(target_dir: str) -> List[Tuple[str, str]]:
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
        print("Usage: python stats_task2_modlevel_calls.py <target_dir> [--with-coverage coverage.json]")
        sys.exit(1)

    import io
    from datetime import datetime

    # Redirect stdout to both console and file
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"task2_modlevel_calls_{timestamp}.log")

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

    coverage_file = None
    targets = []
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--with-coverage" and i + 1 < len(args):
            coverage_file = args[i + 1]
            i += 2
        else:
            targets.append(args[i])
            i += 1

    print(f"=== 统计任务 2: 模块级函数调用触发 import 链 ===")
    print(f"时间: {timestamp}")
    print(f"目标: {' '.join(targets)}")
    print(f"输出文件: {log_file}")

    # Load coverage data if available
    covered_files: Dict[str, Set[int]] = {}
    if coverage_file and os.path.exists(coverage_file):
        import json
        with open(coverage_file) as f:
            cov_data = json.load(f)
        for fpath, info in cov_data.items():
            if isinstance(info, dict) and "covered_lines" in info:
                covered_files[fpath] = set(info["covered_lines"])
            elif isinstance(info, list):
                covered_files[fpath] = set(info)

    all_stats = []

    for target in targets:
        target = os.path.abspath(target)
        if not os.path.isdir(target):
            continue

        if os.path.exists(os.path.join(target, "lambda.py")):
            lib_dirs = find_library_dirs(target)
            for lib_path, lib_name in lib_dirs:
                stats = analyze_library(lib_path, lib_name)
                all_stats.append(stats)
                if covered_files:
                    handler_r = filter_by_coverage(stats["results"], covered_files)
                    print_library_report(stats, handler_r)
                else:
                    print_library_report(stats)
        else:
            lib_name = os.path.basename(target)
            stats = analyze_library(target, lib_name)
            all_stats.append(stats)
            if covered_files:
                handler_r = filter_by_coverage(stats["results"], covered_files)
                print_library_report(stats, handler_r)
            else:
                print_library_report(stats)

    # Summary
    if len(all_stats) > 1:
        print(f"\n{'='*70}")
        print("  汇总")
        print(f"{'='*70}")
        total_calls = sum(s["total_calls"] for s in all_stats)
        total_with_imports = sum(s["calls_with_imports"] for s in all_stats)
        print(f"  模块级函数调用总数:         {total_calls}")
        print(f"  其中函数体有 import 的:     {total_with_imports}")
        if total_calls:
            print(f"  占比:                       {total_with_imports/total_calls*100:.1f}%")
        print()
        print(f"  {'库名':<30} {'调用总数':>8} {'有import':>8} {'占比':>8}")
        print(f"  {'-'*60}")
        for s in all_stats:
            pct = f"{s['calls_with_imports']/s['total_calls']*100:.1f}%" if s['total_calls'] else "N/A"
            print(f"  {s['lib_name']:<30} {s['total_calls']:>8} {s['calls_with_imports']:>8} {pct:>8}")

    print(f"\n=== 统计 2 完成 ===")
    print(f"结果已保存到: {log_file}")

    sys.stdout = old_stdout
    log_f.close()


if __name__ == "__main__":
    main()
