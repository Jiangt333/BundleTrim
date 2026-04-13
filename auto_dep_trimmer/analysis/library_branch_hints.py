"""
Static branch hints for dependency libraries: resolve direct calls from handler
into library source and collect AST branch hints (if/while/for/try/match...).

Controlled by AUTO_TRIMMER_LIB_BRANCH_HINTS=1.
In main.py this is now wired from CLI (default enabled unless --no-lib-branch-hints).
"""

from __future__ import annotations

import ast
import os
from typing import Any, Dict, List, Optional, Set, Tuple

from .ast_event_summary import collect_branch_hints_from_stmts


def _env_flag(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, str(default)).strip()))
    except ValueError:
        return default


def _library_basename(path: str) -> str:
    base = os.path.basename(path.rstrip(os.sep))
    if base.endswith(".py"):
        return os.path.splitext(base)[0]
    return base


def _library_roots(library_paths: List[str]) -> Dict[str, str]:
    """Map top-level package name -> absolute root path."""
    out: Dict[str, str] = {}
    for p in library_paths:
        ap = os.path.abspath(p)
        name = _library_basename(ap)
        out[name] = ap
    return out


class _ImportMaps:
    def __init__(self) -> None:
        self.alias_to_library: Dict[str, str] = {}
        # local_name -> (library_root_name, imported_symbol)
        self.direct_name: Dict[str, Tuple[str, str]] = {}


def _build_import_maps(tree: ast.Module, library_names: Set[str]) -> _ImportMaps:
    m = _ImportMaps()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in library_names:
                    local = alias.asname or root
                    m.alias_to_library[local] = root
        elif isinstance(node, ast.ImportFrom):
            if not node.module:
                continue
            root = node.module.split(".")[0]
            if root not in library_names:
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                local = alias.asname or alias.name
                m.direct_name[local] = (root, alias.name)
    return m


