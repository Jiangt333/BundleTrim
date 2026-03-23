"""
Lightweight static summary from lambda.py for test-contract grounding (no LLM).
"""

from __future__ import annotations

import ast
from typing import Any, Dict, List, Set

EVENT_ALIASES = frozenset({"event", "e", "payload", "data"})

_SNIPPET_MAX = 120


def _event_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name) and node.id in EVENT_ALIASES:
        return node.id
    return None


def _extract_string_key_from_slice(slice_node: ast.AST) -> str | None:
    if isinstance(slice_node, ast.Constant) and isinstance(slice_node.value, str):
        return slice_node.value
    # Python < 3.9 Index wrapper
    if isinstance(slice_node, ast.Index):  # type: ignore[attr-defined]
        inner = getattr(slice_node, "value", None)
        if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
            return inner.value
    return None


def _collect_event_keys_from_body(body: List[ast.stmt], keys_out: List[str], seen: Set[str], dynamic_get: List[bool]) -> None:
    class V(ast.NodeVisitor):
        def visit_Subscript(self, node: ast.Subscript) -> None:
            if _event_name(node.value):
                k = _extract_string_key_from_slice(node.slice)
                if k and k not in seen:
                    seen.add(k)
                    keys_out.append(k)
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
                base = _event_name(node.func.value)
                if base and node.args:
                    arg0 = node.args[0]
                    if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                        k = arg0.value
                        if k not in seen:
                            seen.add(k)
                            keys_out.append(k)
                    else:
                        dynamic_get.append(True)
            self.generic_visit(node)

    V().visit(ast.Module(body=body, type_ignores=[]))  # type: ignore[arg-type]


def _find_handler_function(tree: ast.Module, handler_name: str) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == handler_name:
            return node
    return None


def _branch_hints_from_body(source: str, body: List[ast.stmt]) -> List[Dict[str, Any]]:
    hints: List[Dict[str, Any]] = []
    for stmt in body:
        if isinstance(stmt, ast.If):
            try:
                snippet = ast.get_source_segment(source, stmt.test) or ""
            except Exception:
                snippet = ""
            snippet = snippet.replace("\n", " ").strip()[:_SNIPPET_MAX]
            hints.append({"kind": "if", "snippet": snippet, "line": getattr(stmt, "lineno", 0) or 0})
        elif isinstance(stmt, ast.Try):
            hints.append({"kind": "try", "snippet": "try:", "line": getattr(stmt, "lineno", 0) or 0})
    return hints


def _io_hints_from_source(handler_src: str) -> List[str]:
    hints: List[str] = []
    if "os.walk" in handler_src:
        hints.append("filesystem_walk")
    if "open(" in handler_src or ".open(" in handler_src:
        hints.append("file_read")
    if "os.path.join" in handler_src or "path.join" in handler_src:
        hints.append("path_join")
    if "Path(" in handler_src or "pathlib" in handler_src:
        hints.append("pathlib")
    return hints


def build_summary(lambda_path: str, handler_name: str = "handler") -> Dict[str, Any]:
    with open(lambda_path, "r", encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source, filename=lambda_path)

    handler = _find_handler_function(tree, handler_name)
    if handler is None:
        return {
            "handler_name": handler_name,
            "event_keys": [],
            "event_get_dynamic": False,
            "branch_hints": [],
            "io_hints": [],
            "error": f"Function {handler_name!r} not found at module level",
        }

    keys: List[str] = []
    seen: Set[str] = set()
    dynamic_get: List[bool] = []
    _collect_event_keys_from_body(handler.body, keys, seen, dynamic_get)

    try:
        handler_src = ast.get_source_segment(source, handler) or ""
    except Exception:
        handler_src = ""

    branch_hints = _branch_hints_from_body(source, handler.body)
    io_hints = _io_hints_from_source(handler_src)

    return {
        "handler_name": handler_name,
        "event_keys": keys,
        "event_get_dynamic": bool(dynamic_get),
        "branch_hints": branch_hints,
        "io_hints": io_hints,
    }
