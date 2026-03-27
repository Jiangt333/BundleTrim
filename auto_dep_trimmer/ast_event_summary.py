"""
Lightweight static summary from lambda.py for test-contract grounding (no LLM).

branch_hints: recursively collects control-flow conditions from the handler body
(if / while / for / try-except / with / match-case) so nested and elif chains are included.
"""

from __future__ import annotations

import ast
from typing import Any, Dict, List, Set

EVENT_ALIASES = frozenset({"event", "e", "payload", "data"})

_SNIPPET_MAX = 120

# Python 3.10+ structural pattern matching
_MatchAST = getattr(ast, "Match", None)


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


def _snippet_from_node(source: str, node: ast.AST | None) -> str:
    """Best-effort short source slice for an AST node."""
    if node is None:
        return ""
    try:
        seg = ast.get_source_segment(source, node)
        if seg:
            return seg.replace("\n", " ").strip()[:_SNIPPET_MAX]
    except Exception:
        pass
    try:
        return ast.unparse(node).replace("\n", " ").strip()[:_SNIPPET_MAX]
    except Exception:
        return ""


def _for_loop_snippet(source: str, stmt: ast.For | ast.AsyncFor) -> str:
    try:
        tgt = ast.unparse(stmt.target)
        it = ast.unparse(stmt.iter)
        prefix = "async for " if isinstance(stmt, ast.AsyncFor) else "for "
        return (prefix + f"{tgt} in {it}")[:_SNIPPET_MAX]
    except Exception:
        return _snippet_from_node(source, stmt.iter)


def _except_handler_snippet(source: str, h: ast.ExceptHandler) -> str:
    if h.type is None:
        return "except:"
    typ = _snippet_from_node(source, h.type)
    if h.name:
        name = h.name if isinstance(h.name, str) else getattr(h.name, "id", str(h.name))
        return f"except {typ} as {name}"[:_SNIPPET_MAX]
    return f"except {typ}"[:_SNIPPET_MAX]


def _walk_stmts_for_branch_hints(source: str, stmts: List[ast.stmt], hints: List[Dict[str, Any]]) -> None:
    """Depth-first over statement lists: record conditions / loop headers / try & except / with / match-case."""
    for stmt in stmts:
        if isinstance(stmt, ast.If):
            hints.append(
                {
                    "kind": "if",
                    "snippet": _snippet_from_node(source, stmt.test),
                    "line": getattr(stmt, "lineno", 0) or 0,
                }
            )
            if isinstance(stmt.test, ast.BoolOp) and isinstance(stmt.test.op, (ast.And, ast.Or)):
                hints.append(
                    {
                        "kind": "short_circuit",
                        "snippet": _snippet_from_node(source, stmt.test),
                        "line": getattr(stmt.test, "lineno", 0) or getattr(stmt, "lineno", 0) or 0,
                    }
                )
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
            _walk_stmts_for_branch_hints(source, stmt.orelse, hints)
        elif isinstance(stmt, ast.While):
            hints.append(
                {
                    "kind": "while",
                    "snippet": _snippet_from_node(source, stmt.test),
                    "line": getattr(stmt, "lineno", 0) or 0,
                }
            )
            if isinstance(stmt.test, ast.BoolOp) and isinstance(stmt.test.op, (ast.And, ast.Or)):
                hints.append(
                    {
                        "kind": "short_circuit",
                        "snippet": _snippet_from_node(source, stmt.test),
                        "line": getattr(stmt.test, "lineno", 0) or getattr(stmt, "lineno", 0) or 0,
                    }
                )
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
            _walk_stmts_for_branch_hints(source, stmt.orelse, hints)
        elif isinstance(stmt, (ast.For, ast.AsyncFor)):
            hints.append(
                {
                    "kind": "for",
                    "snippet": _for_loop_snippet(source, stmt),
                    "line": getattr(stmt, "lineno", 0) or 0,
                }
            )
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
            _walk_stmts_for_branch_hints(source, stmt.orelse, hints)
        elif isinstance(stmt, ast.Try):
            hints.append({"kind": "try", "snippet": "try:", "line": getattr(stmt, "lineno", 0) or 0})
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
            for handler in stmt.handlers:
                hints.append(
                    {
                        "kind": "except",
                        "snippet": _except_handler_snippet(source, handler),
                        "line": getattr(handler, "lineno", 0) or 0,
                    }
                )
                _walk_stmts_for_branch_hints(source, handler.body, hints)
            _walk_stmts_for_branch_hints(source, stmt.orelse, hints)
            _walk_stmts_for_branch_hints(source, stmt.finalbody, hints)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                ctx = item.context_expr
                hints.append(
                    {
                        "kind": "with",
                        "snippet": _snippet_from_node(source, ctx),
                        "line": getattr(ctx, "lineno", 0) or getattr(stmt, "lineno", 0) or 0,
                    }
                )
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
        elif _MatchAST is not None and isinstance(stmt, _MatchAST):  # type: ignore[misc]
            hints.append(
                {
                    "kind": "match",
                    "snippet": _snippet_from_node(source, stmt.subject),
                    "line": getattr(stmt, "lineno", 0) or 0,
                }
            )
            for case in stmt.cases:
                pat = _snippet_from_node(source, case.pattern)
                if case.guard:
                    pat = (pat + " if " + _snippet_from_node(source, case.guard))[:_SNIPPET_MAX]
                hints.append(
                    {
                        "kind": "case",
                        "snippet": pat[:_SNIPPET_MAX],
                        "line": getattr(case, "lineno", 0) or 0,
                    }
                )
                _walk_stmts_for_branch_hints(source, case.body, hints)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # Nested definitions: still scan inner body for coverage-relevant control flow
            _walk_stmts_for_branch_hints(source, stmt.body, hints)
        # Assign, Return, Expr, Import, ... : no entry; may contain calls visited only via nested blocks above


def _branch_hints_from_body(source: str, body: List[ast.stmt]) -> List[Dict[str, Any]]:
    hints: List[Dict[str, Any]] = []
    _walk_stmts_for_branch_hints(source, body, hints)
    return hints


def collect_branch_hints_from_stmts(source: str, stmts: List[ast.stmt]) -> List[Dict[str, Any]]:
    """
    Public API: collect branch-hint dicts (kind, snippet, line) from a statement list,
    using the same rules as handler body scanning in build_summary.
    """
    return _branch_hints_from_body(source, stmts)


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

    branch_hints = collect_branch_hints_from_stmts(source, handler.body)
    io_hints = _io_hints_from_source(handler_src)

    return {
        "handler_name": handler_name,
        "event_keys": keys,
        "event_get_dynamic": bool(dynamic_get),
        "branch_hints": branch_hints,
        "io_hints": io_hints,
    }
