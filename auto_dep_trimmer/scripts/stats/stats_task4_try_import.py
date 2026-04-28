#!/usr/bin/env python3
"""
统计任务 4：try/except 包裹 import 的情况（oracle 假通过风险）

用法:
  cd auto_dep_trimmer
  python scripts/stats/stats_task4_try_import.py <库目录> [<库目录2> ...]

示例:
  python scripts/stats/stats_task4_try_import.py \\
      /path/to/site-packages/numpy \\
      /path/to/site-packages/pandas

参数:
  库目录: Python 包的根目录

输出:
  - 被 try 直接包裹的 import 总数
  - 其中 except 捕获 ImportError 的数量
  - 有/无 fallback import 的分类
  - 每条的详情（文件、行号、import 内容、except 处理方式）
"""

from __future__ import annotations

import ast
import os
import sys
from typing import Dict, List


def _import_desc(node: ast.AST) -> str:
    if isinstance(node, ast.Import):
        names = ", ".join(a.name for a in node.names)
        return f"import {names}"
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        names = ", ".join(a.name for a in node.names)
        return f"from {'. ' * node.level}{module} import {names}"
    return ""


def _handler_catches_import_error(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return True
    if isinstance(handler.type, ast.Name) and handler.type.id == "ImportError":
        return True
    if isinstance(handler.type, ast.Tuple):
        for elt in handler.type.elts:
            if isinstance(elt, ast.Name) and elt.id == "ImportError":
                return True
    return False


def _handler_has_fallback_import(handler: ast.ExceptHandler) -> bool:
    for node in ast.walk(handler):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return True
    return False


def _handler_body_summary(handler: ast.ExceptHandler) -> str:
    if not handler.body:
        return "pass"
    parts = []
    for stmt in handler.body:
        if isinstance(stmt, ast.Pass):
            parts.append("pass")
        elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
            parts.append(_import_desc(stmt))
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            func = stmt.value.func
            if isinstance(func, ast.Name):
                parts.append(f"{func.id}()")
            elif isinstance(func, ast.Attribute):
                parts.append(f"...{func.attr}()")
        elif isinstance(stmt, ast.Assign):
            if len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                parts.append(f"{stmt.targets[0].id} = ...")
        else:
            parts.append(type(stmt).__name__)
    if len(parts) > 3:
        return ", ".join(parts[:3]) + " ..."
    return ", ".join(parts)


def _handler_type_name(handler: ast.ExceptHandler) -> str:
    if handler.type is None:
        return "bare except"
    if isinstance(handler.type, ast.Name):
        return handler.type.id
    if isinstance(handler.type, ast.Tuple):
        return ", ".join(elt.id for elt in handler.type.elts if isinstance(elt, ast.Name))
    return "..."



def analyze_file(filepath: str, rel_path: str):
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()
        tree = ast.parse(source, filename=filepath)
    except Exception:
        return []

    results = []

    def _check_stmt_list(stmt_list):
        for stmt in stmt_list:
            if isinstance(stmt, ast.Try):
                for try_stmt in stmt.body:
                    if isinstance(try_stmt, (ast.Import, ast.ImportFrom)):
                        for handler in stmt.handlers:
                            catches_import_error = _handler_catches_import_error(handler)
                            has_fallback = _handler_has_fallback_import(handler)
                            handler_summary = _handler_body_summary(handler)

                            results.append({
                                "rel_path": rel_path,
                                "line": try_stmt.lineno,
                                "import_desc": _import_desc(try_stmt),
                                "catches_import_error": catches_import_error,
                                "has_fallback_import": has_fallback,
                                "handler_summary": handler_summary,
                                "handler_type": _handler_type_name(handler),
                            })

                _check_stmt_list(stmt.body)
                _check_stmt_list(stmt.orelse)
                _check_stmt_list(stmt.finalbody)
                for handler in stmt.handlers:
                    _check_stmt_list(handler.body)

            elif isinstance(stmt, ast.If):
                _check_stmt_list(stmt.body)
                _check_stmt_list(stmt.orelse)
            elif isinstance(stmt, (ast.For, ast.While)):
                _check_stmt_list(stmt.body)
                _check_stmt_list(stmt.orelse)
            elif isinstance(stmt, (ast.With, ast.AsyncWith)):
                _check_stmt_list(stmt.body)
            elif isinstance(stmt, ast.ClassDef):
                _check_stmt_list(stmt.body)

    _check_stmt_list(tree.body)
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

    total = len(results)
    catches_ie = sum(1 for r in results if r["catches_import_error"])
    has_fallback = sum(1 for r in results if r["has_fallback_import"])
    no_fallback = catches_ie - has_fallback

    print(f"\n{'='*70}")
    print(f"  库: {lib_name}")
    print(f"{'='*70}")
    print(f"\n  被 try 直接包裹的 import 总数: {total}")
    print(f"  其中 except 捕获 ImportError 的: {catches_ie}")
    print(f"    - 有 fallback import 的: {has_fallback}")
    print(f"    - 无 fallback import 的: {no_fallback}")

    if results:
        print(f"\n  详情:")
        for r in results:
            fallback_tag = " [有fallback]" if r["has_fallback_import"] else " [无fallback]"
            ie_tag = "" if r["catches_import_error"] else " [非ImportError]"
            print(f"    {r['rel_path']}:{r['line']}: try: {r['import_desc']}")
            print(f"      except {r['handler_type']}: {r['handler_summary']}{fallback_tag}{ie_tag}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python stats_task4_try_import.py <target_dir> [<target_dir2> ...]")
        sys.exit(1)

    from datetime import datetime

    # Redirect stdout to both console and file
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"task4_try_import_{timestamp}.log")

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

    print(f"=== 统计任务 4: try/except 包裹 import 的情况 ===")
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
        total_all_try = 0
        total_all_catches = 0
        total_all_fallback = 0

        print(f"\n{'='*70}")
        print("  汇总")
        print(f"{'='*70}")
        print(f"  {'库名':<20} {'try包裹':>8} {'捕获ImportError':>14} {'有fallback':>10} {'无fallback':>10}")
        print(f"  {'-'*70}")
        for s in all_stats:
            r = s["results"]
            total = len(r)
            catches = sum(1 for x in r if x["catches_import_error"])
            fallback = sum(1 for x in r if x["has_fallback_import"])
            no_fallback = catches - fallback
            print(f"  {s['lib_name']:<20} {total:>8} {catches:>14} {fallback:>10} {no_fallback:>10}")
            total_all_try += total
            total_all_catches += catches
            total_all_fallback += fallback

        print(f"  {'-'*70}")
        total_no_fallback = total_all_catches - total_all_fallback
        print(f"  {'合计':<20} {total_all_try:>8} {total_all_catches:>14} {total_all_fallback:>10} {total_no_fallback:>10}")

    print(f"\n=== 统计 4 完成 ===")
    print(f"结果已保存到: {log_file}")

    sys.stdout = old_stdout
    log_f.close()


if __name__ == "__main__":
    main()
