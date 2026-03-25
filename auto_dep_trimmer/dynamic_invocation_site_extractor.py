"""
Heuristic extractor for Python dynamic/reflective invocation sites.

Goal (A in your request):
- When static analysis cannot know exactly which target will be invoked (reflection/dispatch),
  extract the invocation site and provide "nearby local excerpts" so the LLM can read
  the surrounding code and conservatively enumerate test inputs.

This module is intentionally best-effort and bounded:
- It extracts from handler + statically reachable library functions.
- It focuses on common patterns: registry dispatch, getattr dispatch, dynamic import, eval/exec.
- It does NOT attempt full dataflow or runtime resolution.
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple, Union


_EVENT_ALIASES: Set[str] = {"event", "e", "payload", "data"}
_CONTEXT_ALIASES: Set[str] = {"context", "ctx"}

_SITE_SNIPPET_MAX_CHARS = 280
_RESOLUTION_HINT_SNIPPET_MAX_CHARS = 180


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _extract_const_str(expr: ast.AST) -> Optional[str]:
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    return None


def _safe_snippet(source: str, node: ast.AST) -> str:
    try:
        seg = ast.get_source_segment(source, node)
        if seg:
            seg = seg.replace("\n", " ").strip()
            return seg[:_SITE_SNIPPET_MAX_CHARS]
    except Exception:
        pass
    try:
        s = ast.unparse(node).replace("\n", " ").strip()
        return s[:_SITE_SNIPPET_MAX_CHARS]
    except Exception:
        return ""


def _extract_event_key_from_event_access(expr: ast.AST) -> Optional[str]:
    """
    Try to extract literal key from:
      - event.get('k') / context.get('k')
      - event['k'] / context['k']
    where 'k' is a string literal.
    """
    # event.get('k')
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "get":
        base = expr.func.value
        if isinstance(base, ast.Name) and base.id in _EVENT_ALIASES.union(_CONTEXT_ALIASES):
            if expr.args:
                k = _extract_const_str(expr.args[0])
                if k is not None:
                    return k
        return None

    # event['k']
    if isinstance(expr, ast.Subscript):
        val = expr.value
        if isinstance(val, ast.Name) and val.id in _EVENT_ALIASES.union(_CONTEXT_ALIASES):
            sl = expr.slice
            # Python < 3.9: ast.Index wrapper
            if isinstance(sl, ast.Index):  # type: ignore[attr-defined]
                sl = sl.value  # type: ignore[assignment]
            return _extract_const_str(sl)  # type: ignore[arg-type]

    return None


def _build_local_event_key_bindings(root_node: ast.AST) -> Dict[str, str]:
    """
    One-step local binding: x = event.get('k') => local_event_keys['x']='k'
    Used only to relate dispatcher keys back to event keys when possible.
    """
    mapping: Dict[str, str] = {}

    class V(ast.NodeVisitor):
        def visit_Assign(self, node: ast.Assign) -> Any:
            if len(node.targets) != 1:
                return self.generic_visit(node)
            tgt = node.targets[0]
            if not isinstance(tgt, ast.Name):
                return self.generic_visit(node)
            k = _extract_event_key_from_event_access(node.value)
            if k is not None:
                mapping[tgt.id] = k
            return self.generic_visit(node)

        def visit_AnnAssign(self, node: ast.AnnAssign) -> Any:
            if not isinstance(node.target, ast.Name) or node.value is None:
                return self.generic_visit(node)
            k = _extract_event_key_from_event_access(node.value)
            if k is not None:
                mapping[node.target.id] = k
            return self.generic_visit(node)

    V().visit(root_node)
    return mapping


def _extract_related_event_keys(expr: ast.AST, local_bindings: Dict[str, str]) -> List[str]:
    # local var derived from event access
    if isinstance(expr, ast.Name) and expr.id in local_bindings:
        return [local_bindings[expr.id]]
    # direct event access expression
    k = _extract_event_key_from_event_access(expr)
    return [k] if k is not None else []


def _excerpt_around_line(source_lines: List[str], line: int, max_chars: int, radius: int = 2) -> str:
    if line <= 0:
        return ""
    i = line - 1
    start = max(0, i - radius)
    end = min(len(source_lines), i + radius + 1)
    chunk = "\n".join(source_lines[start:end]).rstrip()
    chunk = chunk.strip()
    if len(chunk) <= max_chars:
        return chunk
    # Keep a stable prefix; LLM sees the key statement context first.
    return chunk[: max(0, max_chars - 3)] + "..."


def _candidate_from_expr(expr: ast.AST) -> Union[List[str], str]:
    c = _extract_const_str(expr)
    if c is not None:
        return [c]
    return "unknown"


@dataclass
class _SiteDraft:
    site_type: str
    site_snippet: str
    excerpt: str
    line: int
    file: str
    resolution_hints: Dict[str, Any]
    candidate_targets: Union[List[str], str]
    related_event_keys: List[str]
    uncertainty_level: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "site_type": self.site_type,
            "site_snippet": self.site_snippet,
            "excerpt": self.excerpt,
            "line": self.line,
            "file": self.file,
            "resolution_hints": self.resolution_hints,
            "candidate_targets": self.candidate_targets,
            "related_event_keys": self.related_event_keys,
            "uncertainty_level": self.uncertainty_level,
        }


def extract_dynamic_invocation_sites_from_source(
    source: str,
    filename: str,
    *,
    max_sites_total: int = 20,
    max_excerpt_chars: int = 900,
) -> List[Dict[str, Any]]:
    """
    Extract dynamic invocation sites from a full Python source file.
    - Scans all Call nodes.
    - Heuristic patterns only; best-effort.

    Output JSON objects include:
      site_type, site_snippet, excerpt, line, file, resolution_hints,
      candidate_targets, related_event_keys, uncertainty_level
    """
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError:
        return []

    source_lines = source.splitlines()
    local_bindings = _build_local_event_key_bindings(tree)

    out: List[_SiteDraft] = []

    def add_site(d: _SiteDraft) -> None:
        if len(out) >= max_sites_total:
            return
        out.append(d)

    class V(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> Any:
            # Pattern 1: getattr(obj, attr)(...)
            # Outer call: Call(func=Call(func=Name('getattr'), args=[obj, attr]), args=[...])
            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Name):
                if node.func.func.id == "getattr" and len(node.func.args) >= 2:
                    attr_expr = node.func.args[1]
                    related_keys = _extract_related_event_keys(attr_expr, local_bindings)
                    cand = _candidate_from_expr(attr_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                    resolution_hints = {
                        "pattern": "getattr(obj, attr)(...)",
                        "attr_expr_snippet": _safe_snippet(source, attr_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="getattr_attr_access",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            # Pattern 2a: handlers.get(key)(...)
            # Outer call: Call(func=Call(func=Attribute(..., attr='get'), args=[key]), args=[...])
            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Attribute):
                inner = node.func
                inner_attr = inner.func.attr
                if inner_attr == "get":
                    key_expr = inner.args[0] if inner.args else None
                    if key_expr is not None:
                        related_keys = _extract_related_event_keys(key_expr, local_bindings)
                        cand = _candidate_from_expr(key_expr)
                        uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                        site_snippet = _safe_snippet(source, node)
                        excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                        resolution_hints = {
                            "pattern": "dispatch.get(key)(...)",
                            "key_expr_snippet": _safe_snippet(source, key_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                        }
                        add_site(
                            _SiteDraft(
                                site_type="dispatcher_registry",
                                site_snippet=site_snippet,
                                excerpt=excerpt,
                                line=getattr(node, "lineno", 0) or 0,
                                file=filename,
                                resolution_hints=resolution_hints,
                                candidate_targets=cand,
                                related_event_keys=related_keys,
                                uncertainty_level=uncertainty,
                            )
                        )
                        return self.generic_visit(node)

            # Pattern 2b: registry[key](...)
            if isinstance(node.func, ast.Subscript):
                key_expr: Optional[ast.AST] = None
                sl = node.func.slice
                if isinstance(sl, ast.Index):  # type: ignore[attr-defined]
                    key_expr = sl.value  # type: ignore[assignment]
                else:
                    key_expr = sl  # type: ignore[assignment]
                if key_expr is not None:
                    related_keys = _extract_related_event_keys(key_expr, local_bindings)
                    cand = _candidate_from_expr(key_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                    resolution_hints = {
                        "pattern": "registry[key](...)",
                        "key_expr_snippet": _safe_snippet(source, key_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="dispatcher_registry",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            # Pattern 3: dynamic import call
            if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "importlib":
                    mod_expr = node.args[0] if node.args else None
                    if mod_expr is not None:
                        related_keys = _extract_related_event_keys(mod_expr, local_bindings)
                        cand = _candidate_from_expr(mod_expr)
                        uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                        site_snippet = _safe_snippet(source, node)
                        excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                        resolution_hints = {
                            "pattern": "importlib.import_module(name)",
                            "module_name_expr_snippet": _safe_snippet(source, mod_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                        }
                        add_site(
                            _SiteDraft(
                                site_type="dynamic_import",
                                site_snippet=site_snippet,
                                excerpt=excerpt,
                                line=getattr(node, "lineno", 0) or 0,
                                file=filename,
                                resolution_hints=resolution_hints,
                                candidate_targets=cand,
                                related_event_keys=related_keys,
                                uncertainty_level=uncertainty,
                            )
                        )
                        return self.generic_visit(node)

            if isinstance(node.func, ast.Name) and node.func.id == "__import__":
                mod_expr = node.args[0] if node.args else None
                if mod_expr is not None:
                    related_keys = _extract_related_event_keys(mod_expr, local_bindings)
                    cand = _candidate_from_expr(mod_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                    resolution_hints = {
                        "pattern": "__import__(name, ...)",
                        "module_name_expr_snippet": _safe_snippet(source, mod_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="dynamic_import",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            # Pattern 4: eval/exec
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                uncertainty = "high"
                site_snippet = _safe_snippet(source, node)
                excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                resolution_hints = {
                    "pattern": f"{node.func.id}(expr)",
                }
                add_site(
                    _SiteDraft(
                        site_type="eval_exec",
                        site_snippet=site_snippet,
                        excerpt=excerpt,
                        line=getattr(node, "lineno", 0) or 0,
                        file=filename,
                        resolution_hints=resolution_hints,
                        candidate_targets="unknown",
                        related_event_keys=[],
                        uncertainty_level=uncertainty,
                    )
                )
                return self.generic_visit(node)

            # eval(expr)(...) / exec(...)(...) are rare but handle eval(expr)(callable)(...)
            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Name) and node.func.func.id == "eval":
                inner = node.func
                uncertainty = "high"
                eval_expr = inner.args[0] if inner.args else ast.Constant(value="")
                related_keys = _extract_related_event_keys(eval_expr, local_bindings)
                site_snippet = _safe_snippet(source, node)
                excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                resolution_hints = {
                    "pattern": "eval(expr)(...)",
                    "eval_expr_snippet": _safe_snippet(source, eval_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                }
                add_site(
                    _SiteDraft(
                        site_type="eval_exec",
                        site_snippet=site_snippet,
                        excerpt=excerpt,
                        line=getattr(node, "lineno", 0) or 0,
                        file=filename,
                        resolution_hints=resolution_hints,
                        candidate_targets="unknown",
                        related_event_keys=related_keys,
                        uncertainty_level=uncertainty,
                    )
                )
                return self.generic_visit(node)

            return self.generic_visit(node)

    V().visit(tree)
    return [d.to_dict() for d in out]


def _library_basename(path: str) -> str:
    base = os.path.basename(path.rstrip(os.sep))
    if base.endswith(".py"):
        return os.path.splitext(base)[0]
    return base


class _ImportMaps:
    def __init__(self) -> None:
        self.alias_to_library: Dict[str, str] = {}
        self.direct_name: Dict[str, Tuple[str, str]] = {}


def _build_import_maps(tree: ast.Module, library_names: Set[str]) -> _ImportMaps:
    maps = _ImportMaps()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in library_names:
                    local = alias.asname or root
                    maps.alias_to_library[local] = root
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
                maps.direct_name[local] = (root, alias.name)
    return maps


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
    Best-effort static calls only: handler->(library_root_package, dotted_symbol)
    """
    if isinstance(func, ast.Name):
        hit = maps.direct_name.get(func.id)
        if hit:
            return hit[0], hit[1]
        return None

    if isinstance(func, ast.Attribute):
        # <alias>.<attr>...
        parts: List[str] = []
        cur: ast.AST = func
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