def _find_handler(tree: ast.Module, handler_name: str) -> Optional[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == handler_name:
            return node
    return None


def _call_to_library_target(
    func: ast.AST,
    maps: _ImportMaps,
) -> Optional[Tuple[str, str]]:
    """
    Return (library_root_package_name, dotted_symbol) for static calls only.
    library_root_package_name matches basename of a vendored root (e.g. 'snappy').
    dotted_symbol is the attribute path after the root (e.g. 'compress' or 'mod.foo').
    """
    if isinstance(func, ast.Name):
        hit = maps.direct_name.get(func.id)
        if hit:
            return hit[0], hit[1]
        return None
    if isinstance(func, ast.Attribute):
        parts: List[str] = []
        cur: ast.AST = func
        root_name: Optional[str] = None
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if not isinstance(cur, ast.Name):
            return None
        root_name = maps.alias_to_library.get(cur.id)
        if not root_name:
            return None
        parts.reverse()
        return root_name, ".".join(parts)
    return None


def _iter_py_files_under(root: str, max_depth: int = 4) -> List[str]:
    out: List[str] = []
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel_depth = dirpath[len(root) :].count(os.sep)
        if rel_depth > max_depth:
            dirnames[:] = []
            continue
        for fn in filenames:
            if fn.endswith(".py"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def _find_function_in_module(tree: ast.Module, name: str) -> Optional[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    return None


def _find_method_in_module(tree: ast.Module, class_name: str, method_name: str) -> Optional[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == method_name:
                    return item
    return None


def _resolve_symbol_to_function(
    library_root: str,
    symbol: str,
    cache: Dict[str, ast.Module],
) -> Optional[Tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """
    Resolve 'foo' or 'Cls.method' or 'submod.func' to (filepath, func_node).
    Best-effort static resolution under library_root.
    """
    if not symbol:
        return None
    parts = symbol.split(".")
    if len(parts) == 1:
        name = parts[0]
        for fp in _iter_py_files_under(library_root):
            if fp in cache:
                tree = cache[fp]
            else:
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        src = f.read()
                    tree = ast.parse(src, filename=fp)
                except (OSError, SyntaxError, UnicodeDecodeError):
                    continue
                cache[fp] = tree
            fn = _find_function_in_module(tree, name)
            if fn is not None:
                return fp, fn
        return None
    if len(parts) == 2:
        a, b = parts
        for fp in _iter_py_files_under(library_root):
            if fp not in cache:
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        src = f.read()
                    cache[fp] = ast.parse(src, filename=fp)
                except (OSError, SyntaxError, UnicodeDecodeError):
                    continue
            tree = cache[fp]
            fn = _find_method_in_module(tree, a, b)
            if fn is not None:
                return fp, fn
            fn = _find_function_in_module(tree, b)
            if fn is not None:
                return fp, fn
        # submod.func: try file submod.py
        sub_path = os.path.join(library_root, f"{a}.py")
        if os.path.isfile(sub_path):
            try:
                with open(sub_path, "r", encoding="utf-8") as f:
                    src = f.read()
                tree = ast.parse(src, filename=sub_path)
                cache[sub_path] = tree
                fn = _find_function_in_module(tree, b)
                if fn:
                    return sub_path, fn
            except (OSError, SyntaxError, UnicodeDecodeError):
                pass
        pkg_init = os.path.join(library_root, a, "__init__.py")
        if os.path.isfile(pkg_init):
            try:
                with open(pkg_init, "r", encoding="utf-8") as f:
                    src = f.read()
                tree = ast.parse(src, filename=pkg_init)
                cache[pkg_init] = tree
                fn = _find_function_in_module(tree, b)
                if fn:
                    return pkg_init, fn
            except (OSError, SyntaxError, UnicodeDecodeError):
                pass
    return None


def _collect_calls_from_body(body: List[ast.stmt], maps: _ImportMaps, out: Set[Tuple[str, str]]) -> None:
    class V(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            t = _call_to_library_target(node.func, maps)
            if t:
                out.add(t)
            self.generic_visit(node)

    V().visit(ast.Module(body=body, type_ignores=[]))  # type: ignore[arg-type]


def _format_excerpt_with_lines(
    source: str,
    start_line: int,
    end_line: int,
    *,
    max_lines: int = 80,
) -> str:
    lines = source.splitlines()
    if start_line <= 0:
        start_line = 1
    if end_line < start_line:
        end_line = start_line
    s = max(1, start_line)
    e = min(len(lines), end_line)
    picked = lines[s - 1 : e]
    if len(picked) > max_lines:
        picked = picked[:max_lines]
    rendered: List[str] = []
    ln = s
    for line in picked:
        rendered.append(f"{ln}: {line}")
        ln += 1
    if e < end_line:
        rendered.append("... (truncated)")
    return "\n".join(rendered)


def _collect_direct_library_function_catalog(
    lambda_path: str,
    library_paths: List[str],
    handler_name: str = "handler",
) -> List[Dict[str, Any]]:
    roots = _library_roots(library_paths)
    if not roots:
        return []

    max_targets = _env_int("AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS", 24)
    max_excerpt_lines = _env_int("AUTO_TRIMMER_LIB_FUNC_EXCERPT_MAX_LINES", 80)

    try:
        with open(lambda_path, "r", encoding="utf-8") as f:
            source = f.read()
    except OSError:
        return []
    try:
        tree = ast.parse(source, filename=lambda_path)
    except SyntaxError:
        return []

    handler = _find_handler(tree, handler_name)
    if handler is None:
        return []

    maps = _build_import_maps(tree, set(roots.keys()))
    call_targets: Set[Tuple[str, str]] = set()
    _collect_calls_from_body(handler.body, maps, call_targets)

    cache: Dict[str, ast.Module] = {}
    seen_fn: Set[Tuple[str, str]] = set()
    out: List[Dict[str, Any]] = []

    for lib_pkg, symbol in sorted(call_targets):
        if lib_pkg not in roots:
            continue
        if len(out) >= max_targets:
            break
        resolved = _resolve_symbol_to_function(roots[lib_pkg], symbol, cache)
        if not resolved:
            continue
        fpath, func_node = resolved
        key = (fpath, func_node.name)
        if key in seen_fn:
            continue
        seen_fn.add(key)
        try:
            with open(fpath, "r", encoding="utf-8") as ff:
                fsrc = ff.read()
        except OSError:
            continue

        start_line = int(getattr(func_node, "lineno", 0) or 0)
        end_line = int(getattr(func_node, "end_lineno", 0) or start_line)
        raw_hints = collect_branch_hints_from_stmts(fsrc, func_node.body)
        branch_hints: List[Dict[str, Any]] = []
        qual = symbol if "." in symbol else func_node.name
        for h in raw_hints:
            branch_hints.append(
                {
                    "kind": h.get("kind"),
                    "line": int(h.get("line") or 0),
                    "condition_snippet": str(h.get("snippet") or ""),
                    "file": fpath,
                    "qualname": qual,
                }
            )
        out.append(
            {
                "library": lib_pkg,
                "symbol": symbol,
                "qualname": qual,
                "file": fpath,
                "start_line": start_line,
                "end_line": end_line,
                "source_excerpt": _format_excerpt_with_lines(
                    fsrc, start_line, end_line, max_lines=max_excerpt_lines
                ),
                "branch_hints": branch_hints,
            }
        )
    return out


def collect_library_branch_hints(
    lambda_path: str,
    library_paths: List[str],
    handler_name: str = "handler",
) -> List[Dict[str, Any]]:
    """
    When AUTO_TRIMMER_LIB_BRANCH_HINTS is enabled, return branch hint dicts for
    library functions statically called from the handler. Each hint includes
    scope='library', file, qualname, plus kind/snippet/line.
    """
    if not _env_flag("AUTO_TRIMMER_LIB_BRANCH_HINTS"):
        return []

    roots = _library_roots(library_paths)
    if not roots:
        return []

    max_targets = _env_int("AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS", 24)
    max_hints = _env_int("AUTO_TRIMMER_LIB_BRANCH_MAX_HINTS_TOTAL", 120)

    try:
        with open(lambda_path, "r", encoding="utf-8") as f:
            source = f.read()
    except OSError:
        return []

    try:
        tree = ast.parse(source, filename=lambda_path)
    except SyntaxError:
        return []

    handler = _find_handler(tree, handler_name)
    if handler is None:
        return []

    lib_names = set(roots.keys())
    maps = _build_import_maps(tree, lib_names)
    call_targets: Set[Tuple[str, str]] = set()
    _collect_calls_from_body(handler.body, maps, call_targets)

    cache: Dict[str, ast.Module] = {}
    hints: List[Dict[str, Any]] = []
    seen_fn: Set[Tuple[str, str]] = set()

    for lib_pkg, symbol in sorted(call_targets):
        if lib_pkg not in roots:
            continue
        if len(seen_fn) >= max_targets:
            break
        root_path = roots[lib_pkg]
        resolved = _resolve_symbol_to_function(root_path, symbol, cache)
        if not resolved:
            continue
        fpath, func_node = resolved
        key = (fpath, func_node.name)
        if key in seen_fn:
            continue
        seen_fn.add(key)

        try:
            with open(fpath, "r", encoding="utf-8") as ff:
                file_src = ff.read()
        except OSError:
            continue

        raw = collect_branch_hints_from_stmts(file_src, func_node.body)
        qual = symbol if "." in symbol else func_node.name
        for h in raw:
            if len(hints) >= max_hints:
                return hints
            entry = dict(h)
            entry["scope"] = "library"
            entry["file"] = fpath
            entry["qualname"] = qual
            hints.append(entry)
    return hints


def collect_library_function_catalog(
    lambda_path: str,
    library_paths: List[str],
    handler_name: str = "handler",
) -> List[Dict[str, Any]]:
    """
    Return direct-call reachable library function catalog from handler:
    - function source excerpt with line numbers
    - function-scoped branch hints
    """
    if not _env_flag("AUTO_TRIMMER_LIB_BRANCH_HINTS"):
        return []
    return _collect_direct_library_function_catalog(lambda_path, library_paths, handler_name=handler_name)


def library_branch_hints_enabled() -> bool:
    return _env_flag("AUTO_TRIMMER_LIB_BRANCH_HINTS")