def _find_method_in_module(
    tree: ast.Module,
    class_name: str,
    method_name: str,
) -> Optional[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == method_name:
                    return item
    return None


def _extract_dynamic_sites_in_scope(
    *,
    source: str,
    filename: str,
    scope_node: ast.AST,
    max_sites_total: int,
    max_excerpt_chars: int,
) -> List[Dict[str, Any]]:
    """
    Extract dynamic invocation sites by scanning Call nodes inside scope_node.
    We reuse the "from source" extractor but need to limit scope.
    """
    try:
        # Re-parse to preserve correct lineno offsets if scope_node came from another tree.
        tree = ast.parse(source, filename=filename)
    except SyntaxError:
        return []

    # Find the first matching function/class node by lineno range as a cheap scoping mechanism.
    # This keeps extraction stable even if callers pass nodes from a cached tree.
    start = getattr(scope_node, "lineno", None)
    end = getattr(scope_node, "end_lineno", None)
    if not isinstance(start, int):
        start = getattr(scope_node, "lineno", 0) or 0
    if not isinstance(end, int):
        end = start + 1

    scope_candidate: Optional[ast.AST] = None
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and getattr(n, "lineno", 0) == start:
            scope_candidate = n
            break
    if scope_candidate is None:
        scope_candidate = tree

    # Build one-step local bindings inside scope.
    local_bindings = _build_local_event_key_bindings(scope_candidate)

    source_lines = source.splitlines()
    out: List[_SiteDraft] = []

    def add_site(d: _SiteDraft) -> None:
        if len(out) >= max_sites_total:
            return
        out.append(d)

    class V(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> Any:
            # Reuse the same patterns as extract_dynamic_invocation_sites_from_source,
            # but scoped + with bindings specific to scope_candidate.

            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Name):
                if node.func.func.id == "getattr" and len(node.func.args) >= 2:
                    attr_expr = node.func.args[1]
                    related_keys = _extract_related_event_keys(attr_expr, local_bindings)
                    cand = _candidate_from_expr(attr_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(
                        source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars
                    )
                    resolution_hints = {
                        "pattern": "getattr(obj, attr)(...)",
                        "attr_expr_snippet": _safe_snippet(source, attr_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="getattr_attr_access",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Attribute):
                inner = node.func
                if inner.func.attr == "get" and inner.args:
                    key_expr = inner.args[0]
                    related_keys = _extract_related_event_keys(key_expr, local_bindings)
                    cand = _candidate_from_expr(key_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(
                        source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars
                    )
                    resolution_hints = {
                        "pattern": "dispatch.get(key)(...)",
                        "key_expr_snippet": _safe_snippet(source, key_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="dispatcher_registry",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            if isinstance(node.func, ast.Subscript):
                sl = node.func.slice
                if isinstance(sl, ast.Index):  # type: ignore[attr-defined]
                    key_expr = sl.value  # type: ignore[assignment]
                else:
                    key_expr = sl  # type: ignore[assignment]
                related_keys = _extract_related_event_keys(key_expr, local_bindings)
                cand = _candidate_from_expr(key_expr)
                uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                site_snippet = _safe_snippet(source, node)
                excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                resolution_hints = {
                    "pattern": "registry[key](...)",
                    "key_expr_snippet": _safe_snippet(source, key_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                }
                add_site(
                    _SiteDraft(
                        site_type="dispatcher_registry",
                        site_snippet=site_snippet,
                        excerpt=excerpt,
                        line=getattr(node, "lineno", 0) or 0,
                        file=filename,
                        resolution_hints=resolution_hints,
                        candidate_targets=cand,
                        related_event_keys=related_keys,
                        uncertainty_level=uncertainty,
                    )
                )
                return self.generic_visit(node)

            if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "importlib":
                    mod_expr = node.args[0] if node.args else None
                    if mod_expr is not None:
                        related_keys = _extract_related_event_keys(mod_expr, local_bindings)
                        cand = _candidate_from_expr(mod_expr)
                        uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                        site_snippet = _safe_snippet(source, node)
                        excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                        resolution_hints = {
                            "pattern": "importlib.import_module(name)",
                            "module_name_expr_snippet": _safe_snippet(source, mod_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                        }
                        add_site(
                            _SiteDraft(
                                site_type="dynamic_import",
                                site_snippet=site_snippet,
                                excerpt=excerpt,
                                line=getattr(node, "lineno", 0) or 0,
                                file=filename,
                                resolution_hints=resolution_hints,
                                candidate_targets=cand,
                                related_event_keys=related_keys,
                                uncertainty_level=uncertainty,
                            )
                        )
                        return self.generic_visit(node)

            if isinstance(node.func, ast.Name) and node.func.id == "__import__":
                mod_expr = node.args[0] if node.args else None
                if mod_expr is not None:
                    related_keys = _extract_related_event_keys(mod_expr, local_bindings)
                    cand = _candidate_from_expr(mod_expr)
                    uncertainty = "low" if cand != "unknown" and related_keys else "medium" if cand != "unknown" else "high"
                    site_snippet = _safe_snippet(source, node)
                    excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                    resolution_hints = {
                        "pattern": "__import__(name, ...)",
                        "module_name_expr_snippet": _safe_snippet(source, mod_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                    }
                    add_site(
                        _SiteDraft(
                            site_type="dynamic_import",
                            site_snippet=site_snippet,
                            excerpt=excerpt,
                            line=getattr(node, "lineno", 0) or 0,
                            file=filename,
                            resolution_hints=resolution_hints,
                            candidate_targets=cand,
                            related_event_keys=related_keys,
                            uncertainty_level=uncertainty,
                        )
                    )
                    return self.generic_visit(node)

            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                site_snippet = _safe_snippet(source, node)
                excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                add_site(
                    _SiteDraft(
                        site_type="eval_exec",
                        site_snippet=site_snippet,
                        excerpt=excerpt,
                        line=getattr(node, "lineno", 0) or 0,
                        file=filename,
                        resolution_hints={"pattern": f"{node.func.id}(expr)"},
                        candidate_targets="unknown",
                        related_event_keys=[],
                        uncertainty_level="high",
                    )
                )
                return self.generic_visit(node)

            if isinstance(node.func, ast.Call) and isinstance(node.func.func, ast.Name) and node.func.func.id == "eval":
                inner = node.func
                eval_expr = inner.args[0] if inner.args else ast.Constant(value="")
                related_keys = _extract_related_event_keys(eval_expr, local_bindings)
                site_snippet = _safe_snippet(source, node)
                excerpt = _excerpt_around_line(source_lines, getattr(node, "lineno", 0) or 0, max_excerpt_chars)
                add_site(
                    _SiteDraft(
                        site_type="eval_exec",
                        site_snippet=site_snippet,
                        excerpt=excerpt,
                        line=getattr(node, "lineno", 0) or 0,
                        file=filename,
                        resolution_hints={
                            "pattern": "eval(expr)(...)",
                            "eval_expr_snippet": _safe_snippet(source, eval_expr)[:_RESOLUTION_HINT_SNIPPET_MAX_CHARS],
                        },
                        candidate_targets="unknown",
                        related_event_keys=related_keys,
                        uncertainty_level="high",
                    )
                )
                return self.generic_visit(node)

            return self.generic_visit(node)

    V().visit(scope_candidate)
    return [d.to_dict() for d in out]


def _resolve_symbol_to_function(
    library_root: str,
    symbol: str,
    cache: Dict[str, Tuple[str, ast.Module]],
) -> Optional[Tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """
    Resolve 'foo' or 'Cls.method' or 'submod.func' to (filepath, func_node).
    Best-effort static resolution under library_root.
    """
    if not symbol:
        return None

    parts = symbol.split(".")

    def _load(fp: str) -> Tuple[str, ast.Module]:
        if fp in cache:
            return cache[fp]
        try:
            with open(fp, "r", encoding="utf-8") as f:
                src = f.read()
            tree = ast.parse(src, filename=fp)
            cache[fp] = (src, tree)
            return src, tree
        except (OSError, SyntaxError, UnicodeDecodeError):
            # Skip unreadable modules
            raise

    if len(parts) == 1:
        name = parts[0]
        for fp in _iter_py_files_under(library_root):
            try:
                _, tree = _load(fp)
            except Exception:
                continue
            fn = _find_function_in_module(tree, name)
            if fn is not None:
                return fp, fn
        return None

    if len(parts) == 2:
        a, b = parts
        for fp in _iter_py_files_under(library_root):
            try:
                src, tree = _load(fp)
            except Exception:
                continue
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
                src, tree = _load(sub_path)
            except Exception:
                src, tree = "", ast.Module(body=[], type_ignores=[])
            fn = _find_function_in_module(tree, b)
            if fn:
                return sub_path, fn

        # pkg init fallback
        pkg_init = os.path.join(library_root, a, "__init__.py")
        if os.path.isfile(pkg_init):
            try:
                src, tree = _load(pkg_init)
            except Exception:
                src, tree = "", ast.Module(body=[], type_ignores=[])
            fn = _find_function_in_module(tree, b)
            if fn:
                return pkg_init, fn

    return None


def extract_dynamic_invocation_sites(
    lambda_path: str,
    library_paths: Optional[List[str]],
    *,
    handler_name: str = "handler",
    max_handler_sites: int = 8,
    max_library_sites: int = 20,
    max_excerpt_chars: int = 900,
) -> Dict[str, Any]:
    """
    Combined extraction:
    - handler dynamic invocation sites (from handler body only)
    - library dynamic invocation sites (from statically resolved reachable functions only)
    """
    if not lambda_path or not os.path.isfile(lambda_path):
        return {"handler_sites": [], "library_sites": []}

    lib_paths = library_paths or []
    try:
        with open(lambda_path, "r", encoding="utf-8") as f:
            lambda_source = f.read()
    except OSError:
        return {"handler_sites": [], "library_sites": []}

    try:
        lambda_tree = ast.parse(lambda_source, filename=lambda_path)
    except SyntaxError:
        return {"handler_sites": [], "library_sites": []}

    handler_node = _find_handler(lambda_tree, handler_name)
    if handler_node is None:
        return {"handler_sites": [], "library_sites": []}

    handler_sites = _extract_dynamic_sites_in_scope(
        source=lambda_source,
        filename=lambda_path,
        scope_node=handler_node,
        max_sites_total=max_handler_sites,
        max_excerpt_chars=max_excerpt_chars,
    )

    # If no libraries, stop here.
    if not lib_paths:
        return {"handler_sites": handler_sites, "library_sites": []}

    lib_roots: Dict[str, str] = {}
    for p in lib_paths:
        ap = os.path.abspath(p)
        lib_roots[_library_basename(ap)] = ap
    lib_names = set(lib_roots.keys())

    maps = _build_import_maps(lambda_tree, lib_names)

    # Collect handler->library static call targets.
    call_targets: Set[Tuple[str, str]] = set()

    class V(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> Any:
            t = _call_to_library_target(node.func, maps)
            if t:
                call_targets.add(t)
            return self.generic_visit(node)

    V().visit(handler_node)

    # Resolve and extract dynamic sites in each reachable library function body.
    cache: Dict[str, Tuple[str, ast.Module]] = {}
    library_sites: List[Dict[str, Any]] = []

    # Bound global library sites by iterating targets in stable order.
    targets = sorted(call_targets)
    for lib_pkg, symbol in targets:
        root_path = lib_roots.get(lib_pkg)
        if not root_path:
            continue
        if len(library_sites) >= max_library_sites:
            break
        resolved = None
        try:
            resolved = _resolve_symbol_to_function(root_path, symbol, cache)
        except Exception:
            resolved = None
        if not resolved:
            continue
        fpath, func_node = resolved
        try:
            file_source, _tree = cache.get(fpath) or ("", ast.Module(body=[], type_ignores=[]))
        except Exception:
            file_source = ""
        if not file_source:
            # Load file for excerpt extraction.
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    file_source = f.read()
            except OSError:
                continue

        sites = _extract_dynamic_sites_in_scope(
            source=file_source,
            filename=fpath,
            scope_node=func_node,
            max_sites_total=max_library_sites - len(library_sites),
            max_excerpt_chars=max_excerpt_chars,
        )
        library_sites.extend(sites)

        if len(library_sites) >= max_library_sites:
            break

    return {"handler_sites": handler_sites, "library_sites": library_sites}

