import ast
import copy
import importlib.util
import importlib
import json
import re
import os
import shutil
import subprocess
import sys
import logging
import time
import tempfile

from support.stage_marker import append_stage_marker_to_file, strip_markers, reapply_markers
from core.symbol_graph import (
    collect_direct_module_attr_refs,
    collect_future_annotation_refs,
    collect_scoped_alias_bindings,
)
from core.blocker_ids import (
    blocker_kind,
    is_blocker_kind,
    is_oracle_blocker,
    make_cycle_blocker,
    make_dep_blocker,
    make_direct_blocker,
    make_import_wake_key,
    make_oracle_attr_blocker,
    make_oracle_import_blocker,
    make_oracle_module_blocker,
    make_oracle_name_blocker,
    parse_blocker_id,
)
from core.startup_protection import is_startup_critical_file
from core.oracle_attribution import parse_oracle_failure
from core.oracle_external import parse_external_wait_seconds


# ---------------------------------------------------------------------------
# Def-Use map (local scope, ast-only). Built on survivor AST after Tracer+Rewriter.
# ---------------------------------------------------------------------------

def _build_parent_map(tree):
    """Build node -> parent mapping for entire module tree."""
    parent_map = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent_map[child] = node
    return parent_map


def _names_defined_by_stmt(node):
    """Return set of names defined at module level by this statement. Local scope only."""
    out = set()
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        out.add(node.name)
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                out.add(t.id)
            elif isinstance(t, ast.Tuple):
                for elt in ast.walk(t):
                    if isinstance(elt, ast.Name):
                        out.add(elt.id)
    elif isinstance(node, ast.AnnAssign) and isinstance(getattr(node, "target", None), ast.Name):
        out.add(node.target.id)
    elif isinstance(node, ast.Import):
        for a in node.names:
            out.add(a.asname or a.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
        for a in node.names:
            out.add(a.asname or a.name)
    return out




def _is_scoped_name(value):
    return isinstance(value, tuple) and len(value) == 2


def _scoped_name(scope, name):
    return ((scope or ""), name)


def _coerce_scoped_name(value):
    if _is_scoped_name(value):
        return (value[0] or "", value[1])
    return ("", value)


def _symbol_scope(value):
    return _coerce_scoped_name(value)[0]


def _symbol_name(value):
    return _coerce_scoped_name(value)[1]


def _symbol_display(value):
    scope, name = _coerce_scoped_name(value)
    return f"{scope}.{name}" if scope else str(name)


def _symbol_sort_key(value):
    scope, name = _coerce_scoped_name(value)
    return (str(scope), str(name))


def _raw_names_for_syntax(values):
    """Return textual binding names only for AST syntax edits.

    Dependency/liveness logic must use scoped symbols; this helper is limited
    to places where Python syntax itself is unscoped, such as filtering import
    aliases or __all__ string literals in a concrete statement.
    """
    return {_symbol_name(value) for value in (values or set())}


def _is_special_dunder_name(name):
    return isinstance(name, str) and name.startswith("__") and name.endswith("__")


def _is_class_body_special_dunder(symbol):
    return bool(_symbol_scope(symbol)) and _is_special_dunder_name(_symbol_name(symbol))


_PROTOCOL_CLASS_METHOD_NAMES = {
    "close",
    "closed",
    "fileno",
    "flush",
    "isatty",
    "open",
    "read",
    "readable",
    "readinto",
    "readline",
    "readlines",
    "seek",
    "seekable",
    "tell",
    "truncate",
    "writable",
    "write",
    "writelines",
}


def _is_protocol_class_method(symbol, stmt):
    return (
        bool(_symbol_scope(symbol))
        and isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
        and _symbol_name(symbol) in _PROTOCOL_CLASS_METHOD_NAMES
    )


_ENUM_BASE_NAMES = {"Enum", "IntEnum", "Flag", "IntFlag", "StrEnum"}

_MAPPING_BASE_NAMES = {
    "Mapping",
    "MutableMapping",
    "dict",
    "OrderedDict",
    "DictMixin",
    "UserDict",
}

_MAPPING_PROTOCOL_METHOD_NAMES = {
    "clear",
    "copy",
    "get",
    "items",
    "keys",
    "pop",
    "popitem",
    "setdefault",
    "update",
    "values",
}


def _base_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    if isinstance(node, ast.Call):
        return _base_name(node.func)
    return None


def _collect_enum_class_scopes(tree):
    enum_scopes = set()

    def walk_body(body, scope_parts=()):
        for stmt in body:
            if isinstance(stmt, ast.ClassDef):
                class_scope = _scope_label(scope_parts + (stmt.name,))
                if any(_base_name(base) in _ENUM_BASE_NAMES for base in stmt.bases):
                    enum_scopes.add(class_scope)
                walk_body(stmt.body, scope_parts + (stmt.name,))
            else:
                for child_list in _get_import_executing_child_lists(stmt):
                    walk_body(child_list, scope_parts)

    walk_body(tree.body)
    return enum_scopes


def _collect_mapping_like_class_scopes(tree):
    mapping_scopes = set()

    def walk_body(body, scope_parts=()):
        for stmt in body:
            if isinstance(stmt, ast.ClassDef):
                class_scope = _scope_label(scope_parts + (stmt.name,))
                base_names = {_base_name(base) for base in stmt.bases}
                if base_names & _MAPPING_BASE_NAMES:
                    mapping_scopes.add(class_scope)
                walk_body(stmt.body, scope_parts + (stmt.name,))
            else:
                for child_list in _get_import_executing_child_lists(stmt):
                    walk_body(child_list, scope_parts)

    walk_body(tree.body)
    return mapping_scopes


def _is_mapping_protocol_class_method(symbol, stmt, mapping_class_scopes):
    return (
        _symbol_scope(symbol) in mapping_class_scopes
        and isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
        and _symbol_name(symbol) in _MAPPING_PROTOCOL_METHOD_NAMES
    )


def _is_enum_class_member(symbol, enum_class_scopes):
    scope = _symbol_scope(symbol)
    return bool(scope) and scope in enum_class_scopes


def _is_enum_class_definition(symbol, enum_class_scopes):
    return _symbol_display(symbol) in enum_class_scopes


def _is_enum_protected_candidate(symbol, stmt, enum_class_scopes):
    if _is_enum_class_definition(symbol, enum_class_scopes):
        return True
    if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
        return _is_enum_class_member(symbol, enum_class_scopes)
    return False


def _is_package_init_star_import(filepath, name, stmt):
    return (
        name == "*"
        and isinstance(stmt, ast.ImportFrom)
        and os.path.basename(filepath) == "__init__.py"
    )


def _bundle_contains_enum_class(bundle_names, enum_class_scopes):
    return any(_is_enum_class_definition(symbol, enum_class_scopes) for symbol in bundle_names or set())


def _scope_label(scope_parts):
    return ".".join(scope_parts) if scope_parts else ""


def _is_graph_symbol(value):
    return isinstance(value, tuple) and len(value) == 3


def _graph_symbol(module, scope, name):
    return (module, scope or "", name)


def _graph_module(value):
    if _is_graph_symbol(value):
        return value[0]
    return value[0] if isinstance(value, tuple) and len(value) >= 2 else None


def _graph_scope(value):
    if _is_graph_symbol(value):
        return value[1] or ""
    return ""


def _graph_name(value):
    if _is_graph_symbol(value):
        return value[2]
    return value[1] if isinstance(value, tuple) and len(value) >= 2 else None


def _graph_sort_key(value):
    return (str(_graph_module(value)), str(_graph_scope(value)), str(_graph_name(value)))


def _graph_display(value):
    module = _graph_module(value)
    scope = _graph_scope(value)
    name = _graph_name(value)
    return f"{module}:{scope}.{name}" if scope else f"{module}.{name}"


def _failure_cache_key(filepath, stmt, symbol):
    name = _symbol_name(symbol)
    if name == "*" and isinstance(stmt, ast.ImportFrom):
        return _star_cache_key(filepath, stmt)
    return (filepath, _symbol_scope(symbol), name)


def _cache_key_filepath(cache_key):
    return cache_key[0] if cache_key else None


def _cache_key_is_star(cache_key):
    return isinstance(cache_key, tuple) and len(cache_key) >= 2 and cache_key[1] == "*"


def _cache_key_scope(cache_key):
    if not isinstance(cache_key, tuple):
        return ""
    if _cache_key_is_star(cache_key):
        return ""
    if len(cache_key) >= 3:
        return cache_key[1] or ""
    return ""


def _cache_key_name(cache_key):
    if not isinstance(cache_key, tuple):
        return "?"
    if _cache_key_is_star(cache_key):
        return "*"
    if len(cache_key) >= 3:
        return cache_key[2]
    if len(cache_key) >= 2:
        return cache_key[1]
    return "?"


def _cache_key_symbol(cache_key):
    return (_cache_key_scope(cache_key), _cache_key_name(cache_key))


def _cache_key_display(cache_key):
    return _symbol_display(_cache_key_symbol(cache_key))

def _star_cache_key(filepath, stmt):
    """Build a unique, stable cache_key for an ``from X import *`` statement.

    Uses ``stmt.module`` + ``stmt.level`` instead of line number, which shifts
    as the file is rewritten during trimming.  For non-star names the regular
    ``(filepath, name)`` 2-tuple is used.
    """
    return (filepath, "*", stmt.module or "", stmt.level)


def _build_unified_def_use(tree):
    """
    Build a scope-aware cross-scope def-use map spanning import-executed statements.

    Returns:
      def_names: dict[int, set[(scope, name)]]
      use_stmts: dict[(scope, name), set[int]]
      stmt_location: dict[int, tuple]
      all_stmts: dict[int, ast.AST]
      class_body_sids: set[int]
    """
    parent_map = _build_parent_map(tree)

    all_stmts = {}
    stmt_location = {}
    stmt_id_set = set()
    class_body_sids = set()
    stmt_scopes = {}
    class_body_scopes = set()

    def _collect(stmt_list, scope_parts=(), inside_class=False):
        scope = _scope_label(scope_parts)
        for i, stmt in enumerate(stmt_list):
            sid = id(stmt)
            all_stmts[sid] = stmt
            stmt_location[sid] = (stmt_list, i)
            stmt_id_set.add(sid)
            stmt_scopes[sid] = scope
            if inside_class:
                class_body_sids.add(sid)
            if isinstance(stmt, ast.ClassDef):
                class_scope = _scope_label(scope_parts + (stmt.name,))
                class_body_scopes.add(class_scope)
            for child_list in _get_import_executing_child_lists(stmt):
                is_class_body = isinstance(stmt, ast.ClassDef) and child_list is stmt.body
                child_scope_parts = scope_parts + (stmt.name,) if is_class_body else scope_parts
                _collect(
                    child_list,
                    scope_parts=child_scope_parts,
                    inside_class=inside_class or is_class_body,
                )

    _collect(tree.body)

    def_names = {}
    raw_def_names = {}
    defined_symbols = set()
    for sid, stmt in all_stmts.items():
        scope = stmt_scopes.get(sid, "")
        raw_names = _names_defined_by_stmt(stmt)
        if not raw_names:
            continue
        raw_def_names[sid] = raw_names
        scoped = {_scoped_name(scope, name) for name in raw_names}
        def_names[sid] = scoped
        defined_symbols.update(scoped)

    def resolve_ref(name, scope):
        if not name:
            return _scoped_name(scope, name)
        parts = [part for part in (scope or "").split(".") if part]
        for idx in range(len(parts), -1, -1):
            candidate_scope = ".".join(parts[:idx])
            candidate = _scoped_name(candidate_scope, name)
            if candidate in defined_symbols:
                return candidate
        return _scoped_name(scope, name)

    use_stmts = {}

    class UseCollector(ast.NodeVisitor):
        def _enclosing_tracked(self, node):
            current = node
            while current is not None:
                if id(current) in stmt_id_set:
                    return current
                current = parent_map.get(current)
            return None

        def _note_use(self, symbol, enclosing):
            if enclosing is not None:
                use_stmts.setdefault(symbol, set()).add(id(enclosing))

        def visit_Name(self, node):
            if isinstance(node.ctx, (ast.Load, ast.Del)):
                enclosing = self._enclosing_tracked(node)
                if enclosing is not None:
                    scope = stmt_scopes.get(id(enclosing), "")
                    self._note_use(resolve_ref(node.id, scope), enclosing)
            self.generic_visit(node)

        def visit_Attribute(self, node):
            attrs = []
            cur = node
            while isinstance(cur, ast.Attribute):
                attrs.append(cur.attr)
                cur = cur.value
            attrs = list(reversed(attrs))
            enclosing = self._enclosing_tracked(node)
            scope = stmt_scopes.get(id(enclosing), "") if enclosing is not None else ""
            if isinstance(cur, ast.Name) and enclosing is not None:
                base_symbol = resolve_ref(cur.id, scope)
                self._note_use(base_symbol, enclosing)
                current_class_scope = _scope_label([part for part in base_symbol if part])
                resolved_chain = bool(current_class_scope in class_body_scopes)
                for idx, attr_name in enumerate(attrs):
                    if not resolved_chain:
                        self._note_use(resolve_ref(attr_name, scope), enclosing)
                        continue
                    candidate = _scoped_name(current_class_scope, attr_name)
                    if candidate in defined_symbols:
                        self._note_use(candidate, enclosing)
                        next_scope = f"{current_class_scope}.{attr_name}" if current_class_scope else attr_name
                        if idx < len(attrs) - 1 and next_scope in class_body_scopes:
                            current_class_scope = next_scope
                            continue
                        resolved_chain = idx == len(attrs) - 1
                    else:
                        resolved_chain = False
                        self._note_use(resolve_ref(attr_name, scope), enclosing)
            self.generic_visit(node)

        def visit_Constant(self, node):
            if isinstance(node.value, str):
                parent = parent_map.get(node)
                if isinstance(parent, (ast.List, ast.Tuple)):
                    grandparent = parent_map.get(parent)
                    if grandparent is not None:
                        is_all = False
                        if isinstance(grandparent, ast.Assign):
                            if (len(grandparent.targets) == 1
                                    and isinstance(grandparent.targets[0], ast.Name)
                                    and grandparent.targets[0].id == "__all__"):
                                is_all = True
                        elif isinstance(grandparent, ast.AugAssign):
                            if (isinstance(grandparent.target, ast.Name)
                                    and grandparent.target.id == "__all__"):
                                is_all = True
                        if is_all:
                            enclosing = self._enclosing_tracked(node)
                            if enclosing is not None:
                                scope = stmt_scopes.get(id(enclosing), "")
                                self._note_use(resolve_ref(node.value, scope), enclosing)
            self.generic_visit(node)

    collector = UseCollector()
    collector.visit(tree)
    return def_names, use_stmts, stmt_location, all_stmts, class_body_sids

def _collect_tracked_stmts_ordered(tree):
    """Collect all tracked statements in DFS tree-order (front-to-back)."""
    result = []
    def _visit(stmt_list):
        for stmt in stmt_list:
            result.append(stmt)
            for child_list in _get_import_executing_child_lists(stmt):
                _visit(child_list)
    _visit(tree.body)
    return result


def _compute_bundle(def_names, use_stmts, stmt_id):
    """
    Compute the atomic bundle for a declaration: stmt_id plus all stmts that
    use any name defined in the bundle (transitive closure).
    Works with integer stmt ids from _build_unified_def_use.
    """
    bundle = {stmt_id}
    names_in_bundle = set(def_names.get(stmt_id, set()))
    changed = True
    while changed:
        changed = False
        for n in list(names_in_bundle):
            for sid in use_stmts.get(n, set()):
                if sid not in bundle:
                    bundle.add(sid)
                    names_in_bundle |= def_names.get(sid, set())
                    changed = True
    return bundle


def _compute_name_bundle(name, def_names, use_stmts):
    """
    Compute transitive closure for a scoped symbol.

    ``name`` may be either legacy bare name or ``(scope, name)``.  New HDD
    callers pass scoped symbols so same-named definitions in different class
    bodies do not share a bundle.
    """
    start_symbol = _coerce_scoped_name(name)
    bundle_stmts = set()
    bundle_names = {start_symbol}
    changed = True
    while changed:
        changed = False
        for symbol in list(bundle_names):
            for sid in use_stmts.get(symbol, set()):
                if sid not in bundle_stmts:
                    bundle_stmts.add(sid)
                    new_names = def_names.get(sid, set()) - bundle_names
                    if new_names:
                        bundle_names |= new_names
                        changed = True
    return bundle_stmts, bundle_names

def _apply_name_bundle_removal(tree, starting_name, bundle_stmts, bundle_names,
                                def_names, stmt_location, all_stmts,
                                target_sid=None, class_body_sids=None,
                                allow_class_body_non_import=False):
    """Apply a scoped per-symbol bundle removal."""
    bundle_symbols = {_coerce_scoped_name(symbol) for symbol in (bundle_names or set())}
    bundle_raw_names = _raw_names_for_syntax(bundle_symbols)

    user_sids = set(bundle_stmts)
    definer_sids = set()
    for sid, names in def_names.items():
        if sid in user_sids:
            continue
        for symbol in names:
            if symbol not in bundle_symbols:
                continue
            if _symbol_name(symbol) == "*" and target_sid is not None and sid != target_sid:
                continue
            definer_sids.add(sid)
            break

    all_target_sids = user_sids | definer_sids
    modified = False

    for sid in all_target_sids:
        loc = stmt_location.get(sid)
        if loc is None:
            continue
        if class_body_sids and sid in class_body_sids and not allow_class_body_non_import:
            stmt_node = all_stmts.get(sid)
            if stmt_node is not None and not isinstance(stmt_node, (ast.Import, ast.ImportFrom)):
                continue
        parent_list, idx = loc
        stmt = parent_list[idx]
        if id(stmt) != sid:
            continue

        stmt_def_symbols = def_names.get(sid, set())
        stmt_remove_symbols = stmt_def_symbols & bundle_symbols
        stmt_remove_names = _raw_names_for_syntax(stmt_remove_symbols)

        if sid in user_sids:
            if _is_all_stmt(stmt) and bundle_raw_names:
                filtered = _filter_all_strings(stmt, bundle_raw_names)
                if filtered is not None:
                    parent_list[idx] = filtered
                else:
                    parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
            else:
                parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
            modified = True

        else:
            if isinstance(stmt, ast.Import):
                keep = [a for a in stmt.names
                        if (a.asname or a.name.split(".")[0]) not in stmt_remove_names]
                if keep:
                    stmt.names[:] = keep
                else:
                    parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
                modified = True
            elif isinstance(stmt, ast.ImportFrom):
                keep = [a for a in stmt.names
                        if (a.asname or a.name) not in stmt_remove_names]
                if keep:
                    stmt.names[:] = keep
                else:
                    parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
                modified = True
            else:
                if stmt_def_symbols and stmt_def_symbols <= bundle_symbols:
                    parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
                    modified = True

    ast.fix_missing_locations(tree)
    return modified

def _is_placeholder_stmt(node):
    """True if node is already a safe placeholder (Pass or x = None)."""
    if isinstance(node, ast.Pass):
        return True
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        t = node.targets[0]
        if isinstance(t, ast.Name) and isinstance(node.value, ast.Constant):
            if node.value.value is None:
                return True
    return False


def _replace_stmt_with_safe_placeholder(node):
    """
    Return a safe replacement for a module-level stmt: Pass for most,
    or Assign(target=Name, value=Constant(None)) for single-name Assign
    that currently has a non-None value (so we avoid NameError).
    Already-placeholder stmts (Pass or x=None) become Pass to allow removal.
    Does not mutate node; returns new node.
    """
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        t = node.targets[0]
        if isinstance(t, ast.Name):
            if _is_placeholder_stmt(node):
                new = ast.Pass()
                ast.copy_location(new, node)
                return new
            new = ast.Assign(
                targets=[ast.Name(id=t.id, ctx=ast.Store())],
                value=ast.Constant(value=None),
            )
            ast.copy_location(new, node)
            return new
        if isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) for e in t.elts):
            new = ast.Pass()
            ast.copy_location(new, node)
            return new
    # ClassDef, FunctionDef, Import, ImportFrom, Expr, etc.
    new = ast.Pass()
    ast.copy_location(new, node)
    return new


def _is_all_stmt(stmt):
    """Check if stmt is __all__ = [...] or __all__ += [...]."""
    if isinstance(stmt, ast.Assign):
        return (len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
                and stmt.targets[0].id == "__all__"
                and isinstance(stmt.value, (ast.List, ast.Tuple)))
    if isinstance(stmt, ast.AugAssign):
        return (isinstance(stmt.target, ast.Name)
                and stmt.target.id == "__all__"
                and isinstance(stmt.value, (ast.List, ast.Tuple)))
    return False


def _filter_all_strings(stmt, names_to_remove):
    """Remove specific strings from an __all__ stmt, preserving __all__ itself.

    ``__all__`` is public API metadata, not a primary dead-code candidate.  When
    all exported names are filtered, keep an empty list/tuple rather than
    replacing the assignment with ``__all__ = None``.
    """
    elts = stmt.value.elts if isinstance(stmt, ast.Assign) else stmt.value.elts
    new_elts = [
        e for e in elts
        if not (isinstance(e, ast.Constant) and isinstance(e.value, str)
                and e.value in names_to_remove)
    ]
    new_stmt = copy.deepcopy(stmt)
    new_stmt.value.elts = new_elts
    return new_stmt


def _import_desc(stmt, name):
    """Describe an import stmt concisely for logging."""
    if isinstance(stmt, ast.ImportFrom):
        return f"from {stmt.module} import ..."
    elif isinstance(stmt, ast.Import):
        return f"import {name.split('.')[0]}"
    else:
        return type(stmt).__name__


def _name_imported_in_file(filepath, name):
    """Check whether a .py file currently imports 'name' (reads disk)."""
    try:
        with open(filepath) as f:
            tree = ast.parse(f.read())
    except Exception:
        return False
    for stmt in ast.walk(tree):
        if isinstance(stmt, ast.ImportFrom):
            if any((a.asname or a.name) == name for a in stmt.names):
                return True
        elif isinstance(stmt, ast.Import):
            if any(a.name.split(".")[0] == name for a in stmt.names):
                return True
    return False


def _apply_unified_bundle_replacement(tree, bundle, def_names, stmt_location, all_stmts):
    """
    Mutate tree: replace each statement in bundle with safe placeholder.
    Handles statements at ANY nesting level (tree.body, If.body, ClassDef.body, etc).
    For __all__ stmts, filters out strings matching removed names instead of full replacement.
    Caller must call ast.fix_missing_locations(tree) afterwards (done internally).
    """
    # Collect all names being removed (for __all__ filtering)
    all_removed_names = set()
    for sid in bundle:
        stmt = all_stmts.get(sid)
        if stmt is not None and not _is_all_stmt(stmt):
            all_removed_names |= def_names.get(sid, set())

    for sid in bundle:
        stmt = all_stmts.get(sid)
        if stmt is None:
            continue
        loc = stmt_location.get(sid)
        if loc is None:
            continue
        parent_list, idx = loc

        if all_removed_names and _is_all_stmt(stmt):
            filtered = _filter_all_strings(stmt, all_removed_names)
            if filtered is not None:
                parent_list[idx] = filtered
            else:
                parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)
        else:
            parent_list[idx] = _replace_stmt_with_safe_placeholder(stmt)

    ast.fix_missing_locations(tree)


def _get_import_executing_child_lists(node):
    """Return child statement-lists of compound nodes that execute at import time.

    Includes: If, For, While, With, Try (body/orelse/finalbody, NOT handlers), ClassDef.
    Excludes: FunctionDef, AsyncFunctionDef (not executed at import time).
    """
    lists = []
    if isinstance(node, ast.If):
        lists.append(node.body)
        lists.append(node.orelse)
    elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
        lists.append(node.body)
        lists.append(node.orelse)
    elif isinstance(node, ast.Try):
        lists.append(node.body)
        lists.append(node.orelse)
        lists.append(node.finalbody)
        # Intentionally NOT including handler bodies — except blocks handle errors,
        # modifying them can silently suppress real failures (oracle false-pass risk).
    elif hasattr(ast, "TryStar") and isinstance(node, ast.TryStar):
        lists.append(node.body)
        lists.append(node.orelse)
        lists.append(node.finalbody)
    elif isinstance(node, (ast.With, ast.AsyncWith)):
        lists.append(node.body)
    elif isinstance(node, ast.ClassDef):
        lists.append(node.body)
    # FunctionDef / AsyncFunctionDef intentionally excluded.
    return lists


def _names_used_in_list(stmt_list):
    """Collect all Name(Load) and Attribute(Load) references in a statement list."""
    names = set()
    for stmt in stmt_list:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                names.add(node.id)
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                names.add(node.value.id)
    return names


def _append_stage_marker(filepath):
    """Append a '# DA-HDD done' marker as the last meaningful line if not already present."""
    append_stage_marker_to_file(filepath, "DA-HDD")


def _valid_name_dep_node(node):
    return bool(_graph_module(node) and _graph_name(node) and _graph_name(node) != "*")


def _add_name_dep_edge(dependents, edge_types, nodes, dependency, dependent, edge_type):
    if not (_valid_name_dep_node(dependency) and _valid_name_dep_node(dependent)):
        return
    dependency = _graph_symbol(_graph_module(dependency), _graph_scope(dependency), _graph_name(dependency))
    dependent = _graph_symbol(_graph_module(dependent), _graph_scope(dependent), _graph_name(dependent))
    if dependency == dependent:
        return
    nodes.add(dependency)
    nodes.add(dependent)
    dependents.setdefault(dependency, set()).add(dependent)
    edge_types.setdefault((dependency, dependent), set()).add(edge_type)


def _scopes_by_name_from_def_names(def_names):
    scopes = {}
    for symbols in def_names.values():
        for scope, name in symbols:
            if name and name != "*":
                scopes.setdefault(name, set()).add(scope or "")
    return scopes


def _graph_nodes_for_name(module, scopes_by_name, name, *, module_attr_only=False):
    if not module or not name or name == "*":
        return set()
    scopes = set(scopes_by_name.get(name, set()))
    if module_attr_only:
        if "" in scopes:
            return {_graph_symbol(module, "", name)}
        if not scopes:
            return {_graph_symbol(module, "", name)}
        return set()
    if scopes:
        return {_graph_symbol(module, scope, name) for scope in scopes}
    return {_graph_symbol(module, "", name)}


def _module_scoped_def_use(info):
    try:
        return _build_unified_def_use(info.tree)
    except Exception:
        return {}, {}, {}, {}, set()


def build_name_dependents_from_symbol_graph(symbol_graph):
    """Build a scope-aware reverse dependency graph from LibrarySymbolGraph.

    Internal graph nodes are structured as ``(module, scope, name)``.  The
    scope is lookup context, not part of the name string; module-level bindings
    use the empty scope.
    """
    dependents = {}
    edge_types = {}
    nodes = set()
    if not symbol_graph:
        return dependents, edge_types, nodes

    scoped_by_module = {}
    defuse_by_module = {}
    for mod_name, info in sorted(symbol_graph.module_infos.items()):
        def_names, use_stmts, _stmt_location, _all_stmts, _class_body_sids = _module_scoped_def_use(info)
        defuse_by_module[mod_name] = (def_names, use_stmts)
        scopes_by_name = _scopes_by_name_from_def_names(def_names)
        scoped_by_module[mod_name] = scopes_by_name
        for name in sorted(set(info.providers) | set(info.symbols) | set(scopes_by_name)):
            for node in _graph_nodes_for_name(mod_name, scopes_by_name, name):
                nodes.add(node)

    for mod_name, info in sorted(symbol_graph.module_infos.items()):
        def_names, use_stmts = defuse_by_module.get(mod_name, ({}, {}))
        defined_symbols = {symbol for symbols in def_names.values() for symbol in symbols}

        # Scope-aware local references, including class-body/method references.
        for dependency_symbol, user_sids in sorted(use_stmts.items(), key=lambda item: _symbol_sort_key(item[0])):
            dependency_symbol = _coerce_scoped_name(dependency_symbol)
            if dependency_symbol not in defined_symbols:
                continue
            dep_node = _graph_symbol(mod_name, _symbol_scope(dependency_symbol), _symbol_name(dependency_symbol))
            for sid in sorted(user_sids):
                for dependent_symbol in sorted(def_names.get(sid, set()), key=_symbol_sort_key):
                    dependent_symbol = _coerce_scoped_name(dependent_symbol)
                    dependent_node = _graph_symbol(
                        mod_name, _symbol_scope(dependent_symbol), _symbol_name(dependent_symbol)
                    )
                    _add_name_dep_edge(
                        dependents,
                        edge_types,
                        nodes,
                        dep_node,
                        dependent_node,
                        "local-ref",
                    )
                    if _symbol_scope(dependency_symbol) and _symbol_scope(dependency_symbol) == _symbol_scope(dependent_symbol):
                        _add_name_dep_edge(
                            dependents, edge_types, nodes, dep_node, dependent_node, "class-member"
                        )
                    elif _symbol_scope(dependency_symbol):
                        _add_name_dep_edge(
                            dependents, edge_types, nodes, dep_node, dependent_node, "class-attr"
                        )

        # Proven module-alias attribute references are cross-module dependencies.
        for sym_name, record in sorted(info.symbols.items()):
            dependent_nodes = _graph_nodes_for_name(mod_name, scoped_by_module.get(mod_name, {}), sym_name)
            for provider_mod, provider_name in sorted(getattr(record, "external_refs", set())):
                provider_nodes = _graph_nodes_for_name(
                    provider_mod,
                    scoped_by_module.get(provider_mod, {}),
                    provider_name,
                    module_attr_only=True,
                )
                for provider_node in provider_nodes:
                    for dependent_node in dependent_nodes:
                        _add_name_dep_edge(
                            dependents,
                            edge_types,
                            nodes,
                            provider_node,
                            dependent_node,
                            "module-attr",
                        )

        # Scoped module-alias attribute references cover class-body aliases,
        # e.g. ``class A: import numpy as np; x = np.array(...)``.
        for dependent_symbol, refs in sorted(getattr(info, "scoped_external_refs", {}).items()):
            dependent_scope, dependent_name = _coerce_scoped_name(dependent_symbol)
            dependent_node = _graph_symbol(mod_name, dependent_scope, dependent_name)
            for provider_mod, provider_name in sorted(refs):
                provider_nodes = _graph_nodes_for_name(
                    provider_mod,
                    scoped_by_module.get(provider_mod, {}),
                    provider_name,
                    module_attr_only=True,
                )
                for provider_node in provider_nodes:
                    _add_name_dep_edge(
                        dependents,
                        edge_types,
                        nodes,
                        provider_node,
                        dependent_node,
                        "module-attr",
                    )

        # Imported class member references, e.g. ``from shapes import Circle``
        # followed by ``Circle.area()`` in this module.
        for sym_name, record in sorted(info.symbols.items()):
            dependent_nodes = _graph_nodes_for_name(mod_name, scoped_by_module.get(mod_name, {}), sym_name)
            for provider_mod, class_name, member_name in sorted(
                getattr(record, "imported_class_member_refs", set())
            ):
                provider_node = _graph_symbol(provider_mod, class_name, member_name)
                for dependent_node in dependent_nodes:
                    _add_name_dep_edge(
                        dependents,
                        edge_types,
                        nodes,
                        provider_node,
                        dependent_node,
                        "imported-class-member",
                    )

        # Future annotation dependencies are keyed by scoped dependent symbol.
        for dependent_symbol, dependency_symbols in sorted(getattr(info, "annotation_refs", {}).items()):
            dependent_scope, dependent_name = _coerce_scoped_name(dependent_symbol)
            dependent_node = _graph_symbol(mod_name, dependent_scope, dependent_name)
            for dependency_symbol in sorted(dependency_symbols):
                dependency_scope, dependency_name = _coerce_scoped_name(dependency_symbol)
                _add_name_dep_edge(
                    dependents,
                    edge_types,
                    nodes,
                    _graph_symbol(mod_name, dependency_scope, dependency_name),
                    dependent_node,
                    "annotation",
                )

    return dependents, edge_types, nodes


def build_unified_name_dependents(symbol_graph, cross_imports=None):
    """Build the unified scope-aware blocker graph.

    Edges are binding dependencies:
      dependency (module, scope, name) -> dependent (module, scope, name)

    The scope field is context used for resolution; it is never folded into the
    symbol name. Cross-file imports discovered by LibrarySymbolGraph are treated
    as first-class static-import edges; caller-supplied cross_imports are merged
    on top to reflect the current HDD-edited source.
    """
    dependents, edge_types, nodes = build_name_dependents_from_symbol_graph(symbol_graph)
    scoped_by_module = {}
    if symbol_graph:
        for mod_name, info in sorted(symbol_graph.module_infos.items()):
            def_names, _use_stmts, _stmt_location, _all_stmts, _class_body_sids = _module_scoped_def_use(info)
            scoped_by_module[mod_name] = _scopes_by_name_from_def_names(def_names)

    merged_cross_imports = {}

    def _merge_cross_imports(source):
        for target_mod, importer_map in sorted((source or {}).items()):
            for importer_mod, source_to_locals in sorted(importer_map.items()):
                for source_name, local_symbols in sorted(source_to_locals.items()):
                    bucket = (
                        merged_cross_imports
                        .setdefault(target_mod, {})
                        .setdefault(importer_mod, {})
                        .setdefault(source_name, set())
                    )
                    bucket.update({_coerce_scoped_name(symbol) for symbol in local_symbols})

    if symbol_graph is not None:
        _merge_cross_imports(getattr(symbol_graph, "cross_imports", {}))
    _merge_cross_imports(cross_imports)

    for target_mod, importer_map in sorted(merged_cross_imports.items()):
        for importer_mod, source_to_locals in sorted(importer_map.items()):
            for source_name, local_symbols in sorted(source_to_locals.items()):
                if source_name == "*":
                    continue
                source_nodes = _graph_nodes_for_name(
                    target_mod,
                    scoped_by_module.get(target_mod, {}),
                    source_name,
                    module_attr_only=True,
                )
                for local_symbol in sorted(local_symbols, key=_symbol_sort_key):
                    local_scope, local_name = _coerce_scoped_name(local_symbol)
                    if local_name == "*":
                        continue
                    local_node = _graph_symbol(importer_mod, local_scope, local_name)
                    for source_node in source_nodes:
                        _add_name_dep_edge(
                            dependents,
                            edge_types,
                            nodes,
                            source_node,
                            local_node,
                            "static-import",
                        )
    return dependents, edge_types, nodes


class HDDController:
    MAX_NODE_TRIALS_PER_FILE = 40
    def __init__(self, target_script, library_paths, output_dir=None, protected_files=None,
                 symbol_graph=None, risk_profile=None, strategy="auto"):
        self.logger = logging.getLogger("AutoTrimmer")
        self.target_script = target_script
        self.library_paths = sorted(os.path.abspath(lp) for lp in library_paths)
        self.backup_paths = [lp + ".bak" for lp in self.library_paths]
        self.protected_files = {os.path.abspath(path) for path in (protected_files or set())}
        self._symbol_graph = symbol_graph
        self._risk_profile = risk_profile
        self._strategy = (strategy or "auto").strip().lower()
        if self._strategy not in {"auto", "aggressive", "conservative"}:
            self._strategy = "auto"
        self._checkpoint_validation_failed = False
        self._target_dir = os.path.abspath(output_dir or os.path.dirname(target_script))
        self._golden_cache: str | None = None  # cached golden stdout, passed via env to avoid disk I/O
        self._checkpoint_dir: str | None = None  # last successful checkpoint directory
        self._checkpoint_generation = 0
        self._last_oracle_error = None
        self._oracle_case_list_logged = False
        self._last_failure_meta = {
            "failure_class": "",
            "should_block": True,
            "failed_case_name": "",
            "failed_exception_type": "",
            "failed_trace_file_line": "",
        }
        # Blocker-based failure cache
        self._failure_entries: dict[tuple, dict] = {}  # cache_key -> {blockers, filepath}
        self._blocked_by: dict[str, set[tuple]] = {}   # blocker_id -> {cache_key}
        self._cross_imports: dict[str, dict] = {}      # {target_mod: {importer: {source_name: {local_names}}}}
        self._name_dependents_cache: dict | None = None  # dependency -> dependents, built lazily
        self._name_dependent_edge_types: dict | None = None
        self._name_dependent_nodes: set | None = None
        self._dirty_files: set[str] = set()            # files to re-visit after wake-up
        self._woke_names: dict[str, set[str]] = {}     # filepath → {names} to retry (fast path)
        self._zero_final_swept_keys: set[tuple] = set()
        self._import_cache: dict[str, set] = {}         # filepath→{imported names}, cleared per prune cycle
        self._import_edge_cache: dict[str, set] = {}    # filepath→{(target, source, local)}, cleared per prune cycle
        self._module_attr_ref_cache: dict[str, dict] = {} # filepath→{defined name: {(module, attr)}}
        self._annotation_ref_cache: dict[str, dict] = {}   # filepath→{defined name: {annotation deps}}
        self._scoped_symbol_cache: dict[str, dict] = {}     # filepath→scope-aware import-time defs/refs
        self._module_name_cache: dict[str, str | None] = {} # filepath→resolved module name
        self._blocker_attribution_seen = {
            "dep": set(),
            "direct": set(),
            "oracle_guided": set(),
            "cycle": set(),
            "zero": set(),
        }
        self._blocker_graph_stats = {
            "cross_import_scanned_files": 0,
            "cross_import_edges": 0,
            "module_attr_edges": 0,
            "class_member_edges": 0,
            "class_attr_edges": 0,
            "annotation_edges": 0,
            "reexport_edges": 0,
        }
        self._zero_retry_stats = {
            "zero_downstream_true": 0,
            "zero_downstream_false": 0,
            "zero_downstream_retry_attempts": 0,
            "zero_isolated_skipped": 0,
            "zero_final_sweep_attempts": 0,
        }
        self._static_skip_stats = {
            "live_symbol_skips": 0,
            "predicted_failure_skips": 0,
        }
        self._static_predict_disabled = os.getenv("AUTO_TRIMMER_DISABLE_STATIC_PREDICT", "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        self._progress_version = 0                            # global oracle-verified progress version
        self._sweep_stagnation = 0                     # consecutive sweeps with no global progress
        self._sweep_last_progress_version = 0                     # progress version value at last sweep
        # Oracle run statistics for this HDDController instance (one inner trim pass).
        self._oracle_stats = {
            "attempts": 0,
            "pass_strict": 0,
            "fail_nonzero": 0,
            "timeouts": 0,
            "nonblocking_failures": 0,
            "external_wait_seconds": 0.0,
        }
        # Per-statement-type statistics for HDD pruning.
        # Keys are type codes (#N): {"#1": {"type": "Import", "attempts": N, "removed": N, "failed": N}, ...}
        self._stmt_type_stats: dict[str, dict] = {}
        # Per-library HDD timing. Detailed pruning is measured per processed
        # file; batch fast-prune time is attributed by candidate file count
        # because a single oracle validates a group of files together.
        self._library_timing_stats: dict[str, dict] = {}
        self.oracle_timeout_seconds = int(
            (os.environ.get("AUTO_TRIMMER_HDD_ORACLE_TIMEOUT_SECONDS") or "180").strip() or "180"
        )
        if self.oracle_timeout_seconds <= 0:
            self.oracle_timeout_seconds = 180
        self._package_roots = {}
        for lp in self.library_paths:
            base_dir = os.path.dirname(lp)
            if base_dir not in sys.path:
                sys.path.insert(0, base_dir)
            pkg_name = os.path.basename(lp)
            self._package_roots[pkg_name] = lp
            self._library_timing_bucket(lp)

        for lp, bp in zip(self.library_paths, self.backup_paths):
            if os.path.exists(lp):
                self._snapshot_python_sources(lp, bp)

    def _is_covered_load_name(self, filepath, name, scope=""):
        """Protect scoped names directly loaded by covered statements in the same module."""
        if self._symbol_graph is None:
            return False
        try:
            info = self._symbol_graph.get_module_info_by_path(filepath)
        except Exception:
            return False
        return bool(info and (scope or "", name) in getattr(info, "covered_stmt_scoped_refs", set()))

    def _is_target_root_export_name(self, filepath, name):
        """Protect API names directly used from the root package by the target.

        This is deliberately narrow: it protects only names like
        sympy.simplify in sympy/__init__.py, not
        transitive providers or high-fanout re-export modules.
        """
        if self._symbol_graph is None:
            return False
        try:
            info = self._symbol_graph.get_module_info_by_path(filepath)
        except Exception:
            return False
        if not info:
            return False
        target_usage = getattr(self._symbol_graph, "target_usage", {}) or {}
        attrs = target_usage.get(info.module_name)
        return bool(attrs and ("*" in attrs or name in attrs))

    def _should_skip_candidate_name(self, filepath, symbol):
        if self._strategy != "conservative":
            return ""
        symbol = _coerce_scoped_name(symbol)
        scope = _symbol_scope(symbol)
        name = _symbol_name(symbol)
        module = self._resolve_current_module_name(filepath)
        if module and self._symbol_graph is not None:
            try:
                if self._symbol_graph.is_live_symbol(module, name, scope):
                    self._static_skip_stats["live_symbol_skips"] += 1
                    suffix = f"{scope}.{name}" if scope else name
                    return f"live-symbol:{module}.{suffix}"
            except Exception:
                return ""
        return ""

    def _bundle_filters_all_export(self, bundle_stmts, all_stmts, removed_symbol):
        """Whether this bundle will remove removed_symbol from a static __all__ stmt."""
        removed_name = _symbol_name(removed_symbol)
        if not removed_name:
            return False
        for sid in bundle_stmts or set():
            stmt = all_stmts.get(sid)
            if not _is_all_stmt(stmt):
                continue
            elts = stmt.value.elts if isinstance(stmt, (ast.Assign, ast.AugAssign)) else []
            for elt in elts:
                if (
                    isinstance(elt, ast.Constant)
                    and isinstance(elt.value, str)
                    and elt.value == removed_name
                ):
                    return True
        return False

    def _filter_self_resolvable_bundle_blockers(
        self,
        filepath,
        blockers,
        blocker_origins,
        bundle_stmts,
        bundle_names,
        all_stmts,
    ):
        """Drop blockers that the same HDD bundle will repair, such as static __all__ strings."""
        module = self._resolve_current_module_name(filepath)
        if not module or not blockers:
            return set(blockers or set()), blocker_origins or {}
        bundle_symbols = {_coerce_scoped_name(symbol) for symbol in (bundle_names or set())}
        filtered_blockers = set()
        filtered_origins = {}
        for blocker in blockers:
            dep_mod, dep_scope, dep_name = self._parse_dep_blocker_full(blocker)
            origins = set((blocker_origins or {}).get(blocker, set()))
            self_resolvable = (
                dep_mod == module
                and (dep_scope or "") == ""
                and dep_name == "__all__"
                and origins
                and all(
                    origin_module == module
                    and _scoped_name(origin_scope or "", origin_name) in bundle_symbols
                    and self._bundle_filters_all_export(
                        bundle_stmts,
                        all_stmts,
                        _scoped_name(origin_scope or "", origin_name),
                    )
                    for origin_module, origin_scope, origin_name in origins
                )
            )
            if self_resolvable:
                continue
            filtered_blockers.add(blocker)
            if origins:
                filtered_origins[blocker] = origins
        return filtered_blockers, filtered_origins

    def _predict_static_bundle_removal_failure(
        self,
        filepath,
        stmt,
        primary_symbol,
        bundle_stmts,
        bundle_names,
        all_stmts,
    ):
        """Cache a no-oracle failure when bundle-external static blockers remain."""
        if self._static_predict_disabled:
            return False
        if self._symbol_graph is None:
            return False
        primary_symbol = _coerce_scoped_name(primary_symbol)
        name = _symbol_name(primary_symbol)
        if not name or name in {"__all__", "*"}:
            return False
        cache_key = _failure_cache_key(filepath, stmt, primary_symbol)
        blockers, blocker_origins = self._build_blockers_for_names(
            bundle_names,
            filepath,
            "",
            primary_name=primary_symbol,
            return_origins=True,
        )
        blockers, blocker_origins = self._filter_self_resolvable_bundle_blockers(
            filepath,
            blockers,
            blocker_origins,
            bundle_stmts,
            bundle_names,
            all_stmts,
        )
        if not blockers:
            return False
        self._cache_failure_entry(
            cache_key,
            blockers,
            filepath,
            blocker_origins=blocker_origins,
        )
        self._static_skip_stats["predicted_failure_skips"] += 1
        self.logger.info(
            "    [STATIC-PREDICT] Skipping '%s' in %s:%s without oracle "
            "(blockers=%s)",
            _symbol_display(primary_symbol),
            self._rel_path(filepath),
            getattr(stmt, "lineno", "?"),
            blockers,
        )
        return True

    def _is_conservative_strategy(self):
        return self._strategy == "conservative"

    def _allow_class_def_dd(self, filepath):
        return not self._is_conservative_strategy()

    def _allow_class_body_method_dd(self, filepath):
        if self._strategy == "aggressive":
            return True
        if self._is_conservative_strategy():
            return False
        if self._risk_profile is None:
            return False
        try:
            return bool(
                self._risk_profile.allow_method_dd_for_file(
                    filepath,
                    getattr(self._symbol_graph, "path_to_module", None),
                )
            )
        except Exception:
            return False

    def _disable_method_dd_for_file(self, filepath, reason):
        if self._risk_profile is None or self._symbol_graph is None:
            return
        module = getattr(self._symbol_graph, "path_to_module", {}).get(os.path.abspath(filepath))
        if not module:
            return
        info = getattr(self._risk_profile, "modules", {}).get(module)
        if not info or not getattr(info, "allow_method_dd", False):
            return
        info.allow_method_dd = False
        try:
            info.reasons.append("runtime_disable:" + str(reason))
        except Exception:
            pass
        self.logger.warning(
            "[RiskAnalyzer] disabling class-body method DD for %s after runtime risk: %s",
            module, reason
        )

    def _is_recursion_risk_failure(self):
        err = (self._last_oracle_error or "").lower()
        return "recursionerror" in err or "maximum recursion depth" in err

    def _snapshot_python_sources(self, src, dst):
        if os.path.exists(dst):
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            else:
                os.remove(dst)

        if os.path.isfile(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            return

        os.makedirs(dst, exist_ok=True)
        for root, dirs, files in os.walk(src):
            dirs.sort()
            files.sort()
            rel_root = os.path.relpath(root, src)
            dest_root = dst if rel_root == "." else os.path.join(dst, rel_root)
            os.makedirs(dest_root, exist_ok=True)
            for filename in files:
                if not filename.endswith(".py"):
                    continue
                shutil.copy2(os.path.join(root, filename), os.path.join(dest_root, filename))

    def _reset_oracle_stats(self) -> None:
        self._oracle_stats = {
            "attempts": 0,
            "pass_strict": 0,
            "fail_nonzero": 0,
            "timeouts": 0,
            "nonblocking_failures": 0,
            "external_wait_seconds": 0.0,
        }

    def get_oracle_stats(self) -> dict:
        """Snapshot of oracle counters for this HDD run (after prune returns)."""
        return dict(self._oracle_stats)

    def get_blocker_attribution_stats(self) -> dict:
        """Return unique candidate attribution and graph coverage statistics."""
        unique_candidates = set()
        attribution = {}
        for category, candidates in sorted(self._blocker_attribution_seen.items()):
            attribution[category] = len(candidates)
            unique_candidates.update(candidates)
        return {
            "candidate_attribution": {
                **attribution,
                "total_unique": len(unique_candidates),
            },
            "graph": dict(self._blocker_graph_stats),
            "zero_retry": dict(getattr(self, "_zero_retry_stats", {})),
            "static_skip": dict(getattr(self, "_static_skip_stats", {})),
        }

    def _write_blocker_attribution_report(self) -> None:
        report = self.get_blocker_attribution_stats()
        attribution = report["candidate_attribution"]
        graph = report["graph"]
        zero_retry = report.get("zero_retry", {})
        static_skip = report.get("static_skip", {})
        self.logger.info(
            "[BLOCKER-SUMMARY] unique=%d dep=%d direct=%d oracle_guided=%d cycle=%d zero=%d "
            "module_attr_edges=%d class_member_edges=%d class_attr_edges=%d "
            "annotation_edges=%d reexport_edges=%d scanned_files=%d cross_import_edges=%d",
            attribution["total_unique"],
            attribution["dep"],
            attribution.get("direct", 0),
            attribution.get("oracle_guided", 0),
            attribution["cycle"],
            attribution["zero"],
            graph["module_attr_edges"],
            graph.get("class_member_edges", 0),
            graph.get("class_attr_edges", 0),
            graph.get("annotation_edges", 0),
            graph.get("reexport_edges", 0),
            graph["cross_import_scanned_files"],
            graph["cross_import_edges"],
        )
        self.logger.info(
            "[ZERO-RETRY-SUMMARY] downstream_true=%d downstream_false=%d "
            "downstream_retries=%d isolated_skipped=%d final_sweep_attempts=%d",
            zero_retry.get("zero_downstream_true", 0),
            zero_retry.get("zero_downstream_false", 0),
            zero_retry.get("zero_downstream_retry_attempts", 0),
            zero_retry.get("zero_isolated_skipped", 0),
            zero_retry.get("zero_final_sweep_attempts", 0),
        )
        self.logger.info(
            "[STATIC-SKIP-SUMMARY] live_symbol_skips=%d predicted_failure_skips=%d",
            static_skip.get("live_symbol_skips", 0),
            static_skip.get("predicted_failure_skips", 0),
        )
        if not self._target_dir:
            return
        try:
            path = os.path.join(self._target_dir, "blocker_attribution_stats.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2, sort_keys=True)
            self.logger.info("[BLOCKER-SUMMARY] report written to %s", path)
        except Exception as exc:
            self.logger.warning("[BLOCKER-SUMMARY] failed to write report: %s", exc)

    def get_last_oracle_error(self) -> str:
        return self._last_oracle_error or ""

    def get_last_failure_metadata(self) -> dict:
        return dict(self._last_failure_meta)

    # ------------------------------------------------------------------
    # Per-statement-type statistics
    # ------------------------------------------------------------------

    @staticmethod
    def _stmt_type_code(stmt, name: str = "") -> str:
        """Map an AST statement to a type code (#N) matching ASTRewriter convention."""
        if isinstance(stmt, ast.Import):
            return "#1"
        if isinstance(stmt, ast.ImportFrom):
            if name == "*":
                return "#3"
            return "#2"
        if isinstance(stmt, ast.FunctionDef):
            return "#4"
        if isinstance(stmt, ast.AsyncFunctionDef):
            return "#5"
        if isinstance(stmt, ast.ClassDef):
            return "#6"
        if isinstance(stmt, ast.Assign) or isinstance(stmt, ast.AnnAssign):
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                if isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == "__all__":
                    return "#8"
            return "#7"
        if isinstance(stmt, ast.Expr):
            return "#11"
        return "#12"

    @staticmethod
    def _stmt_type_label(code: str) -> str:
        """Human-readable label for a type code."""
        return {
            "#1": "Import",
            "#2": "ImportFrom",
            "#3": "ImportFrom(*)",
            "#4": "FunctionDef",
            "#5": "AsyncFunctionDef",
            "#6": "ClassDef",
            "#7": "Assign",
            "#8": "__all__",
            "#11": "Expr",
            "#12": "Other",
            "#13": "StarExpansion(*)",
            "#99": "FastPrune(file)",
        }.get(code, code)

    def _record_stmt_attempt(self, stmt, removed: bool, name: str = ""):
        """Record per-statement-type attempt for statistics."""
        code = self._stmt_type_code(stmt, name)
        if code not in self._stmt_type_stats:
            self._stmt_type_stats[code] = {
                "type": self._stmt_type_label(code),
                "attempts": 0,
                "removed": 0,
                "failed": 0,
            }
        bucket = self._stmt_type_stats[code]
        bucket["attempts"] += 1
        bucket["removed" if removed else "failed"] += 1

    def _record_star_expansion(self, success: bool):
        """Record a star-import expansion attempt (separate from whole-removal #3)."""
        code = "#13"
        if code not in self._stmt_type_stats:
            self._stmt_type_stats[code] = {
                "type": "StarExpansion(*)",
                "attempts": 0,
                "removed": 0,
                "failed": 0,
            }
        bucket = self._stmt_type_stats[code]
        bucket["attempts"] += 1
        bucket["removed" if success else "failed"] += 1

    def get_stmt_type_stats(self) -> dict:
        """Return per-statement-type statistics after prune() completes."""
        return dict(self._stmt_type_stats)

    def _library_timing_bucket(self, library_path: str) -> dict:
        root = os.path.abspath(library_path)
        name = os.path.basename(root)
        if root.endswith(".py"):
            name = os.path.basename(root)
        bucket = self._library_timing_stats.setdefault(
            root,
            {
                "library": name,
                "root": root,
                "fast_prune_seconds": 0.0,
                "detailed_seconds": 0.0,
                "total_seconds": 0.0,
                "fast_prune_files": 0,
                "detailed_files": 0,
            },
        )
        return bucket

    def _library_root_for_file(self, filepath: str) -> str | None:
        path = os.path.abspath(filepath)
        best = None
        for root in self.library_paths:
            root_abs = os.path.abspath(root)
            if os.path.isfile(root_abs):
                matched = path == root_abs
            else:
                matched = path == root_abs or path.startswith(root_abs + os.sep)
            if matched and (best is None or len(root_abs) > len(best)):
                best = root_abs
        return best

    def _record_library_time(self, filepath: str, phase: str, elapsed: float, file_count: int = 0):
        root = self._library_root_for_file(filepath)
        if not root:
            return
        bucket = self._library_timing_bucket(root)
        elapsed = max(0.0, float(elapsed or 0.0))
        if phase == "fast_prune":
            bucket["fast_prune_seconds"] += elapsed
            bucket["fast_prune_files"] += int(file_count or 0)
        else:
            bucket["detailed_seconds"] += elapsed
            bucket["detailed_files"] += int(file_count or 0)
        bucket["total_seconds"] = bucket["fast_prune_seconds"] + bucket["detailed_seconds"]

    def _record_batch_fast_prune_time(self, files: list[str], elapsed: float):
        if not files:
            return
        by_root: dict[str, int] = {}
        for filepath in files:
            root = self._library_root_for_file(filepath)
            if root:
                by_root[root] = by_root.get(root, 0) + 1
        total_files = sum(by_root.values())
        if total_files <= 0:
            return
        for root, count in by_root.items():
            share = float(elapsed or 0.0) * (count / total_files)
            bucket = self._library_timing_bucket(root)
            bucket["fast_prune_seconds"] += share
            bucket["fast_prune_files"] += count
            bucket["total_seconds"] = bucket["fast_prune_seconds"] + bucket["detailed_seconds"]

    def get_library_timing_stats(self) -> dict:
        """Return per-library HDD timing statistics."""
        return {root: dict(stats) for root, stats in self._library_timing_stats.items()}

    def dump_library_timing_report(self) -> str:
        """Human-readable table of per-library HDD timing statistics."""
        rows = [
            stats for stats in self._library_timing_stats.values()
            if stats.get("total_seconds", 0.0) > 0
            or stats.get("fast_prune_files", 0) > 0
            or stats.get("detailed_files", 0) > 0
        ]
        rows.sort(key=lambda item: (-float(item.get("total_seconds", 0.0)), str(item.get("library", ""))))
        lines = ["\n=== HDD Per-Library Time Statistics ==="]
        lines.append("FastPrune batch time is attributed by candidate file count.")
        lines.append(
            f"{'Library':<28} {'Total(s)':>12} {'FastPrune(s)':>14} "
            f"{'Detailed(s)':>12} {'FastFiles':>10} {'DetailFiles':>11}"
        )
        lines.append("-" * 93)
        total = fast = detailed = 0.0
        fast_files = detail_files = 0
        for item in rows:
            total += float(item.get("total_seconds", 0.0))
            fast += float(item.get("fast_prune_seconds", 0.0))
            detailed += float(item.get("detailed_seconds", 0.0))
            fast_files += int(item.get("fast_prune_files", 0) or 0)
            detail_files += int(item.get("detailed_files", 0) or 0)
            lines.append(
                f"{str(item.get('library', '')):<28.28} "
                f"{float(item.get('total_seconds', 0.0)):>12.3f} "
                f"{float(item.get('fast_prune_seconds', 0.0)):>14.3f} "
                f"{float(item.get('detailed_seconds', 0.0)):>12.3f} "
                f"{int(item.get('fast_prune_files', 0) or 0):>10} "
                f"{int(item.get('detailed_files', 0) or 0):>11}"
            )
        lines.append("=" * 93)
        lines.append(
            f"{'TOTAL':<28} {total:>12.3f} {fast:>14.3f} "
            f"{detailed:>12.3f} {fast_files:>10} {detail_files:>11}"
        )
        return "\n".join(lines)

    def dump_stmt_type_report(self) -> str:
        """Human-readable table of statement-type statistics."""
        code_order = ["#1", "#2", "#3", "#13", "#4", "#5", "#6", "#7", "#8", "#11", "#12", "#99"]
        lines = ["\n=== HDD Statement-Type Statistics ==="]
        lines.append(f"{'#N':<5} {'Type':<20} {'Attempts':>10} {'Removed':>10} {'Failed':>10} {'Removal%':>10}")
        lines.append("-" * 67)
        for code in code_order:
            if code not in self._stmt_type_stats:
                continue
            s = self._stmt_type_stats[code]
            attempts = s["attempts"]
            removed = s["removed"]
            failed = s["failed"]
            pct = f"{100.0 * removed / attempts:.1f}" if attempts > 0 else "N/A"
            label = s.get("type", code)
            lines.append(f"{code:<5} {label:<20} {attempts:>10} {removed:>10} {failed:>10} {pct:>10}")
        # Total row
        total_a = sum(s["attempts"] for s in self._stmt_type_stats.values())
        total_r = sum(s["removed"] for s in self._stmt_type_stats.values())
        total_f = sum(s["failed"] for s in self._stmt_type_stats.values())
        pct = f"{100.0 * total_r / total_a:.1f}" if total_a > 0 else "N/A"
        lines.append("=" * 67)
        lines.append(f"{'':<5} {'TOTAL':<20} {total_a:>10} {total_r:>10} {total_f:>10} {pct:>10}")
        return "\n".join(lines)

    def _classify_oracle_failure(self, snippet: str, is_timeout: bool = False) -> dict:
        txt = (snippet or "").strip()
        if is_timeout:
            return {
                "failure_class": "stress_or_scale",
                "should_block": False,
                "failed_case_name": "",
                "failed_exception_type": "TimeoutExpired",
                "failed_trace_file_line": "",
            }

        exc = ""
        m_exc = re.search(r"\n([A-Za-z_][A-Za-z0-9_\.]*Error):", "\n" + txt)
        if m_exc:
            exc = m_exc.group(1)
        m_trace = re.search(r'File "([^"]+)", line (\d+)', txt)
        trace_loc = f'{m_trace.group(1)}:{m_trace.group(2)}' if m_trace else ""

        stress_markers = (
            "CompressionError",
            "input buffer",
            "larger than allowed",
            "out of memory",
            "MemoryError",
            "resource temporarily unavailable",
        )
        semantic_markers = (
            "SyntaxError",
            "IndentationError",
            "ImportError",
            "ModuleNotFoundError",
            "AttributeError",
            "NameError",
            "TypeError",
            "ValueError",
        )
        if any(k in txt for k in stress_markers):
            failure_class = "stress_or_scale"
            should_block = False
        elif any(k in txt for k in semantic_markers):
            failure_class = "syntax_or_semantic_break"
            should_block = True
        else:
            # Conservative default: unknown runtime failures still block.
            failure_class = "unknown"
            should_block = True

        failed_case_name = ""
        last_fail_line = None
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith("[AUTO_TRIM][FAIL] "):
                last_fail_line = s
        if last_fail_line:
            payload = last_fail_line[len("[AUTO_TRIM][FAIL] ") :].strip()
            try:
                o = json.loads(payload)
                failed_case_name = "idx={} name={} exc_type={}".format(
                    o.get("idx", ""),
                    o.get("name", ""),
                    o.get("exc_type", ""),
                )
                if o.get("exc_msg"):
                    failed_case_name += " exc_msg=" + str(o.get("exc_msg"))[:120]
            except (json.JSONDecodeError, TypeError, ValueError):
                failed_case_name = payload[:240]

        return {
            "failure_class": failure_class,
            "should_block": should_block,
            "failed_case_name": failed_case_name,
            "failed_exception_type": exc,
            "failed_trace_file_line": trace_loc,
        }

    def _restore(self):
        for lp, bp in zip(self.library_paths, self.backup_paths):
            if not os.path.exists(bp):
                continue
            if os.path.isfile(bp):
                shutil.copy2(bp, lp)
                continue
            for root, dirs, files in os.walk(bp):
                dirs.sort()
                files.sort()
                rel_root = os.path.relpath(root, bp)
                dest_root = lp if rel_root == "." else os.path.join(lp, rel_root)
                os.makedirs(dest_root, exist_ok=True)
                for filename in files:
                    shutil.copy2(os.path.join(root, filename), os.path.join(dest_root, filename))

    def _save_checkpoint(self):
        """Save current oracle-verified library state as a checkpoint.

        The controller is often constructed without an explicit output_dir; in
        that case _target_dir defaults to the directory of target_script. This
        gives final verification a real rollback point instead of falling all
        the way back to the original .bak snapshot.
        """
        cp_dir = os.path.join(self._target_dir, ".ckpt") if self._target_dir else None
        if not cp_dir:
            self.logger.warning("Checkpoint skipped: target directory is unavailable")
            return
        tmp_dir = cp_dir + ".tmp"
        try:
            if os.path.exists(tmp_dir):
                shutil.rmtree(tmp_dir)
            os.makedirs(tmp_dir, exist_ok=True)
            for lp in self.library_paths:
                base = os.path.basename(lp.rstrip(os.sep))
                dst = os.path.join(tmp_dir, base)
                self._snapshot_python_sources(lp, dst)
            if os.path.exists(cp_dir):
                shutil.rmtree(cp_dir)
            os.replace(tmp_dir, cp_dir)
        except Exception as e:
            self.logger.warning("Checkpoint save failed: %s", e, exc_info=True)
            try:
                if os.path.exists(tmp_dir):
                    shutil.rmtree(tmp_dir)
            except Exception:
                pass
            return
        self._checkpoint_dir = cp_dir
        self._checkpoint_generation += 1
        self.logger.info("Checkpoint saved #%d: %s", self._checkpoint_generation, cp_dir)

    def _restore_checkpoint(self) -> bool:
        """Restore from last checkpoint instead of .bak. Returns True if used."""
        cp_dir = self._checkpoint_dir
        fallback_cp = os.path.join(self._target_dir, ".ckpt") if self._target_dir else None
        if (not cp_dir or not os.path.exists(cp_dir)) and fallback_cp and os.path.exists(fallback_cp):
            cp_dir = fallback_cp
            self._checkpoint_dir = cp_dir
        if not cp_dir or not os.path.exists(cp_dir):
            self.logger.warning("No checkpoint available — falling back to .bak restore")
            self._restore()
            return False
        self.logger.info("Restoring from checkpoint: %s", cp_dir)
        for lp in self.library_paths:
            base = os.path.basename(lp.rstrip(os.sep))
            src = os.path.join(cp_dir, base)
            if not os.path.exists(src):
                continue
            if os.path.isfile(src):
                shutil.copy2(src, lp)
                continue
            for root, dirs, files in os.walk(src):
                dirs.sort()
                files.sort()
                rel_root = os.path.relpath(root, src)
                dest_root = lp if rel_root == "." else os.path.join(lp, rel_root)
                os.makedirs(dest_root, exist_ok=True)
                for filename in files:
                    shutil.copy2(os.path.join(root, filename), os.path.join(dest_root, filename))
        return True

    def _save_checkpoint_checked(self, reason: str = "") -> bool:
        """Save a checkpoint only after the current whole-library state passes oracle."""
        if self._test():
            self._save_checkpoint()
            return True
        self._checkpoint_validation_failed = True
        self.logger.error(
            "Checkpoint validation failed%s; restoring previous valid checkpoint.",
            f" ({reason})" if reason else "",
        )
        restored = self._restore_checkpoint()
        if restored:
            self.logger.info("Previous checkpoint restored after checkpoint validation failure.")
        return False

    def _log_oracle_case_failures(self, combined_text: str) -> None:
        """Log only testcase failure payloads from lambda_autotrim_entry.py ([AUTO_TRIM][FAIL])."""
        if not combined_text:
            return
        prefix = "[AUTO_TRIM][FAIL] "
        for line in combined_text.splitlines():
            s = line.strip()
            if s.startswith(prefix):
                self.logger.warning("HDD oracle testcase failure: %s", s[len(prefix) :].strip())

    def _test(self):
        self._last_oracle_error = None
        self._oracle_stats["attempts"] += 1
        try:
            script_dir = os.path.dirname(self.target_script)
            env = os.environ.copy()
            # Fix PYTHONHASHSEED so oracle is deterministic — without this,
            # fragile intermediate states can pass oracle on one hash seed
            # but fail on another, causing misleading "success" that later
            # triggers full rollback.
            env.setdefault("PYTHONHASHSEED", "0")
            # HDD edits source files many times per second. Disable bytecode
            # writes and isolate the pycache path so each oracle run executes
            # the current source instead of accepting stale timestamp-valid pyc.
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            with tempfile.TemporaryDirectory(prefix="autotrim_oracle_pycache_") as pycache_dir:
                env["PYTHONPYCACHEPREFIX"] = pycache_dir
                ret = subprocess.run(
                    [sys.executable, self.target_script],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                    timeout=self.oracle_timeout_seconds,
                    cwd=script_dir,
                    env=env,
                )
            out = (ret.stdout or b"").decode("utf-8", errors="replace")
            err = (ret.stderr or b"").decode("utf-8", errors="replace")
            snippet = (out + "\n" + err).strip()
            external_wait_seconds = parse_external_wait_seconds(snippet)
            if external_wait_seconds:
                self._oracle_stats["external_wait_seconds"] += external_wait_seconds

            # Surface the testcase list once per HDDController run (helps auditing).
            # Markers are on stderr; also check stdout for backwards compat.
            if not self._oracle_case_list_logged:
                for line in (err + "\n" + out).splitlines():
                    if "[AUTO_TRIM][CASES]" in line:
                        self.logger.info("HDD oracle testcase list: %s", line.strip())
                        self._oracle_case_list_logged = True
                        break

            # Parse framework markers from stderr only (stdout is pure handler output).
            self._log_oracle_case_failures(err)

            if ret.returncode != 0:
                self._oracle_stats["fail_nonzero"] += 1
                self._last_oracle_error = snippet[:5000]
                self._last_failure_meta = self._classify_oracle_failure(snippet, is_timeout=False)
                if not self._last_failure_meta.get("should_block", True):
                    self._oracle_stats["nonblocking_failures"] += 1
                fc = (self._last_failure_meta or {}).get("failed_case_name") or ""
                if fc:
                    self.logger.error("HDD oracle failed at testcase: %s", fc)
                self.logger.error(
                    f"HDD oracle run failed (code={ret.returncode}). Output snippet:\n{snippet[:2000]}"
                )
                return False

            # Parent-side golden comparison (like ltrim: compare full stdout in memory).
            # stdout contains only handler output (print + return), no framework markers.
            if self._golden_cache is None:
                self._golden_cache = out
            elif out != self._golden_cache:
                self._oracle_stats["fail_nonzero"] += 1
                self._last_oracle_error = "golden stdout mismatch"
                self._last_failure_meta = {
                    "failure_class": "GoldenMismatch",
                    "should_block": True,
                    "failed_case_name": "",
                    "failed_exception_type": "RuntimeError",
                    "failed_trace_file_line": "",
                }
                self.logger.error(
                    "HDD oracle: golden stdout mismatch (handler output changed)"
                )
                return False

            self._oracle_stats["pass_strict"] += 1
            self._last_failure_meta = {
                "failure_class": "",
                "should_block": True,
                "failed_case_name": "",
                "failed_exception_type": "",
                "failed_trace_file_line": "",
            }
            return True
        except subprocess.TimeoutExpired as e:
            partial = ""
            try:
                if e.stdout:
                    partial += (e.stdout or b"").decode("utf-8", errors="replace")
                if e.stderr:
                    partial += "\n" + (e.stderr or b"").decode("utf-8", errors="replace")
            except Exception:
                partial = ""
            if partial.strip():
                external_wait_seconds = parse_external_wait_seconds(partial)
                if external_wait_seconds:
                    self._oracle_stats["external_wait_seconds"] += external_wait_seconds
                self.logger.warning(
                    "HDD oracle timed out with partial output (last completed case timings may appear below)."
                )
                self._log_oracle_case_failures(partial)
            self._oracle_stats["timeouts"] += 1
            self._last_oracle_error = "timeout"
            self._last_failure_meta = self._classify_oracle_failure("timeout", is_timeout=True)
            if not self._last_failure_meta.get("should_block", True):
                self._oracle_stats["nonblocking_failures"] += 1
            self.logger.error(
                "HDD oracle run timed out (limit=%ds); treating as failure — prune trial will roll back.",
                self.oracle_timeout_seconds,
            )
            return False

    def prune(self, covered_files=None):
        self.logger.info("Starting HDD pruning (Fast + Detailed HDD, strategy=%s)...", self._strategy)
        self._reset_oracle_stats()

        if not self._test():
            if self._last_failure_meta.get("should_block", True):
                self.logger.error("Baseline test failed BEFORE HDD started! Restoring and aborting.")
                self._restore()
                return False
            self.logger.warning(
                "Baseline oracle reported non-blocking stress/scale failure (%s); skip HDD pruning for this pass. failed_case=%s",
                self._last_failure_meta.get("failure_class", "unknown"),
                self._last_failure_meta.get("failed_case_name") or "n/a",
            )
            return True


        files_to_process = []
        uncovered_files = []
        if isinstance(covered_files, dict):
            for fpath, lines in sorted(covered_files.items()):
                if any(fpath.startswith(lp) for lp in self.library_paths):
                    if lines:
                        files_to_process.append(fpath)
                    else:
                        uncovered_files.append(fpath)
        elif covered_files:
            files_to_process = [f for f in covered_files if any(f.startswith(lp) for lp in self.library_paths)]
        else:
            for lp in self.library_paths:
                for root, dirs, files in os.walk(lp):
                    dirs.sort()
                    files.sort()
                    if '/tests/' in root or '/testing/' in root or root.endswith('/tests') or root.endswith('/testing'):
                        continue
                    for file in files:
                        if file.endswith(".py"):
                            files_to_process.append(os.path.join(root, file))

        files_to_process = sorted(dict.fromkeys(files_to_process))
        uncovered_files = sorted(dict.fromkeys(uncovered_files))

        # Fast path: first try collapsing non-covered modules to `pass`.
        if uncovered_files:
            self.logger.info(f"HDD fast pass on {len(uncovered_files)} non-covered files.")
            fast_start = time.perf_counter()
            fast_pruned, fast_failed = self._batch_fast_prune_files(uncovered_files)
            self._record_batch_fast_prune_time(uncovered_files, time.perf_counter() - fast_start)
            # Write summary (relative paths) instead of per-file log
            if fast_pruned:
                if self._target_dir:
                    summary_path = os.path.join(self._target_dir, "fast_pruned_files.txt")
                else:
                    summary_path = os.path.join(os.path.dirname(uncovered_files[0]), "fast_pruned_files.txt") if uncovered_files else None
                if summary_path:
                    try:
                        with open(summary_path, "w") as f:
                            for fp in sorted(fast_pruned):
                                rel = os.path.relpath(fp, os.path.dirname(summary_path))
                                f.write(f"{rel}\n")
                        self.logger.info(f"  Fast-pruned {len(fast_pruned)} files → {summary_path}")
                    except Exception:
                        self.logger.info(f"  Fast-pruned {len(fast_pruned)} files (summary write failed)")
            else:
                self.logger.info(f"  Fast-pruned 0 files (all {len(fast_failed)} candidates restored)")
            if fast_failed:
                self.logger.info(f"  Fast-prune kept {len(fast_failed)} files (oracle rejected)")

        n_protected = sum(1 for f in files_to_process if os.path.abspath(f) in self.protected_files)
        self.logger.info(f"HDD detailed pruning will process {len(files_to_process)} covered files (including {n_protected} protected).")
        # Build blocker imports from every current source file. Uncovered
        # files that survived the fast pass can still import trimmed symbols.
        all_current_files = self._iter_current_library_py_files()
        self._build_cross_imports(all_current_files)
        # Worklist loop — successes in _wake_up_blocked may mark files
        # whose blockers were resolved as dirty, so re-visit them until
        # no more pending re-tries.  Each re-visit either removes at
        # least one name (finite total) or produces no further dirty
        # files (worklist dries up), so termination is guaranteed.
        self._dirty_files.clear()
        self._woke_names.clear()
        self._import_cache.clear()
        self._import_edge_cache.clear()
        self._module_attr_ref_cache.clear()
        self._annotation_ref_cache.clear()
        if hasattr(self, "_defined_cache"):
            self._defined_cache.clear()
        worklist = list(files_to_process)
        while True:
          while worklist:
            filepath = worklist.pop(0)
            if not os.path.exists(filepath):
                continue
            self._resolve_current_module_name(filepath)
            if is_startup_critical_file(filepath):
                continue
            # Allow HDD on protected files too (e.g. __init__.py can still be bundle-pruned).
            file_start = time.perf_counter()
            try:
                woke_names = self._woke_names.pop(filepath, None)
                if woke_names:
                    self._prune_file_retry_woke(filepath, woke_names)
                else:
                    self._prune_file(filepath)
            except (SyntaxError, OSError, RecursionError, MemoryError) as e:
                self.logger.error(
                    f"[DA-HDD] _prune_file crashed for {filepath}: {e}", exc_info=True
                )
            finally:
                self._record_library_time(filepath, "detailed", time.perf_counter() - file_start, file_count=1)
            # Enqueue any files that were dirtied during this file's processing
            dirty_files = sorted(self._dirty_files)
            self._dirty_files.clear()
            for dirty in dirty_files:
                if dirty not in worklist and dirty != filepath:
                    worklist.append(dirty)


          # Global fixed point reached — no more dirty files.
          # Some files may have completed before their downstream static blockers
          # were removed. Refresh cached blockers from disk and revisit those files.
          if self._sweep_unblocked_failures():
              dirty_files = sorted(self._dirty_files)
              self._dirty_files.clear()
              for dirty in dirty_files:
                  if dirty not in worklist:
                      worklist.append(dirty)
              continue

          # Try expanding remaining import * that failed as a whole,
          # so individual aliases can be pruned in subsequent rounds.
          # Process in topological order (leaf-first) so that dependencies
          # are expanded before the files that import from them.
          star_expanded = False
          dep_graph = self._build_star_import_dag()
          ordered_files = self._topo_sort_files(dep_graph)
          for filepath_star in ordered_files:
              if not os.path.exists(filepath_star):
                  continue
              try:
                  with open(filepath_star) as f:
                      tree_star = ast.parse(f.read())
              except Exception:
                  continue
              for stmt_star in ast.walk(tree_star):
                  if not isinstance(stmt_star, ast.ImportFrom):
                      continue
                  if not any(a.name == "*" for a in stmt_star.names):
                      continue
                  exports = self._candidate_exports_for_star_import(
                      stmt_star, filepath_star
                  )
                  if not exports:
                      continue
                  # Save original for rollback
                  orig_names = list(stmt_star.names)
                  stmt_star.names = [
                      ast.alias(name=n, asname=None) for n in exports
                  ]
                  ast.fix_missing_locations(tree_star)
                  star_start = time.perf_counter()
                  if self._write_tree(tree_star, filepath_star) and self._test():
                      self._record_library_time(
                          filepath_star,
                          "detailed",
                          time.perf_counter() - star_start,
                          file_count=0,
                      )
                      resolved = self._resolve_import_from_module(stmt_star, filepath_star)
                      self.logger.info(
                          f"  [DA-HDD-STAR] Expanded '*' into {len(exports)} "
                          f"explicit names: {resolved} in "
                          f"{os.path.basename(os.path.dirname(filepath_star))}/{os.path.basename(filepath_star)}"
                      )
                      self._record_star_expansion(True)
                      self._bump_progress_version(f"star expansion {os.path.basename(filepath_star)}")
                      # Invalidate ALL * cache entries for this file
                      for ck in list(self._failure_entries.keys()):
                          if ck[0] == filepath_star and ck[1] == "*":
                              self._invalidate_entry(ck)
                      # Star expansion creates new explicit import edges; rebuild
                      # the cross-import index so later unified blockers see them.
                      all_current_files = self._iter_current_library_py_files()
                      self._build_cross_imports(all_current_files)
                      star_expanded = True
                      worklist.append(filepath_star)
                  else:
                      self._record_library_time(
                          filepath_star,
                          "detailed",
                          time.perf_counter() - star_start,
                          file_count=0,
                      )
                      resolved = self._resolve_import_from_module(stmt_star, filepath_star)
                      self.logger.info(
                          f"  [DA-HDD-STAR] Expansion failed for '*' "
                          f"({resolved}) in "
                          f"{os.path.basename(os.path.dirname(filepath_star))}/{os.path.basename(filepath_star)} "
                          f"(tried {len(exports)} names), rolling back"
                      )
                      self._record_star_expansion(False)

                      stmt_star.names = orig_names
                      ast.fix_missing_locations(tree_star)
                      self._write_tree(tree_star, filepath_star)
              if star_expanded:
                  continue  # re-enter the worklist loop
          break  # no expansion — exit outer while True

        self._write_blocker_attribution_report()

        if not self._test():
            if self._last_failure_meta.get("should_block", True):
                self.logger.error("Final verification after HDD failed! HDD attempt will roll back at outer level.")
                return False
            else:
                self.logger.warning(
                    "Final verification reported non-blocking stress/scale failure (%s); keep current trim. failed_case=%s",
                    self._last_failure_meta.get("failure_class", "unknown"),
                    self._last_failure_meta.get("failed_case_name") or "n/a",
                )

        # Add #slimmer markers AFTER all files are processed (not per-file)
        for filepath in files_to_process:
            if not os.path.exists(filepath):
                continue
            _append_stage_marker(filepath)

        self.logger.info("HDD pruning completed successfully.")
        return True

    def _stmt_desc(self, node):
        """Short description of a stmt for logging."""
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            return f"{type(node).__name__}({node.name})"
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t = node.targets[0]
            if isinstance(t, ast.Name):
                return f"Assign({t.id})"
        if isinstance(node, ast.AnnAssign) and isinstance(getattr(node, "target", None), ast.Name):
            return f"AnnAssign({node.target.id})"
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return type(node).__name__
        return type(node).__name__

    # ------------------------------------------------------------------
    # DA-HDD: Unified cross-scope dependency-aware pruning
    # Build def-use once per round, scan front-to-back, tree-walk for apply
    # ------------------------------------------------------------------

    def _snapshot_by_walk(self, tree, bundle_ids):
        """Walk tree to snapshot all stmts whose id is in bundle_ids.
        Returns list of (parent_list, idx, original_node_ref).
        NOTE: No deepcopy — saves original reference so rollback restores
        the SAME object (same id()), keeping def-use table valid.
        Safe because _apply_by_walk replaces list elements (stmt_list[i]=new),
        never mutates the original node in place.
        """
        result = []
        bid_set = set(bundle_ids)
        def _visit(stmt_list):
            for i, stmt in enumerate(stmt_list):
                if id(stmt) in bid_set:
                    result.append((stmt_list, i, stmt))
                for child_list in _get_import_executing_child_lists(stmt):
                    _visit(child_list)
        _visit(tree.body)
        return result

    def _apply_by_walk(self, tree, bundle_ids, all_removed_names, def_names):
        """Walk tree and replace stmts whose id is in bundle_ids.

        For __all__ stmts: filter out names from OTHER stmts in the bundle,
        keeping only the remaining names. If nothing left, replace with pass.
        For all other stmts: replace with safe placeholder (pass / x = None).
        """
        bid_set = set(bundle_ids)
        def _visit(stmt_list):
            for i, stmt in enumerate(stmt_list):
                if id(stmt) in bid_set:
                    if _is_all_stmt(stmt):
                        # Only filter using names defined by OTHER stmts in bundle,
                        # NOT __all__'s own defined name ('__all__').
                        own_names = def_names.get(id(stmt), set())
                        filter_names = all_removed_names - own_names
                        if filter_names:
                            stmt_list[i] = _filter_all_strings(stmt, filter_names)
                        else:
                            # __all__ is metadata; never remove it as a primary candidate.
                            continue
                    else:
                        stmt_list[i] = _replace_stmt_with_safe_placeholder(stmt)
                for child_list in _get_import_executing_child_lists(stmt):
                    _visit(child_list)
        _visit(tree.body)
        ast.fix_missing_locations(tree)

    def _count_bundle_levels(self, tree, bundle_ids):
        """Count top-level vs nested stmts in bundle by walking tree."""
        bid_set = set(bundle_ids)
        top_level = 0
        nested = 0
        def _visit(stmt_list, is_top):
            nonlocal top_level, nested
            for stmt in stmt_list:
                if id(stmt) in bid_set:
                    if is_top:
                        top_level += 1
                    else:
                        nested += 1
                for child_list in _get_import_executing_child_lists(stmt):
                    _visit(child_list, False)
        _visit(tree.body, True)
        return top_level, nested

    MAX_BUNDLE_SIZE = 30
    MIN_BATCH_HDD_CANDIDATES = 4
    MAX_BATCH_HDD_BUNDLE_STMTS = 2
    MAX_BATCH_HDD_BUNDLE_NAMES = 4

    def _candidate_all_sids(self, candidate, def_names):
        _symbol, _name, _sid, bundle_stmts, bundle_names, _stmt = candidate
        all_sids = set(bundle_stmts)
        for bundle_name in bundle_names:
            for sid, defined in def_names.items():
                if bundle_name in defined:
                    all_sids.add(sid)
        return all_sids

    def _snapshot_candidate_sids(self, sids, stmt_location):
        saved = {}
        saved_names = {}
        for sid in sids:
            loc = stmt_location.get(sid)
            if loc is None:
                continue
            parent_list, idx = loc
            cur = parent_list[idx]
            if isinstance(cur, (ast.Import, ast.ImportFrom)):
                saved[sid] = (parent_list, idx, cur)
                saved_names[sid] = list(cur.names)
            else:
                saved[sid] = (parent_list, idx, cur)
        return saved, saved_names

    def _restore_candidate_snapshot_for_tree(self, tree, saved, saved_names):
        for sid, (parent_list, idx, original) in saved.items():
            if sid in saved_names and isinstance(parent_list[idx], (ast.Import, ast.ImportFrom)):
                parent_list[idx].names[:] = saved_names[sid]
            else:
                parent_list[idx] = original
        ast.fix_missing_locations(tree)

    def _is_batchable_hdd_candidate(
        self, filepath, candidate, def_names, class_body_sids, all_stmts, round_num
    ):
        symbol, name, sid, bundle_stmts, bundle_names, stmt = candidate
        if name in {"__all__", "*"}:
            return False
        if len(bundle_stmts) > self.MAX_BATCH_HDD_BUNDLE_STMTS:
            return False
        if len(bundle_names) > self.MAX_BATCH_HDD_BUNDLE_NAMES:
            return False
        if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Assign, ast.AnnAssign)):
            return False
        if len(def_names.get(sid, set())) != 1:
            return False
        if sid in class_body_sids:
            return False
        if self._should_skip_candidate_name(filepath, symbol):
            return False
        cache_key = _failure_cache_key(filepath, stmt, symbol)
        entry = self._failure_entries.get(cache_key)
        if entry is not None:
            if self._cached_failure_should_skip(
                cache_key, entry, filepath, name, getattr(stmt, "lineno", "?"), round_num
            ):
                return False
            # Let the precise single-candidate path handle previously failed
            # entries whose blockers disappeared; it has richer logging/context.
            return False
        if self._predict_static_bundle_removal_failure(
            filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
        ):
            return False
        return True

    def _select_batch_hdd_candidates(
        self, filepath, candidates, def_names, stmt_location, class_body_sids, all_stmts, round_num
    ):
        selected = []
        used_sids = set()
        for candidate in candidates:
            if not self._is_batchable_hdd_candidate(
                filepath, candidate, def_names, class_body_sids, all_stmts, round_num
            ):
                continue
            all_sids = self._candidate_all_sids(candidate, def_names)
            if not all_sids:
                continue
            if any(sid in used_sids for sid in all_sids):
                continue
            if any(sid not in stmt_location for sid in all_sids):
                continue
            selected.append(candidate)
            used_sids.update(all_sids)
        return selected

    def _apply_hdd_candidate_group(
        self, tree, group, def_names, stmt_location, all_stmts, class_body_sids
    ):
        modified = []
        for candidate in group:
            symbol, _name, sid, bundle_stmts, bundle_names, _stmt = candidate
            actually_modified = _apply_name_bundle_removal(
                tree,
                symbol,
                bundle_stmts,
                bundle_names,
                def_names,
                stmt_location,
                all_stmts,
                target_sid=sid,
                class_body_sids=class_body_sids,
                allow_class_body_non_import=False,
            )
            if actually_modified:
                modified.append(candidate)
        return modified

    def _record_hdd_candidate_success(self, filepath, candidate):
        symbol, name, _sid, bundle_stmts, bundle_names, stmt = candidate
        stmt_desc = _import_desc(stmt, name)
        file_loc = f"{os.path.basename(filepath)}:{getattr(stmt, 'lineno', '?')}"
        code = self._stmt_type_code(stmt, name)
        self.logger.info(
            f"    [DA-HDD-BATCH {code}] Removed '{name}' from {stmt_desc} in {file_loc} "
            f"(bundle: {len(bundle_stmts)} stmts, {len(bundle_names)} names)"
        )
        self._record_stmt_attempt(stmt, removed=True, name=name)

    def _record_hdd_candidate_failure(
        self, filepath, candidate, before_defs_for_wake, tree
    ):
        symbol, name, sid, bundle_stmts, bundle_names, stmt = candidate
        blame_names, hint_narrowed = self._blame_names_for_failed_trial(
            symbol,
            before_defs_for_wake,
            tree,
            bundle_names,
            self._last_oracle_error or "",
            return_hint_narrowed=True,
        )
        direct_fallback_names = (set(blame_names) - {symbol}) if hint_narrowed else set()
        blockers, blocker_origins = self._build_blockers_for_names(
            blame_names,
            filepath,
            self._last_oracle_error or "",
            primary_name=symbol,
            direct_fallback_names=direct_fallback_names,
            return_origins=True,
        )
        cache_key = _failure_cache_key(filepath, stmt, symbol)
        self._cache_failure_entry(
            cache_key,
            blockers,
            filepath,
            blocker_origins=blocker_origins,
        )
        self.logger.info(
            f"    [BLOCKER] '{name}' blocked by: {blockers if blockers else '(none)'}"
        )
        stmt_desc = _import_desc(stmt, name)
        file_loc = f"{os.path.basename(filepath)}:{getattr(stmt, 'lineno', '?')}"
        code = self._stmt_type_code(stmt, name)
        self.logger.info(
            f"    [DA-HDD-BATCH {code}] Failed to remove '{name}' from {stmt_desc} in {file_loc} "
            f"(bundle: {len(bundle_stmts)} stmts, {len(bundle_names)} names)"
        )
        self._record_stmt_attempt(stmt, removed=False, name=name)

    def _batch_hdd_candidate_search(
        self,
        filepath,
        tree,
        group,
        def_names,
        stmt_location,
        all_stmts,
        class_body_sids,
    ):
        if not group:
            return [], []
        before_defs_for_wake = self._defined_names_for_wake(tree)
        affected_sids = set()
        for candidate in group:
            affected_sids.update(self._candidate_all_sids(candidate, def_names))
        saved, saved_names = self._snapshot_candidate_sids(affected_sids, stmt_location)
        modified = self._apply_hdd_candidate_group(
            tree, group, def_names, stmt_location, all_stmts, class_body_sids
        )
        if not modified:
            self._restore_candidate_snapshot_for_tree(tree, saved, saved_names)
            return [], list(group)
        wrote_trial = self._write_tree(tree, filepath)
        if wrote_trial and self._test():
            module = self._resolve_current_module_name(filepath)
            for candidate in modified:
                self._record_hdd_candidate_success(filepath, candidate)
                _symbol, _name, _sid, _bundle_stmts, bundle_names, _stmt = candidate
                self._wake_removed_defined_names(
                    module,
                    before_defs_for_wake,
                    tree,
                    candidate_names=bundle_names,
                    current_filepath=filepath,
                    context="DA-HDD-BATCH",
                )
            return list(modified), []

        if len(group) == 1 and wrote_trial:
            self._record_hdd_candidate_failure(
                filepath, group[0], before_defs_for_wake, tree
            )
        self._restore_candidate_snapshot_for_tree(tree, saved, saved_names)
        self._write_tree(tree, filepath)
        if len(group) == 1:
            return [], list(group)
        mid = len(group) // 2
        left_removed, left_failed = self._batch_hdd_candidate_search(
            filepath, tree, group[:mid], def_names, stmt_location, all_stmts, class_body_sids
        )
        right_removed, right_failed = self._batch_hdd_candidate_search(
            filepath, tree, group[mid:], def_names, stmt_location, all_stmts, class_body_sids
        )
        return left_removed + right_removed, left_failed + right_failed

    def _batch_prune_low_risk_candidates(
        self, filepath, tree, candidates, def_names, stmt_location, all_stmts, class_body_sids, round_num
    ):
        batch_candidates = self._select_batch_hdd_candidates(
            filepath, candidates, def_names, stmt_location, class_body_sids, all_stmts, round_num
        )
        if len(batch_candidates) < self.MIN_BATCH_HDD_CANDIDATES:
            return False
        before_attempts = self._oracle_stats.get("attempts", 0)
        removed, failed = self._batch_hdd_candidate_search(
            filepath, tree, batch_candidates, def_names, stmt_location, all_stmts, class_body_sids
        )
        oracle_calls = self._oracle_stats.get("attempts", 0) - before_attempts
        self.logger.info(
            "    [DA-HDD-BATCH] candidates=%d oracle_calls=%d removed=%d failed=%d",
            len(batch_candidates), oracle_calls, len(removed), len(failed),
        )
        return bool(removed)

    def _prune_file_retry_woke(self, filepath, woke_names):
        """Fast-path per-name retry for names whose blockers were resolved.

        Only rebuilds def-use once, only tests woke-up names, and greedily
        re-scans for newly-unblocked bundle=0 import aliases after each success.
        Does NOT re-run the full while-made-progress loop over all candidates.
        """
        woke_symbols = {
            _coerce_scoped_name(symbol)
            for symbol in woke_names
            if _symbol_name(symbol) not in {"__all__", "*"}
        }
        if not woke_symbols:
            return
        self.logger.info(
            f"[DA-HDD-FAST] Retrying {len(woke_symbols)} woke names in "
            f"{os.path.basename(filepath)}: "
            f"{', '.join(_symbol_display(s) for s in sorted(woke_symbols, key=_symbol_sort_key))}"
        )
        try:
            with open(filepath, "r") as f:
                tree = ast.parse(f.read())
        except Exception as e:
            self.logger.warning(f"[DA-HDD-FAST] Failed to parse {filepath}: {e}")
            return

        # Build def-use once (shared across all retries)
        try:
            def_names, use_stmts, stmt_location, all_stmts, class_body_sids = _build_unified_def_use(tree)
            enum_class_scopes = _collect_enum_class_scopes(tree)
            mapping_class_scopes = _collect_mapping_like_class_scopes(tree)
        except Exception as e:
            self.logger.warning(f"[DA-HDD-FAST] def-use build failed: {e}")
            return

        made_progress = False
        retry_queue = set(woke_symbols)

        while retry_queue:
            symbol = min(retry_queue, key=_symbol_sort_key)
            retry_queue.remove(symbol)
            name = _symbol_name(symbol)

            skip_reason = self._should_skip_candidate_name(filepath, symbol)
            if skip_reason:
                self.logger.info(
                    "    [TARGET-SEED] Skipping '%s' in %s (reason=%s)",
                    _symbol_display(symbol), os.path.basename(filepath), skip_reason
                )
                continue

            # Find defining stmt for this name
            defining_sid = None
            for sid, names in def_names.items():
                if symbol in names:
                    defining_sid = sid
                    break
            if defining_sid is None:
                continue  # name already gone (e.g. removed by prior cascade)

            stmt = all_stmts.get(defining_sid)
            if stmt is None or _is_placeholder_stmt(stmt):
                continue
            if (
                _is_package_init_star_import(filepath, name, stmt)
                or _is_class_body_special_dunder(symbol)
                or _is_protocol_class_method(symbol, stmt)
                or _is_mapping_protocol_class_method(symbol, stmt, mapping_class_scopes)
                or _is_enum_protected_candidate(symbol, stmt, enum_class_scopes)
            ):
                continue
            if isinstance(stmt, ast.ClassDef) and not self._allow_class_def_dd(filepath):
                continue

            if (
                defining_sid in class_body_sids
                and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                and not self._allow_class_body_method_dd(filepath)
            ):
                continue

            # Compute current bundle
            # When name is *, expand to actual exports so the bundle reflects
            # whether any exported name is referenced, not whether * itself is.
            if name == "*" and isinstance(stmt, ast.ImportFrom):
                exports = self._candidate_exports_for_star_import(stmt, filepath)
                merged_stmts = set()
                merged_names = {_scoped_name("", "*")}
                for exp_name in exports:
                    b_s, b_n = _compute_name_bundle(_scoped_name("", exp_name), def_names, use_stmts)
                    merged_stmts |= b_s
                    merged_names |= b_n
                bundle_stmts, bundle_names = merged_stmts, merged_names
            else:
                bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)

            if _bundle_contains_enum_class(bundle_names, enum_class_scopes):
                continue
            if len(bundle_stmts) > self.MAX_BUNDLE_SIZE:
                continue
            if (
                defining_sid in class_body_sids
                and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                and not self._allow_class_body_method_dd(filepath)
            ):
                continue
            if self._predict_static_bundle_removal_failure(
                filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
            ):
                continue

            # Save state for rollback
            all_affected_sids = set(bundle_stmts)
            for n in bundle_names:
                for s, dns in def_names.items():
                    if n in dns:
                        all_affected_sids.add(s)

            saved = {}
            saved_names = {}
            for s in all_affected_sids:
                loc = stmt_location.get(s)
                if loc is None:
                    continue
                pl, idx = loc
                cur = pl[idx]
                if isinstance(cur, (ast.Import, ast.ImportFrom)):
                    saved[s] = (pl, idx, cur)
                    saved_names[s] = list(cur.names)
                else:
                    saved[s] = (pl, idx, cur)

            # Apply and test
            before_defs_for_wake = self._defined_names_for_wake(tree)
            actually_modified = _apply_name_bundle_removal(
                tree, symbol, bundle_stmts, bundle_names,
                def_names, stmt_location, all_stmts,
                target_sid=defining_sid, class_body_sids=class_body_sids,
                allow_class_body_non_import=self._allow_class_body_method_dd(filepath)
            )
            if not actually_modified:
                continue

            wrote_trial = self._write_tree(tree, filepath)
            if wrote_trial and self._test():
                stmt_desc = _import_desc(stmt, name)
                self.logger.info(
                    f"    [DA-HDD-FAST {self._stmt_type_code(stmt, name)}] Removed '{name}' from {stmt_desc} "
                    f"(bundle: {len(bundle_stmts)} stmts, {len(bundle_names)} names)"
                )
                self._record_stmt_attempt(stmt, removed=True, name=name)
                made_progress = True
                module = self._resolve_current_module_name(filepath)
                local_woke = self._wake_removed_defined_names(
                    module,
                    before_defs_for_wake,
                    tree,
                    candidate_names=bundle_names,
                    current_filepath=filepath,
                    context="DA-HDD-FAST",
                )
                if local_woke:
                    retry_queue.update(
                        s for s in local_woke
                        if _symbol_name(s) not in {"__all__", "*"} and s != symbol
                    )

                # Re-scan for newly-unblocked bundle=0 import aliases
                # (names that depended on what we just removed are now free)
                try:
                    new_def, new_use, new_loc, new_all, _ = _build_unified_def_use(tree)
                except Exception:
                    continue
                def_names, use_stmts, stmt_location, all_stmts = new_def, new_use, new_loc, new_all
                for sid_, names_ in def_names.items():
                    stmt_ = all_stmts.get(sid_)
                    if stmt_ is None or _is_placeholder_stmt(stmt_):
                        continue
                    if not isinstance(stmt_, (ast.Import, ast.ImportFrom)):
                        continue
                    for n_ in names_:
                        if _symbol_name(n_) == "__all__" or n_ in retry_queue:
                            continue
                        b_s, _ = _compute_name_bundle(n_, def_names, use_stmts)
                        if len(b_s) == 0:
                            retry_queue.add(n_)
            else:
                # Compute bundle-aware blame from the failed trial, then build
                # cache blockers after rollback so dependency edges reflect the
                # pre-deletion source state.
                if wrote_trial:
                    blame_names, hint_narrowed = self._blame_names_for_failed_trial(
                        symbol,
                        before_defs_for_wake,
                        tree,
                        bundle_names,
                        self._last_oracle_error or "",
                        return_hint_narrowed=True,
                    )
                else:
                    blame_names = {symbol} if name else set()
                    hint_narrowed = False
                # Rollback
                for s, (pl, idx, orig) in saved.items():
                    if s in saved_names:
                        if isinstance(pl[idx], (ast.Import, ast.ImportFrom)):
                            pl[idx].names[:] = saved_names[s]
                        else:
                            pl[idx] = orig
                    else:
                        pl[idx] = orig
                ast.fix_missing_locations(tree)
                self._write_tree(tree, filepath)
                if (
                    defining_sid in class_body_sids
                    and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                    and self._is_recursion_risk_failure()
                ):
                    self._disable_method_dd_for_file(filepath, "recursion-risk oracle failure")
                direct_fallback_names = (set(blame_names) - {symbol}) if hint_narrowed else set()
                blockers, blocker_origins = self._build_blockers_for_names(
                    blame_names,
                    filepath,
                    self._last_oracle_error or "",
                    primary_name=symbol,
                    direct_fallback_names=direct_fallback_names,
                    return_origins=True,
                )
                ck = _failure_cache_key(filepath, stmt, symbol)
                self._cache_failure_entry(
                    ck,
                    blockers,
                    filepath,
                    blocker_origins=blocker_origins,
                )
                self.logger.info(
                    f"    [BLOCKER] '{name}' blocked by: {blockers if blockers else '(none)'}"
                )
                stmt_desc = _import_desc(stmt, name)
                self.logger.info(
                    f"    [DA-HDD-FAST {self._stmt_type_code(stmt, name)}] Failed to remove '{name}' from {stmt_desc} "
                    f"(bundle: {len(bundle_stmts)} stmts, {len(bundle_names)} names)"
                )
                self._record_stmt_attempt(stmt, removed=False, name=name)

        if made_progress:
            self._bump_progress_version(f"woke retry {os.path.basename(filepath)}")
            self.logger.info(
                f"[DA-HDD-FAST] Completed fast retry for {os.path.basename(filepath)} "
                f"— made progress"
            )
        else:
            self.logger.info(
                f"[DA-HDD-FAST] Completed fast retry for {os.path.basename(filepath)} "
                f"— no progress"
            )

    def _prune_file(self, filepath):
        """DA-HDD: unified per-name bundle pruning with def-use graph dump.

        Candidates sorted by bundle size ascending — isolated names (bundle=0)
        come first. On success:
          - bundle=0: don't break (removing one doesn't affect others' bundles)
          - bundle>0: break and rebuild def-use graph
        No round limit — terminates when no progress in a full round.
        """
        self.logger.info(f"[DA-HDD] Pruning file: {filepath}")
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            self.logger.warning(f"Failed to parse {filepath}: {e}")
            return

        # Build and dump def-use graph for inspection (initial state only)
        try:
            def_names, use_stmts, stmt_location, all_stmts, class_body_sids = _build_unified_def_use(tree)
            self._dump_def_use_graph(filepath, tree, def_names, use_stmts, stmt_location, all_stmts)
        except Exception as e:
            self.logger.warning(f"  [DA-HDD] Def-Use build/dump failed for {filepath}: {e}")

        # Unified per-name bundle pruning
        made_progress = True
        round_num = 0
        while made_progress:
            round_num += 1
            made_progress = False
            try:
                def_names, use_stmts, stmt_location, all_stmts, class_body_sids = _build_unified_def_use(tree)
                enum_class_scopes = _collect_enum_class_scopes(tree)
                mapping_class_scopes = _collect_mapping_like_class_scopes(tree)
            except Exception as e:
                self.logger.warning(
                    f"  [DA-HDD] _build_unified_def_use failed in round {round_num}: {e}"
                )
                break

            # Collect ALL candidates upfront, then sort by bundle size
            tracked = _collect_tracked_stmts_ordered(tree)
            self.logger.info(f"  [DA-HDD] Round {round_num}: {len(tracked)} tracked stmts")
            candidates = []
            for stmt in tracked:
                if _is_placeholder_stmt(stmt):
                    continue
                sid = id(stmt)
                names_defined = def_names.get(sid, set())
                if not names_defined:
                    continue
                for symbol in sorted(names_defined, key=_symbol_sort_key):
                    name = _symbol_name(symbol)
                    if name == "__all__":
                        continue
                    if (
                        _is_package_init_star_import(filepath, name, stmt)
                        or _is_class_body_special_dunder(symbol)
                        or _is_protocol_class_method(symbol, stmt)
                        or _is_mapping_protocol_class_method(symbol, stmt, mapping_class_scopes)
                        or _is_enum_protected_candidate(symbol, stmt, enum_class_scopes)
                    ):
                        continue
                    if isinstance(stmt, ast.ClassDef) and not self._allow_class_def_dd(filepath):
                        continue
                    # Class-body methods are high-risk for dynamic libraries.
                    # RiskProfile allows them only for modules classified as low risk.
                    if (
                        sid in class_body_sids
                        and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                        and not self._allow_class_body_method_dd(filepath)
                    ):
                        continue
                    if name == "*" and isinstance(stmt, ast.ImportFrom):
                        # Expand * to actual exported names from the target module.
                        # The bundle for * should reflect whether any of its
                        # exported names are referenced — not whether * itself
                        # is referenced (it never is).
                        exports = self._candidate_exports_for_star_import(stmt, filepath)
                        merged_stmts = set()
                        merged_names = {_scoped_name("", "*")}
                        for exp_name in exports:
                            b_s, b_n = _compute_name_bundle(_scoped_name("", exp_name), def_names, use_stmts)
                            merged_stmts |= b_s
                            merged_names |= b_n
                        if not _bundle_contains_enum_class(merged_names, enum_class_scopes):
                            candidates.append((symbol, name, sid, merged_stmts, merged_names, stmt))
                    else:
                        bundle_stmts, bundle_names = _compute_name_bundle(
                            symbol, def_names, use_stmts
                        )
                        if not _bundle_contains_enum_class(bundle_names, enum_class_scopes):
                            candidates.append((symbol, name, sid, bundle_stmts, bundle_names, stmt))

            # Sort by bundle size ascending
            candidates.sort(key=lambda x: len(x[3]))

            if self._batch_prune_low_risk_candidates(
                filepath,
                tree,
                candidates,
                def_names,
                stmt_location,
                all_stmts,
                class_body_sids,
                round_num,
            ):
                made_progress = True
                self._bump_progress_version(f"{os.path.basename(filepath)} batch round {round_num}")
                continue

            skipped_large = 0
            dirty_sids = set()                              # stmts fully replaced this round
            removed_aliases: set[tuple[tuple, int]] = set()  # (scoped symbol, import_sid) removed this round
            for symbol, name, sid, bundle_stmts, bundle_names, stmt in candidates:
                # Per-alias: skip if this exact alias already removed this round
                if (symbol, sid) in removed_aliases:
                    continue
                # Skip if defining stmt was fully replaced this round
                if sid in dirty_sids:
                    continue
                # Skip if bundle dependencies already stale
                if bundle_stmts and any(s in dirty_sids for s in bundle_stmts):
                    continue
                if len(bundle_stmts) > self.MAX_BUNDLE_SIZE:
                    skipped_large += 1
                    continue
                if isinstance(stmt, ast.ClassDef) and not self._allow_class_def_dd(filepath):
                    continue
                if (
                    sid in class_body_sids
                    and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                    and not self._allow_class_body_method_dd(filepath)
                ):
                    continue
                skip_reason = self._should_skip_candidate_name(filepath, symbol)
                if skip_reason:
                    self.logger.info(
                        "    [TARGET-SEED] Skipping '%s' in %s:%s (reason=%s)",
                        _symbol_display(symbol), os.path.basename(filepath), getattr(stmt, "lineno", "?"), skip_reason
                    )
                    continue

                # Compute stable import source for cache key
                if isinstance(stmt, ast.ImportFrom):
                    import_source = stmt.module
                elif isinstance(stmt, ast.Import):
                    import_source = name.split(".")[0]
                else:
                    import_source = None

                # Collect all stmt ids to save for rollback
                all_sids = set(bundle_stmts)
                for n in bundle_names:
                    for s, dns in def_names.items():
                        if n in dns:
                            all_sids.add(s)

                # Skip if this exact (name, dependency structure) failed before —
                # def-use unchanged means result is deterministic, no point retrying.
                # NOTE: concat is excepted from caching — it sits at a circular-
                # import boundary (reshape.api → merge.py → from pandas import ...),
                # so its removability depends on whether other names have been
                # removed first.  Let it retry each round.
                # Blocker-based cache: skip if blockers still alive
                cache_key = _failure_cache_key(filepath, stmt, symbol)
                entry = self._failure_entries.get(cache_key)
                if entry is not None:
                    if self._cached_failure_should_skip(cache_key, entry, filepath, name, getattr(stmt, "lineno", "?"), round_num):
                        continue
                if self._predict_static_bundle_removal_failure(
                    filepath, stmt, symbol, bundle_stmts, bundle_names, all_stmts
                ):
                    continue

                # Save original state for rollback.
                # - Import definers: save both node ref + names copy (handles both
                #   in-place names[:] modification and full replacement with pass)
                # - user stmts / non-import definers: whole node ref
                saved = {}
                saved_names = {}  # sid -> original alias list (imports only)
                for s in all_sids:
                    loc = stmt_location.get(s)
                    if loc is None:
                        continue
                    parent_list, idx = loc
                    cur = parent_list[idx]
                    if isinstance(cur, (ast.Import, ast.ImportFrom)):
                        saved[s] = (parent_list, idx, cur)
                        saved_names[s] = list(cur.names)
                    else:
                        saved[s] = (parent_list, idx, cur)

                # Apply removal
                before_defs_for_wake = self._defined_names_for_wake(tree)
                actually_modified = _apply_name_bundle_removal(
                    tree, symbol, bundle_stmts, bundle_names,
                    def_names, stmt_location, all_stmts,
                    target_sid=sid, class_body_sids=class_body_sids,
                    allow_class_body_non_import=self._allow_class_body_method_dd(filepath)
                )

                # Skip oracle if tree wasn't actually modified (e.g. partial tuple unpack)
                if not actually_modified:
                    continue

                # Test with oracle
                wrote_trial = self._write_tree(tree, filepath)
                if wrote_trial and self._test():
                    stmt_desc = _import_desc(stmt, name)
                    file_loc = f"{os.path.basename(filepath)}:{stmt.lineno}"
                    code = self._stmt_type_code(stmt, name)
                    self.logger.info(
                        f"    [DA-HDD {code}] Removed '{name}' from {stmt_desc} in {file_loc} "
                        f"(bundle: {len(bundle_stmts)} stmts, "
                        f"{len(bundle_names)} names)"
                    )
                    self._record_stmt_attempt(stmt, removed=True, name=name)
                    made_progress = True
                    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                        # import: per-alias, mark alias removed, only dirty bundle user stmts
                        removed_aliases.add((symbol, sid))
                        dirty_sids |= bundle_stmts
                    else:
                        # non-import: full stmt replacement, mark all affected
                        dirty_sids |= all_sids
                    # Wake up: names blocked by removed symbols can now be retried.
                    module = self._resolve_current_module_name(filepath)
                    self._wake_removed_defined_names(
                        module,
                        before_defs_for_wake,
                        tree,
                        candidate_names=bundle_names,
                        current_filepath=filepath,
                        context="DA-HDD",
                    )
                else:
                    # Compute bundle-aware blame from the failed trial, then
                    # restore before blocker construction. This keeps blame
                    # precise without losing pre-deletion dependency edges.
                    if wrote_trial:
                        blame_names, hint_narrowed = self._blame_names_for_failed_trial(
                            symbol,
                            before_defs_for_wake,
                            tree,
                            bundle_names,
                            self._last_oracle_error or "",
                            return_hint_narrowed=True,
                        )
                    else:
                        blame_names = {symbol} if name else set()
                        hint_narrowed = False
                    # Restore: import definers → names[:] if still import, else full node
                    for s, (pl, idx, orig) in saved.items():
                        if s in saved_names:
                            if isinstance(pl[idx], (ast.Import, ast.ImportFrom)):
                                pl[idx].names[:] = saved_names[s]
                            else:
                                pl[idx] = orig
                        else:
                            pl[idx] = orig
                    ast.fix_missing_locations(tree)
                    self._write_tree(tree, filepath)

                    if (
                        sid in class_body_sids
                        and not isinstance(stmt, (ast.Import, ast.ImportFrom))
                        and self._is_recursion_risk_failure()
                    ):
                        self._disable_method_dd_for_file(filepath, "recursion-risk oracle failure")

                    direct_fallback_names = (set(blame_names) - {symbol}) if hint_narrowed else set()
                    blockers, blocker_origins = self._build_blockers_for_names(
                        blame_names,
                        filepath,
                        self._last_oracle_error or "",
                        primary_name=symbol,
                        direct_fallback_names=direct_fallback_names,
                        return_origins=True,
                    )
                    cache_key = _failure_cache_key(filepath, stmt, symbol)
                    self._cache_failure_entry(
                        cache_key,
                        blockers,
                        filepath,
                        blocker_origins=blocker_origins,
                    )
                    self.logger.info(
                        f"    [BLOCKER] '{name}' blocked by: {blockers if blockers else '(none)'}"
                    )
                    stmt_desc = _import_desc(stmt, name)
                    file_loc = f"{os.path.basename(filepath)}:{stmt.lineno}"
                    code = self._stmt_type_code(stmt, name)
                    self.logger.info(
                        f"    [DA-HDD {code}] Failed to remove '{name}' from {stmt_desc} in {file_loc} "
                        f"(bundle: {len(bundle_stmts)} stmts, "
                        f"{len(bundle_names)} names)"
                    )
                    self._record_stmt_attempt(stmt, removed=False, name=name)

            if made_progress:
                self._bump_progress_version(f"{os.path.basename(filepath)} round {round_num}")
            if skipped_large:
                self.logger.info(f"    [DA-HDD] Skipped {skipped_large} names with bundle > {self.MAX_BUNDLE_SIZE}")

        if self._write_tree(tree, filepath):
            self.logger.info(f"[DA-HDD] Completed for {filepath}")

    def _dump_def_use_graph(self, filepath, tree, def_names, use_stmts, stmt_location, all_stmts):
        """Dump def-use graph to .autotrim_def_use/ as human-readable JSON."""
        dump_dir = os.path.join(os.path.dirname(filepath), ".autotrim_def_use")
        os.makedirs(dump_dir, exist_ok=True)
        basename = os.path.relpath(filepath, os.path.dirname(filepath))
        dump_path = os.path.join(dump_dir, basename.replace(os.sep, "_").replace("/", "_") + "_def_use.json")

        # Build source lines for reference
        try:
            with open(filepath, "r") as f:
                source_lines = f.read().splitlines()
        except Exception:
            source_lines = []

        # Build readable stmt index → description map
        stmt_desc_map = {}
        for sid, stmt in all_stmts.items():
            loc = stmt_location.get(sid)
            if loc is None:
                continue
            parent_list, idx = loc
            desc = self._stmt_desc(stmt)
            line = getattr(stmt, 'lineno', '?')
            end_line = getattr(stmt, 'end_lineno', '?')
            # Get source preview
            preview = ""
            if source_lines and isinstance(line, int) and line <= len(source_lines):
                start = max(0, line - 1)
                end = min(len(source_lines), end_line) if isinstance(end_line, int) else start + 1
                preview = "\n".join(source_lines[start:end])[:200]
            stmt_desc_map[str(sid)] = {
                "index_in_parent": idx,
                "type": type(stmt).__name__,
                "desc": desc,
                "line": line,
                "end_line": end_line,
                "source_preview": preview,
            }

        # Build readable def_names
        def_names_readable = {}
        for sid, names in def_names.items():
            def_names_readable[str(sid)] = [
                _symbol_display(symbol) for symbol in sorted(names, key=_symbol_sort_key)
            ]

        # Build readable use_stmts
        use_stmts_readable = {}
        for name, sid_set in use_stmts.items():
            descs = []
            for sid in sid_set:
                s = all_stmts.get(sid)
                if s:
                    line = getattr(s, 'lineno', '?')
                    descs.append(f"{self._stmt_desc(s)}@L{line}")
            use_stmts_readable[_symbol_display(name)] = sorted(descs)

        dump_data = {
            "file": filepath,
            "stmts": stmt_desc_map,
            "def_names (stmt_id → names defined)": def_names_readable,
            "use_stmts (name → stmts that use it)": use_stmts_readable,
            "summary": {
                "total_tracked_stmts": len(all_stmts),
                "total_names_defined": sum(len(v) for v in def_names.values()),
                "total_names_used": len(use_stmts),
            },
        }

        with open(dump_path, "w", encoding="utf-8") as f:
            json.dump(dump_data, f, ensure_ascii=False, indent=2)
        self.logger.info(f"  [DA-HDD] Def-use graph dumped to {dump_path}")

    def _batch_fast_prune_files(self, candidates):
        """Batch fast-prune uncovered files: collapse all eligible candidates to
        `pass\n` at once, then bisect-recursively restore the files whose
        deletion breaks the oracle. Returns (removed_list, failed_list).

        Reduces oracle calls from O(N) (one per file) to O(log N) in the
        common case where most uncovered files are safe to delete together.
        """
        eligible, originals = self._eligible_fast_prune_files(candidates)
        if not eligible:
            return ([], [])
        self._stmt_type_stats.setdefault("#99", {
            "type": "FastPrune(file)", "attempts": 0, "removed": 0, "failed": 0
        })
        self._stmt_type_stats["#99"]["attempts"] += len(eligible)
        removed, failed = self._batch_fast_prune_search(eligible, originals)
        self._stmt_type_stats["#99"]["removed"] += len(removed)
        self._stmt_type_stats["#99"]["failed"] += len(failed)
        for fp in removed:
            _append_stage_marker(fp)
        self._bump_progress_version(
            f"fast-prune batch removed={len(removed)} failed={len(failed)}"
        )
        self.logger.info(
            "  Fast-prune batch: candidates=%d oracle_calls=%d removed=%d failed=%d",
            len(eligible), self._oracle_stats["attempts"], len(removed), len(failed),
        )
        return (removed, failed)

    def _eligible_fast_prune_files(self, files):
        """Filter candidates down to those safe to fast-prune as a batch.
        Returns (eligible_list, {path: original_source}).

        Skips: missing, protected, startup-critical, unreadable, and empty
        files. Only eligible files count toward #99.attempts.
        """
        eligible = []
        originals = {}
        for fp in files:
            if not os.path.exists(fp):
                continue
            if is_startup_critical_file(fp):
                continue
            if os.path.abspath(fp) in self.protected_files:
                continue
            try:
                with open(fp, "r") as f:
                    original = f.read()
            except Exception:
                continue
            if not original.strip():
                continue
            eligible.append(fp)
            originals[fp] = original
        return eligible, originals

    def _apply_fast_prune(self, files, originals):
        """Write `pass\n` to each file in the group."""
        for fp in files:
            self._write_source(fp, "pass\n")

    def _restore_fast_prune(self, files, originals):
        """Restore original source for each file in the group."""
        for fp in files:
            self._write_source(fp, originals[fp])

    def _batch_fast_prune_search(self, group, originals):
        """Recursive bisection. Invariant: files that end up in `removed`
        keep their `pass\n` state on disk; files in `failed` (and any
        untried files in aborted branches) are restored to original.
        """
        if not group:
            return ([], [])
        self._apply_fast_prune(group, originals)
        if self._test():
            # Whole group passed: leave pass\n in place.
            return (list(group), [])
        self._restore_fast_prune(group, originals)
        if len(group) == 1:
            return ([], [group[0]])
        mid = len(group) // 2
        left = group[:mid]
        right = group[mid:]
        removed_l, failed_l = self._batch_fast_prune_search(left, originals)
        removed_r, failed_r = self._batch_fast_prune_search(right, originals)
        return (removed_l + removed_r, failed_l + failed_r)

    def _write_tree(self, tree, filepath):
        try:
            # Preserve existing stage markers before unparse (which strips comments)
            existing_markers = []
            if os.path.exists(filepath):
                with open(filepath, "r", encoding="utf-8") as f:
                    _, existing_markers = strip_markers(f.read())
            new_source = ast.unparse(tree)
            new_source = reapply_markers(new_source, existing_markers)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_source)
            self._invalidate_source_caches(filepath)
            return True
        except Exception as e:
            print(f"Unparse failed: {e}")
            return False

    def _write_source(self, filepath, source):
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(source)
            self._invalidate_source_caches(filepath)
            return True
        except Exception as e:
            print(f"Write failed: {e}")
            return False

    def _invalidate_source_caches(self, filepath):
        # Source changed: imported-name cache, defined-name cache, and bytecode are stale.
        self._import_cache.pop(filepath, None)
        self._import_edge_cache.pop(filepath, None)
        self._module_attr_ref_cache.pop(filepath, None)
        self._module_attr_ref_cache.pop((filepath, "__scoped_module_attr__"), None)
        self._annotation_ref_cache.pop(filepath, None)
        self._scoped_symbol_cache.pop(filepath, None)
        if hasattr(self, "_defined_cache"):
            self._defined_cache.pop(filepath, None)
        self._remove_pyc_for_source(filepath)

    def _bump_progress_version(self, reason):
        self._progress_version += 1
        self.logger.debug("[HDD-PROGRESS] #%d after %s", self._progress_version, reason)

    def _remove_pyc_for_source(self, filepath):
        """Remove bytecode for a changed source file so oracle reads the source."""
        try:
            pyc = importlib.util.cache_from_source(filepath)
        except Exception:
            return
        try:
            if pyc and os.path.exists(pyc):
                os.remove(pyc)
        except Exception:
            pass

    # -----------------------------------------------------------------
    # Blocker-based failure cache
    # -----------------------------------------------------------------

    def _iter_current_library_py_files(self):
        """Return every current Python source under all trim roots."""
        result = []
        seen = set()
        for library_path in self.library_paths:
            if os.path.isfile(library_path):
                candidates = [library_path] if library_path.endswith(".py") else []
            else:
                candidates = []
                for root, dirs, files in os.walk(library_path):
                    dirs.sort()
                    for filename in sorted(files):
                        if filename.endswith(".py"):
                            candidates.append(os.path.join(root, filename))
            for filepath in candidates:
                absolute = os.path.abspath(filepath)
                if absolute not in seen and os.path.exists(absolute):
                    seen.add(absolute)
                    result.append(absolute)
        return sorted(result)

    def _build_cross_imports(self, files_to_process):
        """Build static cross-file import map.

        Shape:
          {target_module: {importer_module: {source_name: {(local_scope, local_name)}}}}

        For ``from provider import Foo as Bar`` the source name tells us which
        provider symbol is blocked; the local scoped symbol is the wake-up
        context when the importer-side alias is removed.
        """
        self._cross_imports.clear()
        total_edges = 0
        for fpath in sorted(files_to_process):
            importer_mod = self._resolve_current_module_name(fpath)
            if not importer_mod:
                continue
            try:
                with open(fpath) as f:
                    tree = ast.parse(f.read())
                def_names, _use_stmts, _stmt_location, _all_stmts, _class_body_sids = _build_unified_def_use(tree)
            except Exception:
                continue
            for stmt in ast.walk(tree):
                if not isinstance(stmt, (ast.Import, ast.ImportFrom)):
                    continue
                stmt_symbols = def_names.get(id(stmt), set())
                for alias in stmt.names:
                    if isinstance(stmt, ast.Import):
                        target_mod = alias.name.split(".")[0]
                        source_name = alias.name.split(".")[0]
                        local_name = alias.asname or source_name
                    else:
                        target_mod = self._resolve_import_from_module(stmt, fpath)
                        source_name = alias.name
                        local_name = alias.asname or source_name
                    local_symbols = {
                        _coerce_scoped_name(symbol)
                        for symbol in stmt_symbols
                        if _symbol_name(symbol) == local_name
                    } or {_scoped_name("", local_name)}
                    if target_mod and target_mod != importer_mod:
                        bucket = self._cross_imports.setdefault(target_mod, {}).setdefault(importer_mod, {}).setdefault(source_name, set())
                        bucket.update(local_symbols)
                        total_edges += len(local_symbols)
        self._invalidate_name_dependents_cache()
        self._blocker_graph_stats["cross_import_scanned_files"] = len(files_to_process)
        self._blocker_graph_stats["cross_import_edges"] = total_edges
        self.logger.info(
            f"  [CROSS-IMPORT] scanned {len(files_to_process)} files, "
            f"found {total_edges} cross-file import edges "
            f"across {len(self._cross_imports)} target modules"
        )

    def _resolve_import_target(self, stmt, filepath):
        """Resolve an ImportFrom's target module name. Returns None if not in-library."""
        if stmt.level == 0:
            return stmt.module
        current_mod = self._resolve_current_module_name(filepath)
        if not current_mod:
            return None
        parts = current_mod.split(".")
        if stmt.level > len(parts):
            return None
        base = ".".join(parts[:len(parts) - stmt.level])
        if stmt.module:
            return f"{base}.{stmt.module}" if base else stmt.module
        return base

    def _resolve_imported_module_alias(self, stmt, filepath, alias_name):
        if not isinstance(stmt, ast.ImportFrom) or alias_name == "*":
            return None
        base_module = self._resolve_import_from_module(stmt, filepath)
        if not base_module:
            return None
        candidate = f"{base_module}.{alias_name}"
        candidate_path = self._module_to_filepath(candidate)
        if candidate_path and os.path.exists(candidate_path):
            return candidate
        return None


    def _oracle_symbol_hints(self, oracle_error):
        """Extract missing/imported attribute names from common Python errors."""
        text = oracle_error or ""
        if not text:
            return set()
        patterns = (
            r"NameError:\s+name ['\"]([^'\"]+)['\"] is not defined",
            r"ImportError:\s+cannot import name ['\"]([^'\"]+)['\"]",
            r"cannot import name ['\"]([^'\"]+)['\"]",
            r"AttributeError:\s+[^\n]* has no attribute ['\"]([^'\"]+)['\"]",
        )
        hints = set()
        for pattern in patterns:
            for match in re.finditer(pattern, text):
                name = match.group(1)
                if name and name.isidentifier():
                    hints.add(name)
        return hints

    def _blame_names_for_failed_trial(
        self,
        primary_name,
        before_defs,
        trial_tree,
        bundle_names,
        oracle_error,
        return_hint_narrowed=False,
    ):
        """Scoped symbols whose removal should explain a failed bundle trial."""
        ignored = {"__all__", "*"}
        primary_symbol = _coerce_scoped_name(primary_name) if primary_name else None
        primary_raw = _symbol_name(primary_symbol) if primary_symbol else None

        blame = set()
        if primary_symbol and primary_raw not in ignored:
            blame.add(primary_symbol)

        actual_removed = set()
        try:
            before = {_coerce_scoped_name(symbol) for symbol in (before_defs or set())}
            after = {_coerce_scoped_name(symbol) for symbol in self._defined_names_for_wake(trial_tree)}
            actual_removed = before - after
        except Exception as exc:
            self.logger.debug("    [BLOCKER] failed to compute trial removed defs: %s", exc)

        if bundle_names is not None:
            bundle_symbols = {_coerce_scoped_name(symbol) for symbol in bundle_names}
            actual_removed &= bundle_symbols
        actual_removed = {s for s in actual_removed if _symbol_name(s) not in ignored}
        blame.update(actual_removed)

        hints = self._oracle_symbol_hints(oracle_error)
        narrowed = {symbol for symbol in blame if _symbol_name(symbol) in hints}
        if narrowed:
            self.logger.info(
                "    [BLOCKER] oracle hint narrowed blame for '%s': %s",
                primary_raw,
                ", ".join(_symbol_display(s) for s in sorted(narrowed, key=_symbol_sort_key)),
            )
            return (narrowed, True) if return_hint_narrowed else narrowed

        side_effect = actual_removed - ({primary_symbol} if primary_symbol else set())
        if side_effect:
            self.logger.info(
                "    [BLOCKER] bundle side-effect blame for '%s': %s",
                primary_raw,
                ", ".join(_symbol_display(s) for s in sorted(side_effect, key=_symbol_sort_key)),
            )
        result = blame or ({primary_symbol} if primary_symbol else set())
        return (result, False) if return_hint_narrowed else result

    def _source_mentions_name(self, source_line, name):
        if not source_line or not name:
            return False
        return bool(re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", source_line))

    def _iter_scoped_runtime_defs(self, tree):
        def walk(stmt_list, scope_parts=()):
            scope = _scope_label(scope_parts)
            for stmt in stmt_list:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield scope, stmt.name, stmt
                    continue
                if isinstance(stmt, ast.ClassDef):
                    yield scope, stmt.name, stmt
                    yield from walk(stmt.body, scope_parts + (stmt.name,))
                    continue
                for child_list in _get_import_executing_child_lists(stmt):
                    yield from walk(child_list, scope_parts)
        yield from walk(getattr(tree, "body", []) or [])

    def _oracle_consumer_symbol(self, frame):
        if not frame or not frame.module:
            return None
        func = (frame.func or "").strip()
        if not func or func == "<module>":
            return None

        filepath = getattr(frame, "file", "") or ""
        lineno = int(getattr(frame, "line", 0) or 0)
        candidates = []
        if filepath and os.path.exists(filepath):
            try:
                with open(filepath) as f:
                    tree = ast.parse(f.read())
                for scope, name, node in self._iter_scoped_runtime_defs(tree):
                    if name != func:
                        continue
                    start = int(getattr(node, "lineno", 0) or 0)
                    end = int(getattr(node, "end_lineno", start) or start)
                    if lineno and start <= lineno <= end:
                        candidates.append((end - start, scope, name))
            except Exception:
                candidates = []
        if candidates:
            _span, scope, name = sorted(candidates)[0]
            return (scope or "", name)

        scope = self._scope_for_existing_name(frame.module, func)
        if scope is not None:
            return (scope or "", func)
        return ("", func)

    def _oracle_import_blocker_id(self, consumer_mod, provider_mod, source_name, local_name, local_scope=""):
        return make_oracle_import_blocker(consumer_mod, provider_mod, source_name, local_name, local_scope)

    def _oracle_module_blocker_id(self, consumer_mod, provider_mod, source_name, local_scope=""):
        return make_oracle_module_blocker(consumer_mod, provider_mod, source_name, local_scope)

    def _oracle_attr_blocker_id(self, consumer_mod, provider_mod, attr_name, consumer_symbol, consumer_scope=""):
        return make_oracle_attr_blocker(
            consumer_mod, provider_mod, attr_name, consumer_symbol, consumer_scope=consumer_scope
        )

    def _oracle_name_blocker_id(self, consumer_mod, missing_name, consumer_symbol, consumer_scope=""):
        return make_oracle_name_blocker(
            consumer_mod, missing_name, consumer_symbol, consumer_scope=consumer_scope
        )

    def _find_oracle_import_local(self, consumer_mod, provider_mod, source_name):
        fpath = self._module_to_filepath(consumer_mod)
        if not fpath:
            return source_name, ""
        matches = []
        for edge in self._import_edges_in_file_cached(fpath):
            if len(edge) == 4:
                target_mod, imported_name, local_scope, local_name = edge
            else:
                target_mod, imported_name, local_name = edge
                local_scope = ""
            if target_mod == provider_mod and imported_name == source_name:
                matches.append((local_name, local_scope or ""))
        if matches:
            return sorted(matches)[0]
        return source_name, ""

    def _oracle_seeded_dep_blockers(self, hint, blocker_origins, sources):
        provider = hint.provider_module
        missing = hint.missing_name
        if not provider or not missing or not self._module_to_filepath(provider):
            return set()
        blockers = set()
        for dep_node in sorted(
            self._find_unified_blocker_nodes(provider, missing),
            key=lambda item: tuple(str(part) for part in item),
        ):
            if len(dep_node) == 3:
                dep_mod, dep_scope, dep_name = dep_node
            else:
                dep_mod, dep_name = dep_node
                dep_scope = None
            if dep_mod == provider and dep_name == missing and dep_scope in {None, ""}:
                continue
            bid = self._dep_blocker_id(dep_mod, dep_name, scope=dep_scope)
            blockers.add(bid)
            blocker_origins.setdefault(bid, set()).add((provider, "", missing))
            sources.add(("dep", f"oracle:{provider}.{missing}->{self._format_dep_symbol(dep_mod, dep_scope, dep_name)}"))
        return blockers

    def _build_oracle_guided_blockers(self, filepath, oracle_error, blocker_origins, sources):
        if not oracle_error:
            return set()
        try:
            hint = parse_oracle_failure(
                oracle_error,
                self.library_paths,
                self.target_script,
                self._resolve_current_module_name,
            )
        except Exception as exc:
            self.logger.debug("    [BLOCKER] oracle failure parse failed: %s", exc)
            return set()

        dep_blockers = self._oracle_seeded_dep_blockers(hint, blocker_origins, sources)
        if dep_blockers:
            return dep_blockers

        missing = hint.missing_name
        provider = hint.provider_module
        consumer = hint.consumer_frame
        consumer_mod = consumer.module if consumer else None
        if not missing or not consumer_mod:
            return set()

        blockers = set()
        if hint.kind == "import_error":
            if not provider or not self._module_to_filepath(provider):
                return set()
            local_name, local_scope = self._find_oracle_import_local(consumer_mod, provider, missing)
            bid = self._oracle_import_blocker_id(consumer_mod, provider, missing, local_name, local_scope)
            blockers.add(bid)
            sources.add(("oracle", f"import {consumer_mod}:{local_name}->{provider}.{missing}"))
        elif hint.kind == "attribute_error":
            consumer_symbol_info = self._oracle_consumer_symbol(consumer)
            if not consumer_symbol_info:
                return set()
            consumer_scope, consumer_symbol = consumer_symbol_info
            if provider and not self._module_to_filepath(provider):
                return set()
            if not provider and not self._source_mentions_name(consumer.source_line, missing):
                return set()
            bid = self._oracle_attr_blocker_id(
                consumer_mod, provider, missing, consumer_symbol, consumer_scope=consumer_scope
            )
            blockers.add(bid)
            target = f"{provider}.{missing}" if provider else missing
            consumer_label = _symbol_display((consumer_scope, consumer_symbol))
            sources.add(("oracle", f"attr {consumer_mod}.{consumer_label}->{target}"))
        elif hint.kind == "name_error":
            consumer_symbol_info = self._oracle_consumer_symbol(consumer)
            if not consumer_symbol_info or not self._source_mentions_name(consumer.source_line, missing):
                return set()
            consumer_scope, consumer_symbol = consumer_symbol_info
            bid = self._oracle_name_blocker_id(
                consumer_mod, missing, consumer_symbol, consumer_scope=consumer_scope
            )
            blockers.add(bid)
            consumer_label = _symbol_display((consumer_scope, consumer_symbol))
            sources.add(("oracle", f"name {consumer_mod}.{consumer_label}->{missing}"))
        elif hint.kind == "module_not_found":
            if not provider or not self._module_to_filepath(provider):
                return set()
            local_name, local_scope = self._find_oracle_import_local(consumer_mod, provider, missing or provider)
            bid = self._oracle_module_blocker_id(consumer_mod, provider, local_name, local_scope)
            blockers.add(bid)
            sources.add(("oracle", f"module {consumer_mod}:{local_name}->{provider}"))
        return blockers

    def _build_blockers_for_names(
        self,
        names,
        filepath,
        oracle_error,
        primary_name=None,
        direct_fallback_names=None,
        return_origins=False,
    ):
        """Build blockers for one failed trial from all blamed scoped symbols."""
        module = self._resolve_current_module_name(filepath)
        def expand_symbol(value):
            if _is_scoped_name(value):
                return {_coerce_scoped_name(value)}
            raw = _symbol_name(value)
            if not raw:
                return set()
            if module:
                return {
                    (origin_scope or "", origin_name)
                    for _origin_module, origin_scope, origin_name in self._origin_identities_for_name(
                        filepath, module, raw
                    )
                }
            return {_coerce_scoped_name(value)}

        primary_candidates = expand_symbol(primary_name) if primary_name else set()
        primary_symbol = next(iter(sorted(primary_candidates, key=_symbol_sort_key)), None)
        primary = _symbol_name(primary_symbol) if primary_symbol else next(
            iter(sorted((_symbol_name(n) for n in (names or set())))),
            "?",
        )
        blame_symbols = set()
        for n in names or set():
            if not n or _symbol_name(n) == "__all__":
                continue
            blame_symbols.update(expand_symbol(n))
        if not blame_symbols and primary_symbol:
            blame_symbols = {primary_symbol}
        direct_fallback_symbols = set()
        for n in direct_fallback_names or set():
            direct_fallback_symbols.update(expand_symbol(n))

        blockers = set()
        blocker_origins = {}
        sources = set()

        if module:
            for blamed_symbol in sorted(blame_symbols, key=_symbol_sort_key):
                blamed_scope, blamed = blamed_symbol
                if blamed == "*":
                    continue
                blamed_blockers = set()
                origins = {(module, blamed_scope, blamed)}
                for origin_module, origin_scope, origin_name in sorted(origins):
                    for dep_node in sorted(
                        self._find_unified_blocker_nodes(
                            origin_module,
                            origin_name,
                            origin_scope=origin_scope,
                        ),
                        key=lambda item: tuple(str(part) for part in item),
                    ):
                        if len(dep_node) == 3:
                            dep_mod, dep_scope, dep_name = dep_node
                        else:
                            dep_mod, dep_name = dep_node
                            dep_scope = None
                        if dep_mod == module and dep_name == primary and (dep_scope in {None, _symbol_scope(primary_symbol)}):
                            continue
                        bid = self._dep_blocker_id(dep_mod, dep_name, scope=dep_scope)
                        blamed_blockers.add(bid)
                        blocker_origins.setdefault(bid, set()).add(
                            (origin_module, origin_scope, origin_name)
                        )
                        if primary_symbol and blamed_symbol == primary_symbol:
                            detail = self._format_dep_symbol(dep_mod, dep_scope, dep_name)
                        else:
                            detail = f"{_symbol_display(blamed_symbol)}->{self._format_dep_symbol(dep_mod, dep_scope, dep_name)}"
                        sources.add(("dep", detail))
                if not blamed_blockers and blamed_symbol in direct_fallback_symbols:
                    bid = self._direct_blocker_id(module, blamed, scope=blamed_scope)
                    blamed_blockers.add(bid)
                    sources.add(("hint", _symbol_display(blamed_symbol)))
                blockers.update(blamed_blockers)

        if not blockers:
            blockers.update(
                self._build_oracle_guided_blockers(
                    filepath, oracle_error, blocker_origins, sources
                )
            )

        if not blockers and oracle_error and (
                "circular" in oracle_error.lower()
                or "partially initialized" in oracle_error.lower()):
            bid = make_cycle_blocker(module)
            blockers.add(bid)
            sources.add(("cycle", module or "unknown"))

        summary = ", ".join(
            f"[{tag}]{detail}" for tag, detail in sorted(sources)
        ) if sources else "(none)"
        candidate_key = (os.path.abspath(filepath), _symbol_scope(primary_symbol), primary)
        if any(is_blocker_kind(item, "dep") for item in blockers):
            category = "dep"
        elif any(is_blocker_kind(item, "direct") for item in blockers):
            category = "direct"
        elif any(is_oracle_blocker(item) for item in blockers):
            category = "oracle_guided"
        elif any(is_blocker_kind(item, "cycle") for item in blockers):
            category = "cycle"
        elif blockers:
            category = "direct"
        else:
            category = "zero"
        self._blocker_attribution_seen.setdefault(category, set()).add(candidate_key)
        blame_suffix = ""
        visible_blame = [s for s in blame_symbols if not primary_symbol or s != primary_symbol]
        if visible_blame:
            blame_suffix = " blame={" + ", ".join(
                _symbol_display(s) for s in sorted(blame_symbols, key=_symbol_sort_key)
            ) + "}"
        self.logger.info(
            f"    [BLOCKER] '{primary}' in {self._rel_path(filepath)}{blame_suffix} "
            f"→ {len(blockers)} blockers: {summary}"
        )
        if return_origins:
            return blockers, {
                blocker: set(origins)
                for blocker, origins in blocker_origins.items()
                if blocker in blockers and origins
            }
        return blockers

    def _build_blockers(self, name, filepath, oracle_error):
        """Backward-compatible single-name blocker builder."""
        return self._build_blockers_for_names({name}, filepath, oracle_error, primary_name=name)


    def _cache_failure_entry(self, cache_key, blockers, filepath, blocker_origins=None):
        """Cache a failed candidate with its current blocker set."""
        self._invalidate_entry(cache_key)
        entry_blockers = set(blockers or set())
        entry = {
            "blockers": entry_blockers,
            "filepath": filepath,
        }
        normalized_origins = {}
        for blocker, origins in (blocker_origins or {}).items():
            if blocker not in entry_blockers:
                continue
            clean = set()
            for origin in origins or ():
                if not isinstance(origin, (tuple, list)):
                    continue
                if len(origin) == 2:
                    origin_module, origin_name = origin
                    origin_scope = None
                elif len(origin) == 3:
                    origin_module, origin_scope, origin_name = origin
                else:
                    continue
                if origin_module and origin_name:
                    clean.add((origin_module, origin_scope, origin_name))
            if clean:
                normalized_origins[blocker] = clean
        if normalized_origins:
            entry["blocker_origins"] = normalized_origins
        self._failure_entries[cache_key] = entry
        if not entry_blockers:
            has_downstream = self._zero_blocker_has_downstream(cache_key, entry)
            entry["zero_has_downstream"] = has_downstream
            stats = getattr(self, "_zero_retry_stats", None)
            if stats is not None:
                stats["zero_downstream_true" if has_downstream else "zero_downstream_false"] += 1
            self.logger.info(
                "    [ZERO-DOWNSTREAM] '%s' in %s has_downstream=%s",
                _cache_key_display(cache_key), self._rel_path(filepath), has_downstream,
            )
        for blocker in entry["blockers"]:
            self._blocked_by.setdefault(blocker, set()).add(cache_key)
            wake_key = self._blocker_wake_key(blocker, filepath)
            if wake_key and wake_key != blocker:
                self._blocked_by.setdefault(wake_key, set()).add(cache_key)
        return entry

    def _zero_blocker_has_downstream(self, cache_key, entry):
        """Return whether an unattributed failure has a live downstream dependent."""
        filepath = entry.get("filepath") or _cache_key_filepath(cache_key)
        module = self._resolve_current_module_name(filepath) if filepath else None
        symbol = _cache_key_symbol(cache_key)
        name = _symbol_name(symbol)
        scope = _symbol_scope(symbol)
        if not module or not name or name == "*":
            return False
        try:
            dependents = self._find_unified_blocker_nodes(module, name, origin_scope=scope)
        except Exception as exc:
            self.logger.debug(
                "    [ZERO-DOWNSTREAM] '%s' in %s query failed: %s",
                _cache_key_display(cache_key), self._rel_path(filepath), exc,
                exc_info=True,
            )
            return False
        for dep_node in dependents:
            dep_mod = _graph_module(dep_node)
            dep_scope = _graph_scope(dep_node)
            dep_name = _graph_name(dep_node)
            if dep_mod == module and (dep_scope or "") == (scope or "") and dep_name == name:
                continue
            if self._node_currently_exists(dep_mod, dep_name, scope=dep_scope):
                return True
        return False

    def _cached_failure_should_skip(self, cache_key, entry, filepath, name, lineno, round_num):
        """Skip cached failures whose blockers are still alive.

        Cached failures retry only when blockers disappear. Unattributed
        blocker=0 failures retry during normal rounds only when they still have
        a live downstream dependent; isolated zero blockers wait for final sweep.
        """
        blockers = entry.get("blockers", set())
        if not blockers:
            has_downstream = self._zero_blocker_has_downstream(cache_key, entry)
            entry["zero_has_downstream"] = has_downstream
            stats = getattr(self, "_zero_retry_stats", None)
            if stats is not None:
                stats["zero_downstream_true" if has_downstream else "zero_downstream_false"] += 1
            if has_downstream:
                if stats is not None:
                    stats["zero_downstream_retry_attempts"] += 1
                self.logger.info(
                    "    [CACHE-INVAL] '%s': zero blocker has downstream -> retry",
                    name,
                )
                self._invalidate_entry(cache_key)
                return False
            if stats is not None:
                stats["zero_isolated_skipped"] += 1
            self.logger.info(
                "    [CACHE] Skipping isolated zero blocker '%s' in %s:%s until sweep",
                name, self._rel_path(filepath), lineno,
            )
            return True

        if entry.get("blocker_origins"):
            alive, reason = self._blockers_still_alive(
                name,
                entry.get("blockers", set()),
                entry_filepath=entry.get("filepath"),
                blocker_origins=entry.get("blocker_origins"),
            )
        else:
            alive, reason = self._blockers_still_alive(
                name, blockers, entry_filepath=entry.get("filepath")
            )
        if alive:
            self.logger.info(
                f"    [CACHE] Skipping '{name}' in "
                f"{self._rel_path(filepath)}:{lineno} "
                f"(reason: {reason})"
            )
            return True

        self._invalidate_entry(cache_key)
        return False


    def _self_resolvable_blockers(self, cache_key, blockers, blocker_origins=None):
        """Return whether blockers are all same-file scoped bundle blockers."""
        if not blockers or not isinstance(cache_key, tuple) or len(cache_key) < 2:
            return False, set(), ""

        filepath = _cache_key_filepath(cache_key)
        candidate_symbol = _cache_key_symbol(cache_key)
        name = _symbol_name(candidate_symbol)
        if not filepath or not name or name == "*" or not os.path.exists(filepath):
            return False, set(blockers or set()), "unsupported cache key"

        active_blockers, _ = self._filter_active_blockers(
            _symbol_display(candidate_symbol),
            blockers,
            entry_filepath=filepath,
            blocker_origins=blocker_origins,
        )
        if not active_blockers:
            return False, set(), "no active blockers"

        try:
            with open(filepath) as f:
                tree = ast.parse(f.read())
            def_names, use_stmts, _stmt_location, _all_stmts, _class_body_sids = (
                _build_unified_def_use(tree)
            )
        except Exception as e:
            return False, set(active_blockers), f"def-use unavailable: {e}"

        bundle_cache = {}

        def bundle_for(symbol):
            symbol = _coerce_scoped_name(symbol)
            if symbol in bundle_cache:
                return bundle_cache[symbol]
            defining_sid = None
            for sid, names in def_names.items():
                if symbol in names:
                    defining_sid = sid
                    break
            if defining_sid is None:
                bundle_cache[symbol] = None
                return None
            bundle_stmts, bundle_names = _compute_name_bundle(symbol, def_names, use_stmts)
            if len(bundle_stmts) > self.MAX_BUNDLE_SIZE:
                bundle_cache[symbol] = None
                return None
            bundle_cache[symbol] = (bundle_stmts, bundle_names)
            return bundle_cache[symbol]

        candidate_bundle = bundle_for(candidate_symbol)
        if candidate_bundle is None:
            return False, set(active_blockers), "candidate bundle unavailable"
        _candidate_stmts, candidate_names = candidate_bundle

        retry_names = {candidate_symbol}
        self_blocker_names = set()
        external = set()
        entry_abs = os.path.abspath(filepath)

        for blocker in active_blockers:
            blocker_name = None
            blocker_scope = None
            mod = None
            if is_blocker_kind(blocker, "dep"):
                mod, blocker_scope, blocker_name = self._parse_dep_blocker_full(blocker)
            elif is_blocker_kind(blocker, "direct"):
                mod, blocker_scope, blocker_name = self._parse_direct_blocker_full(blocker)
            if not mod or not blocker_name:
                external.add(blocker)
                continue

            blocker_path = self._module_to_filepath(mod)
            if not blocker_path or os.path.abspath(blocker_path) != entry_abs:
                external.add(blocker)
                continue

            if blocker_scope is None:
                blocker_scope = self._scope_for_existing_name(mod, blocker_name)
            if blocker_scope is None:
                external.add(blocker)
                continue
            blocker_symbol = _scoped_name(blocker_scope, blocker_name)

            same_bundle = blocker_symbol in candidate_names
            if not same_bundle:
                blocker_bundle = bundle_for(blocker_symbol)
                if blocker_bundle is not None:
                    _blocker_stmts, blocker_names = blocker_bundle
                    same_bundle = candidate_symbol in blocker_names

            if same_bundle:
                retry_names.add(blocker_symbol)
                self_blocker_names.add(_symbol_display(blocker_symbol))
            else:
                external.add(blocker)

        if external or not self_blocker_names:
            detail = ", ".join(sorted(external)) if external else "no same-bundle blockers"
            return False, external, detail

        return True, retry_names, ", ".join(sorted(self_blocker_names))


    def _scope_label(self, scope_parts):
        return ".".join(scope_parts) if scope_parts else ""

    def _origin_identities_for_name(self, filepath, module, name):
        info = self._scoped_symbols_in_file_cached(filepath)
        scopes = info.get("defs_by_name", {}).get(name, set())
        if scopes:
            return {(module, scope, name) for scope in scopes}
        return {(module, "", name)}

    def _scoped_symbols_in_file_cached(self, filepath):
        if filepath in self._scoped_symbol_cache:
            return self._scoped_symbol_cache[filepath]

        empty = {
            "defs_by_name": {},
            "refs_by_symbol": {},
        }
        if not filepath or not os.path.exists(filepath):
            self._scoped_symbol_cache[filepath] = empty
            return empty

        try:
            with open(filepath) as f:
                tree = ast.parse(f.read())
            def_names, use_stmts, _stmt_location, _all_stmts, _class_body_sids = _build_unified_def_use(tree)
        except Exception:
            self._scoped_symbol_cache[filepath] = empty
            return empty

        defs_by_name = {}
        refs_by_symbol = {}
        for symbols in def_names.values():
            for symbol in symbols:
                scope, name = _coerce_scoped_name(symbol)
                if name and name != "*":
                    defs_by_name.setdefault(name, set()).add(scope)

        for dependency_symbol, user_sids in use_stmts.items():
            dependency_symbol = _coerce_scoped_name(dependency_symbol)
            for sid in user_sids:
                for dependent_symbol in def_names.get(sid, set()):
                    dependent_symbol = _coerce_scoped_name(dependent_symbol)
                    refs_by_symbol.setdefault(dependent_symbol, set()).add(dependency_symbol)

        info = {
            "defs_by_name": defs_by_name,
            "refs_by_symbol": refs_by_symbol,
        }
        self._scoped_symbol_cache[filepath] = info
        return info

    def _scoped_local_ref_edge_alive(
        self,
        dependency_mod,
        dependency_scope,
        dependency_name,
        dependent_mod,
        dependent_scope,
        dependent_name,
    ):
        if dependency_mod != dependent_mod:
            return False
        filepath = self._module_to_filepath(dependent_mod)
        if not filepath or not os.path.exists(filepath):
            return False
        info = self._scoped_symbols_in_file_cached(filepath)
        if dependency_scope not in info.get("defs_by_name", {}).get(dependency_name, set()):
            return False
        if dependent_scope not in info.get("defs_by_name", {}).get(dependent_name, set()):
            return False
        return _scoped_name(dependency_scope, dependency_name) in info.get("refs_by_symbol", {}).get(
            (dependent_scope, dependent_name), set()
        )

    def _scoped_class_member_edge_alive(
        self, dependency_mod, dependency_scope, dependency_name, dependent_mod, dependent_scope, dependent_name
    ):
        if dependency_mod != dependent_mod or not dependency_scope:
            return False
        filepath = self._module_to_filepath(dependent_mod)
        if not filepath or not os.path.exists(filepath):
            return False
        info = self._scoped_symbols_in_file_cached(filepath)
        if dependency_scope not in info.get("defs_by_name", {}).get(dependency_name, set()):
            return False
        return _scoped_name(dependency_scope, dependency_name) in info.get("refs_by_symbol", {}).get(
            (dependent_scope, dependent_name), set()
        )

    def _scoped_class_attr_edge_alive(
        self, dependency_mod, dependency_scope, dependency_name, dependent_mod, dependent_scope, dependent_name
    ):
        if dependency_mod != dependent_mod or not dependency_scope:
            return False
        filepath = self._module_to_filepath(dependent_mod)
        if not filepath or not os.path.exists(filepath):
            return False
        info = self._scoped_symbols_in_file_cached(filepath)
        if dependency_scope not in info.get("defs_by_name", {}).get(dependency_name, set()):
            return False
        return _scoped_name(dependency_scope, dependency_name) in info.get("refs_by_symbol", {}).get(
            (dependent_scope, dependent_name), set()
        )

    def _find_unified_blocker_nodes(self, module, name, origin_scope=None):
        """Find blocker nodes in the scope-aware unified dependency graph."""
        if not module or not name or name == "*":
            return set()
        dependents = self._get_or_build_name_dependents()
        if origin_scope is not None:
            start_nodes = {_graph_symbol(module, origin_scope, name)}
        else:
            fpath = self._module_to_filepath(module)
            scopes = set()
            if fpath:
                scopes = self._scoped_symbols_in_file_cached(fpath).get("defs_by_name", {}).get(name, set())
            start_nodes = {_graph_symbol(module, scope, name) for scope in scopes} or {_graph_symbol(module, "", name)}

        roots = set()
        for start in sorted(start_nodes, key=_graph_sort_key):
            direct_deps = sorted(dependents.get(start, set()), key=_graph_sort_key)
            for first in direct_deps:
                if not self._unified_edge_still_alive(start, first):
                    continue
                branch_roots = set()
                first_existing = None
                seen = set()
                queue = [first]
                while queue:
                    cur = queue.pop(0)
                    if cur in seen or cur == start:
                        continue
                    seen.add(cur)
                    cur_mod = _graph_module(cur)
                    cur_scope = _graph_scope(cur)
                    cur_name = _graph_name(cur)
                    if not self._node_currently_exists(cur_mod, cur_name, scope=cur_scope):
                        continue
                    cur_scoped = _graph_symbol(cur_mod, cur_scope, cur_name)
                    if first_existing is None:
                        first_existing = cur_scoped
                    if self._node_is_live(cur_mod, cur_name, scope=cur_scope):
                        branch_roots.add(cur_scoped)
                        continue
                    for nxt in sorted(dependents.get(cur, set()), key=_graph_sort_key):
                        if nxt in seen:
                            continue
                        if self._unified_edge_still_alive(cur, nxt):
                            queue.append(nxt)
                if branch_roots:
                    roots.update(branch_roots)
                elif first_existing:
                    roots.add(first_existing)
        return roots

    def _get_or_build_name_dependents(self):
        """Build and cache the unified reverse local-name dependency graph."""
        if self._name_dependents_cache is not None:
            return self._name_dependents_cache

        dependents, edge_types, nodes = build_unified_name_dependents(
            self._symbol_graph,
            self._cross_imports,
        )
        self._name_dependents_cache = dependents
        self._name_dependent_edge_types = edge_types
        self._name_dependent_nodes = nodes
        edge_count = sum(len(v) for v in dependents.values())
        edge_type_counts = {
            edge_type: sum(1 for types in edge_types.values() if edge_type in types)
            for edge_type in (
                "module-attr",
                "class-member",
                "class-attr",
                "annotation",
                "imported-class-member",
                "static-import",
            )
        }
        module_attr_edges = edge_type_counts["module-attr"]
        self._blocker_graph_stats["module_attr_edges"] = module_attr_edges
        self._blocker_graph_stats["class_member_edges"] = edge_type_counts["class-member"]
        self._blocker_graph_stats["class_attr_edges"] = edge_type_counts["class-attr"]
        self._blocker_graph_stats["annotation_edges"] = edge_type_counts["annotation"]
        self._blocker_graph_stats["reexport_edges"] = edge_type_counts["static-import"]
        module_count = len(self._symbol_graph.module_infos) if self._symbol_graph else 0
        self.logger.info(
            f"  [NAME-DEPS] built unified name dependents: {len(nodes)} nodes, "
            f"{edge_count} edges across {module_count} symbol modules "
            f"and {len(self._cross_imports)} import target modules "
            f"({module_attr_edges} module-attr, "
            f"{edge_type_counts['class-member']} class-member, "
            f"{edge_type_counts['class-attr']} class-attr, "
            f"{edge_type_counts['annotation']} annotation, "
            f"{edge_type_counts['static-import']} static-import edges)"
        )
        return dependents

    def _invalidate_name_dependents_cache(self):
        self._name_dependents_cache = None
        self._name_dependent_edge_types = None
        self._name_dependent_nodes = None

    def _node_is_live(self, module, name, scope=None):
        if not self._symbol_graph:
            return False
        return bool(self._symbol_graph.is_live_symbol(module, name, scope or ""))

    def _node_currently_exists(self, module, name, scope=None):
        fpath = self._module_to_filepath(module)
        if not fpath:
            return False
        if scope is not None:
            if self._scoped_name_defined_in_file_cached(fpath, scope, name):
                return True
            if scope:
                return False
        elif self._scoped_name_defined_in_file_cached(fpath, "", name):
            return True
        return self._name_imported_in_file_cached(fpath, name)

    def _unified_edge_still_alive(self, dependency, dependent):
        dependency = _graph_symbol(_graph_module(dependency), _graph_scope(dependency), _graph_name(dependency))
        dependent = _graph_symbol(_graph_module(dependent), _graph_scope(dependent), _graph_name(dependent))
        edge_types = (self._name_dependent_edge_types or {}).get((dependency, dependent), set())
        if not edge_types:
            return True
        dep_mod, dep_scope, dep_name = dependency
        dependent_mod, dependent_scope, dependent_name = dependent
        if "static-import" in edge_types:
            alive, _ = self._static_import_edge_alive(
                dependent_mod, dep_mod, dep_name, dependent_name, local_scope=dependent_scope
            )
            if alive:
                return True
        if "local-ref" in edge_types:
            if self._scoped_local_ref_edge_alive(
                dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name
            ):
                return True
            if self._scoped_class_member_edge_alive(
                dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name
            ):
                return True
            if self._scoped_class_attr_edge_alive(
                dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name
            ):
                return True
        if "module-attr" in edge_types and dep_scope == "":
            if self._module_attr_edge_alive(
                dep_mod, dep_name, dependent_mod, dependent_name, dependent_scope=dependent_scope
            ):
                return True
        if "class-member" in edge_types:
            if self._scoped_class_member_edge_alive(
                dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name
            ):
                return True
        if "class-attr" in edge_types:
            if self._scoped_class_attr_edge_alive(
                dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name
            ):
                return True
        if "annotation" in edge_types:
            if self._annotation_edge_alive(dep_mod, dep_scope, dep_name, dependent_mod, dependent_scope, dependent_name):
                return True
        return False

    def _module_attr_edge_alive(
        self, dependency_mod, dependency_name, dependent_mod, dependent_name, dependent_scope=""
    ):
        filepath = self._module_to_filepath(dependent_mod)
        if not filepath or not os.path.exists(filepath):
            return False
        refs_by_symbol = self._scoped_module_attr_refs_in_file_cached(filepath)
        return (dependency_mod, dependency_name) in refs_by_symbol.get(
            (dependent_scope or "", dependent_name), set()
        )


    def _scoped_module_attr_refs_in_file_cached(self, filepath):
        cache_key = (filepath, "__scoped_module_attr__")
        if cache_key in self._module_attr_ref_cache:
            return self._module_attr_ref_cache[cache_key]
        refs_by_symbol = {}
        try:
            with open(filepath) as f:
                tree = ast.parse(f.read())
        except Exception:
            self._module_attr_ref_cache[cache_key] = refs_by_symbol
            return refs_by_symbol

        resolve_imported_module = lambda stmt, alias_name: self._resolve_imported_module_alias(
            stmt, filepath, alias_name
        )
        alias_bindings = collect_scoped_alias_bindings(
            tree,
            resolve_imported_module=resolve_imported_module,
        )
        known_modules = getattr(getattr(self, "_symbol_graph", None), "known_modules", set())
        try:
            def_names, _use_stmts, _stmt_location, all_stmts, _class_body_sids = _build_unified_def_use(tree)
        except Exception:
            self._module_attr_ref_cache[cache_key] = refs_by_symbol
            return refs_by_symbol
        for sid, symbols in def_names.items():
            stmt = all_stmts.get(sid)
            if stmt is None:
                continue
            for symbol in symbols:
                scope, name = _coerce_scoped_name(symbol)
                refs = collect_direct_module_attr_refs(
                    stmt,
                    alias_bindings,
                    known_modules,
                    scope=scope,
                )
                if not refs:
                    continue
                refs_by_symbol.setdefault((scope or "", name), set()).update(refs)
        self._module_attr_ref_cache[cache_key] = refs_by_symbol
        return refs_by_symbol

    def _annotation_edge_alive(
        self, dependency_mod, dependency_scope, dependency_name, dependent_mod, dependent_scope, dependent_name
    ):
        if dependency_mod != dependent_mod:
            return False
        filepath = self._module_to_filepath(dependent_mod)
        if not filepath or not os.path.exists(filepath):
            return False
        refs_by_symbol = self._annotation_refs_in_file_cached(filepath)
        return (dependency_scope or "", dependency_name) in refs_by_symbol.get(
            (dependent_scope or "", dependent_name), set()
        )

    def _annotation_refs_in_file_cached(self, filepath):
        if filepath in self._annotation_ref_cache:
            return self._annotation_ref_cache[filepath]
        refs_by_symbol = {}
        try:
            with open(filepath) as f:
                tree = ast.parse(f.read())
        except Exception:
            self._annotation_ref_cache[filepath] = refs_by_symbol
            return refs_by_symbol
        refs_by_symbol = collect_future_annotation_refs(tree)
        self._annotation_ref_cache[filepath] = refs_by_symbol
        return refs_by_symbol

    def _format_dep_symbol(self, module, scope, name):
        return f"{module}.{scope}.{name}" if scope else f"{module}.{name}"

    def _dep_blocker_id(self, module, name, scope=None):
        return make_dep_blocker(module, name, scope=scope) if module and name else None

    def _direct_blocker_id(self, module, name, scope=None):
        return make_direct_blocker(module, name, scope=scope) if module and name else None

    def _parse_direct_blocker_full(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "direct":
            return None, None, None
        return parsed.get("module"), parsed.get("scope"), parsed.get("name")

    def _parse_dep_blocker_full(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "dep":
            return None, None, None
        return parsed.get("module"), parsed.get("scope"), parsed.get("name")

    def _parse_dep_blocker(self, blocker):
        mod, _scope, name = self._parse_dep_blocker_full(blocker)
        return mod, name

    def _parse_oracle_import_blocker(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "oracle_import":
            return None, None, None, None, ""
        return (
            parsed.get("consumer_module"), parsed.get("provider_module"),
            parsed.get("source_name"), parsed.get("local_name"),
            parsed.get("local_scope") or "",
        )

    def _parse_oracle_module_blocker(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "oracle_module":
            return None, None, None, ""
        return (
            parsed.get("consumer_module"), parsed.get("provider_module"),
            parsed.get("source_name"), parsed.get("local_scope") or "",
        )

    def _parse_oracle_attr_blocker(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "oracle_attr":
            return None, "", None, None, None
        return (
            parsed.get("consumer_module"), parsed.get("consumer_scope") or "",
            parsed.get("provider_module"), parsed.get("attr_name"),
            parsed.get("consumer_symbol"),
        )

    def _parse_oracle_name_blocker(self, blocker):
        parsed = parse_blocker_id(blocker)
        if parsed.get("kind") != "oracle_name":
            return None, "", None, None
        return (
            parsed.get("consumer_module"), parsed.get("consumer_scope") or "",
            parsed.get("missing_name"), parsed.get("consumer_symbol"),
        )

    def _scope_for_existing_name(self, module, name, preferred_scope=None):
        fpath = self._module_to_filepath(module)
        if not fpath:
            return None
        scopes = self._scoped_symbols_in_file_cached(fpath).get("defs_by_name", {}).get(name, set())
        if preferred_scope is not None and preferred_scope in scopes:
            return preferred_scope
        if "" in scopes:
            return ""
        if len(scopes) == 1:
            return next(iter(scopes))
        return None

    def _scoped_dep_node(self, module, name, preferred_scope=None):
        scope = self._scope_for_existing_name(module, name, preferred_scope=preferred_scope)
        if scope is None:
            return (module, name)
        return (module, scope, name)

    def _current_dep_blocker_ids_for_subject(self, module, name, origin_scope=None):
        if not module or not name:
            return set()
        ids = set()
        for dep_node in self._find_unified_blocker_nodes(module, name, origin_scope=origin_scope):
            if len(dep_node) == 3:
                mod, scope, dep_name = dep_node
            else:
                mod, dep_name = dep_node
                scope = None
            ids.add(self._dep_blocker_id(mod, dep_name, scope=scope))
        return ids

    def _current_dep_blocker_ids_for_entry(self, name, entry_filepath):
        module = self._resolve_current_module_name(entry_filepath) if entry_filepath else None
        return self._current_dep_blocker_ids_for_subject(module, name)

    def _blockers_still_alive(self, name, blockers, entry_filepath=None, blocker_origins=None):
        """Check whether cached blockers still justify skipping a candidate."""
        active, dead = self._filter_active_blockers(
            name,
            blockers,
            entry_filepath=entry_filepath,
            blocker_origins=blocker_origins,
        )
        if active:
            blocker, reason = next(iter(active.items()))
            return True, reason
        if dead:
            self.logger.info(f"    [CACHE-INVAL] '{name}': blockers gone -> {', '.join(dead)}")
        return False, f"all dead: {dead}"

    def _filter_active_blockers(self, name, blockers, entry_filepath=None, blocker_origins=None):
        """Return still-active blockers with reasons plus dead descriptions."""
        if not blockers:
            return {}, ["no blockers (reason unknown - retry)"]

        blocker_origins = blocker_origins or {}
        current_dep_blockers = None
        needs_primary_dep_check = any(
            is_blocker_kind(b, "dep") and not blocker_origins.get(b)
            for b in blockers
        )
        if entry_filepath and needs_primary_dep_check:
            current_dep_blockers = self._current_dep_blocker_ids_for_entry(name, entry_filepath)
        current_dep_blockers_by_origin = {}

        active = {}
        dead = []
        for blocker in blockers:
            alive, reason = self._blocker_still_alive(
                name,
                blocker,
                entry_filepath=entry_filepath,
                current_dep_blockers=current_dep_blockers,
                blocker_origins=blocker_origins.get(blocker),
                current_dep_blockers_by_origin=current_dep_blockers_by_origin,
            )
            if alive:
                active[blocker] = reason
            else:
                dead.append(reason)
        return active, dead

    def _oracle_symbol_ref_alive(self, consumer_mod, consumer_scope, consumer_symbol, referenced_name):
        if not consumer_mod or not consumer_symbol or not referenced_name:
            return False
        fpath = self._module_to_filepath(consumer_mod)
        if not fpath or not os.path.exists(fpath):
            return False
        info = self._scoped_symbols_in_file_cached(fpath)
        refs = info.get("refs_by_symbol", {}).get((consumer_scope or "", consumer_symbol), set())
        return any(_symbol_name(ref) == referenced_name for ref in refs)

    def _oracle_attr_ref_alive(self, consumer_mod, consumer_scope, consumer_symbol, attr_name):
        if not consumer_mod or not consumer_symbol or not attr_name:
            return False
        fpath = self._module_to_filepath(consumer_mod)
        if not fpath or not os.path.exists(fpath):
            return False
        try:
            with open(fpath) as f:
                tree = ast.parse(f.read())
        except Exception:
            return False

        class AttrVisitor(ast.NodeVisitor):
            def __init__(self):
                self.found = False

            def visit_Attribute(self, node):
                if isinstance(node.ctx, ast.Load) and node.attr == attr_name:
                    self.found = True
                    return
                self.generic_visit(node)

        for scope, name, stmt in self._iter_scoped_runtime_defs(tree):
            if (scope or "", name) != (consumer_scope or "", consumer_symbol):
                continue
            visitor = AttrVisitor()
            visitor.visit(stmt)
            if visitor.found:
                return True
        return False

    def _oracle_blocker_still_alive(self, blocker):
        kind = blocker_kind(blocker)
        if kind == "oracle_import":
            consumer_mod, provider_mod, source_name, local_name, local_scope = (
                self._parse_oracle_import_blocker(blocker)
            )
            if not (consumer_mod and provider_mod and source_name and local_name):
                return False, f"{blocker}(invalid oracle import blocker)"
            alive, reason = self._static_import_edge_alive(
                consumer_mod, provider_mod, source_name, local_name, local_scope=local_scope
            )
            if alive:
                return True, f"{blocker}: {reason}"
            return False, f"{blocker}({reason})"

        if kind == "oracle_module":
            consumer_mod, provider_mod, local_name, local_scope = self._parse_oracle_module_blocker(blocker)
            if not (consumer_mod and provider_mod and local_name):
                return False, f"{blocker}(invalid oracle module blocker)"
            imported_name = provider_mod.split(".", 1)[0]
            alive, reason = self._static_import_edge_alive(
                consumer_mod, provider_mod, imported_name, local_name, local_scope=local_scope
            )
            if alive:
                return True, f"{blocker}: {reason}"
            return False, f"{blocker}({reason})"

        if kind == "oracle_attr":
            consumer_mod, consumer_scope, provider_mod, attr_name, consumer_symbol = self._parse_oracle_attr_blocker(blocker)
            if not (consumer_mod and attr_name and consumer_symbol):
                return False, f"{blocker}(invalid oracle attr blocker)"
            consumer_label = _symbol_display((consumer_scope, consumer_symbol))
            if provider_mod:
                if self._module_attr_edge_alive(provider_mod, attr_name, consumer_mod, consumer_symbol, dependent_scope=consumer_scope):
                    return True, f"{blocker}: {consumer_mod}.{consumer_label} still references {provider_mod}.{attr_name}"
                return False, f"{blocker}({consumer_mod}.{consumer_label} no longer references {provider_mod}.{attr_name})"
            if self._oracle_attr_ref_alive(consumer_mod, consumer_scope, consumer_symbol, attr_name):
                return True, f"{blocker}: {consumer_mod}.{consumer_label} still references attribute {attr_name}"
            return False, f"{blocker}({consumer_mod}.{consumer_label} no longer references attribute {attr_name})"

        if kind == "oracle_name":
            consumer_mod, consumer_scope, missing_name, consumer_symbol = self._parse_oracle_name_blocker(blocker)
            if not (consumer_mod and missing_name and consumer_symbol):
                return False, f"{blocker}(invalid oracle name blocker)"
            consumer_label = _symbol_display((consumer_scope, consumer_symbol))
            if self._oracle_symbol_ref_alive(consumer_mod, consumer_scope, consumer_symbol, missing_name):
                return True, f"{blocker}: {consumer_mod}.{consumer_label} still references {missing_name}"
            return False, f"{blocker}({consumer_mod}.{consumer_label} no longer references {missing_name})"

        return False, f"{blocker}(unknown oracle blocker type)"

    def _blocker_still_alive(
        self,
        name,
        blocker,
        entry_filepath=None,
        current_dep_blockers=None,
        blocker_origins=None,
        current_dep_blockers_by_origin=None,
    ):
        kind = blocker_kind(blocker)
        if kind == "dep":
            mod, blocker_scope, sname = self._parse_dep_blocker_full(blocker)
            if not mod or not sname:
                return False, f"{blocker}(invalid dep blocker)"
            if blocker_origins:
                origin_cache = current_dep_blockers_by_origin if current_dep_blockers_by_origin is not None else {}
                dead_origins = []
                for origin in sorted(blocker_origins):
                    if len(origin) == 2:
                        origin_module, origin_name = origin
                        origin_scope = None
                    else:
                        origin_module, origin_scope, origin_name = origin
                    origin_key = (origin_module, origin_scope, origin_name)
                    if origin_key not in origin_cache:
                        origin_cache[origin_key] = self._current_dep_blocker_ids_for_subject(
                            origin_module, origin_name, origin_scope=origin_scope
                        )
                    origin_label = (
                        f"{origin_module}.{origin_scope}.{origin_name}"
                        if origin_scope
                        else f"{origin_module}.{origin_name}"
                    )
                    if blocker in origin_cache[origin_key]:
                        return True, (
                            f"{blocker} still reachable from blame "
                            f"{origin_label}"
                        )
                    dead_origins.append(origin_label)
                detail = ", ".join(dead_origins[:3])
                suffix = f", ...+{len(dead_origins) - 3}" if len(dead_origins) > 3 else ""
                return False, f"{blocker}(no longer reachable from blame origins: {detail}{suffix})"
            if current_dep_blockers is not None:
                if blocker in current_dep_blockers:
                    return True, f"{blocker} still reachable from candidate and on disk"
                return False, f"{blocker}(no longer reachable from candidate)"
            if blocker_scope is not None:
                if self._scope_for_existing_name(mod, sname, preferred_scope=blocker_scope) == blocker_scope:
                    return True, f"{blocker} still on disk"
                return False, f"{blocker}(removed from {mod}.{blocker_scope})"
            if self._node_currently_exists(mod, sname):
                return True, f"{blocker} still on disk"
            return False, f"{blocker}(removed from {mod})"

        if kind == "direct":
            mod, blocker_scope, sname = self._parse_direct_blocker_full(blocker)
            if not sname:
                return False, f"{blocker}(invalid direct blocker)"
            fpath = self._module_to_filepath(mod) if mod else entry_filepath
            if not fpath:
                return False, f"{blocker}(no entry file)"
            if blocker_scope is not None:
                if self._node_currently_exists(mod, sname, scope=blocker_scope):
                    return True, f"{blocker} still present"
                return False, f"{blocker}(removed from {mod}.{blocker_scope})"
            if (self._scoped_name_defined_in_file_cached(fpath, "", sname)
                    or self._name_imported_in_file_cached(fpath, sname)):
                return True, f"{blocker} still present"
            return False, f"{blocker}(removed)"

        if is_oracle_blocker(blocker):
            return self._oracle_blocker_still_alive(blocker)

        if kind == "cycle":
            cyc_mod = parse_blocker_id(blocker).get("module")
            fpath = entry_filepath or self._module_to_filepath(cyc_mod)
            if fpath and self._name_imported_in_file_cached(fpath, name):
                return True, f"{blocker}: '{name}' still imported by {cyc_mod}"
            return False, f"{blocker}('{name}' no longer imported by {cyc_mod})"

        return False, f"{blocker}(unknown blocker type - retry)"


    def _blocker_wake_key(self, blocker, entry_filepath=None):
        kind = blocker_kind(blocker)
        if kind in {"dep", "direct", "cycle"}:
            return blocker
        if kind == "oracle_import":
            consumer_mod, _provider_mod, _source_name, local_name, local_scope = (
                self._parse_oracle_import_blocker(blocker)
            )
            return make_import_wake_key(consumer_mod, local_name, local_scope=local_scope)
        if kind == "oracle_module":
            consumer_mod, _provider_mod, source_name, local_scope = self._parse_oracle_module_blocker(blocker)
            return make_import_wake_key(consumer_mod, source_name, local_scope=local_scope)
        if kind == "oracle_attr":
            consumer_mod, consumer_scope, _provider_mod, _attr_name, consumer_symbol = self._parse_oracle_attr_blocker(blocker)
            if consumer_mod and consumer_symbol:
                if consumer_scope:
                    return f"{consumer_mod}:{consumer_scope}.{consumer_symbol}"
                return f"{consumer_mod}.{consumer_symbol}"
            return None
        if kind == "oracle_name":
            consumer_mod, consumer_scope, _missing_name, consumer_symbol = self._parse_oracle_name_blocker(blocker)
            if consumer_mod and consumer_symbol:
                if consumer_scope:
                    return f"{consumer_mod}:{consumer_scope}.{consumer_symbol}"
                return f"{consumer_mod}.{consumer_symbol}"
            return None
        return None

    def _static_import_edge_alive(self, importer_mod, target_mod, source_name, local_name, local_scope=None):
        fpath = self._module_to_filepath(importer_mod)
        if not fpath or not os.path.exists(fpath):
            return False, f"file removed: {fpath}"
        edge = (target_mod, source_name, local_scope or "", local_name)
        legacy_edge = (target_mod, source_name, local_name)
        edges = self._import_edges_in_file_cached(fpath)
        if edge in edges or legacy_edge in edges:
            return True, (
                f"'{_symbol_display((local_scope or '', local_name))}' still imported from {target_mod}.{source_name} "
                f"by {os.path.basename(fpath)}"
            )
        return False, (
            f"'{_symbol_display((local_scope or '', local_name))}' no longer imported from {target_mod}.{source_name} "
            f"by {os.path.basename(fpath)}"
        )

    def _import_edges_in_file_cached(self, filepath):
        """Return exact import edges as (target_module, source_name, local_scope, local_name)."""
        if not filepath or not os.path.exists(filepath):
            return set()
        if filepath not in self._import_edge_cache:
            try:
                with open(filepath) as f:
                    tree = ast.parse(f.read())
                def_names, _use_stmts, _stmt_location, _all_stmts, _class_body_sids = _build_unified_def_use(tree)
            except Exception:
                self._import_edge_cache[filepath] = set()
                return set()
            edges = set()
            for stmt in ast.walk(tree):
                if isinstance(stmt, ast.Import):
                    stmt_symbols = def_names.get(id(stmt), set())
                    for alias in stmt.names:
                        target_mod = alias.name.split(".")[0]
                        source_name = target_mod
                        local_name = alias.asname or source_name
                        local_symbols = {
                            _coerce_scoped_name(symbol)
                            for symbol in stmt_symbols
                            if _symbol_name(symbol) == local_name
                        } or {_scoped_name("", local_name)}
                        for local_scope, local_name_ in local_symbols:
                            edges.add((target_mod, source_name, local_scope, local_name_))
                elif isinstance(stmt, ast.ImportFrom):
                    target_mod = self._resolve_import_from_module(stmt, filepath)
                    if not target_mod:
                        continue
                    stmt_symbols = def_names.get(id(stmt), set())
                    for alias in stmt.names:
                        source_name = alias.name
                        local_name = alias.asname or source_name
                        local_symbols = {
                            _coerce_scoped_name(symbol)
                            for symbol in stmt_symbols
                            if _symbol_name(symbol) == local_name
                        } or {_scoped_name("", local_name)}
                        for local_scope, local_name_ in local_symbols:
                            edges.add((target_mod, source_name, local_scope, local_name_))
            self._import_edge_cache[filepath] = edges
        return self._import_edge_cache[filepath]

    def _name_imported_in_file_cached(self, filepath, name):
        """Check whether 'filepath' imports 'name' — uses per-prune-cycle cache."""
        if not filepath or not os.path.exists(filepath):
            return False
        if filepath not in self._import_cache:
            try:
                with open(filepath) as f:
                    tree = ast.parse(f.read())
            except Exception:
                self._import_cache[filepath] = set()
                return False
            names = set()
            for stmt in ast.walk(tree):
                if isinstance(stmt, ast.ImportFrom):
                    names.update(a.asname or a.name for a in stmt.names)
                elif isinstance(stmt, ast.Import):
                    names.update(a.name.split(".")[0] for a in stmt.names)
            self._import_cache[filepath] = names
        return name in self._import_cache[filepath]

    def _name_still_imported_by(self, importer_mod, name):
        """Check if importer_mod still imports 'name' (reads disk, cached per prune cycle)."""
        filepath = self._module_to_filepath(importer_mod)
        return self._name_imported_in_file_cached(filepath, name)

    def _scoped_name_defined_in_file_cached(self, filepath, scope, name):
        """Check whether filepath defines the exact scoped symbol."""
        if not filepath or not os.path.exists(filepath) or not name:
            return False
        if not hasattr(self, "_defined_cache"):
            self._defined_cache = {}
        if filepath not in self._defined_cache:
            try:
                with open(filepath) as f:
                    tree = ast.parse(f.read())
            except Exception:
                self._defined_cache[filepath] = set()
                return False
            scoped_names = set()
            try:
                def_names, _use_stmts, _stmt_location, _all_stmts, _class_body_sids = _build_unified_def_use(tree)
                for defined in def_names.values():
                    scoped_names.update({_coerce_scoped_name(symbol) for symbol in defined})
            except Exception:
                for stmt in tree.body:
                    scoped_names.update({_scoped_name("", raw) for raw in _names_defined_by_stmt(stmt)})
            self._defined_cache[filepath] = scoped_names
        return _scoped_name(scope, name) in self._defined_cache[filepath]

    def _module_to_filepath(self, module_name):
        """Convert a dotted module name to its .py filepath using package_roots.

        Handles both modules (numpy._core.numeric → numpy/_core/numeric.py)
        and packages (numpy._core → numpy/_core/__init__.py).
        """
        if not module_name:
            return None
        base = module_name.split(".", 1)[0]
        root = self._package_roots.get(base)
        if not root:
            return None
        rel_parts = module_name.split(".")[1:]
        if not rel_parts:
            return os.path.join(root, "__init__.py")
        candidate = os.path.join(root, *rel_parts)
        if os.path.isdir(candidate):
            return os.path.join(candidate, "__init__.py")
        return candidate + ".py"

    def _defined_names_for_wake(self, tree):
        try:
            def_names, _, _, _, _ = _build_unified_def_use(tree)
        except Exception as e:
            self.logger.debug("[WAKE-MULTI] failed to collect defined names: %s", e)
            return set()
        symbols = set()
        for defined in def_names.values():
            symbols.update(
                _coerce_scoped_name(symbol)
                for symbol in defined
                if _symbol_name(symbol) not in {"__all__", "*"}
            )
        return symbols

    def _wake_removed_defined_names(
        self, module, before_defs, tree, candidate_names=None, current_filepath=None, context=""
    ):
        after_defs = self._defined_names_for_wake(tree)
        before_symbols = {_coerce_scoped_name(symbol) for symbol in (before_defs or set())}
        after_symbols = {_coerce_scoped_name(symbol) for symbol in (after_defs or set())}
        removed = before_symbols - after_symbols
        side_effect_removed = set()
        if candidate_names is not None:
            candidate_symbols = {
                _coerce_scoped_name(symbol)
                for symbol in candidate_names
                if _symbol_name(symbol) not in {"__all__", "*"}
            }
            side_effect_removed = removed - candidate_symbols
        if not removed:
            return set()

        symbols = sorted(removed, key=_symbol_sort_key)
        local_woke = set()
        label = f"{context} " if context else ""
        self.logger.info(
            "    [WAKE-MULTI] %smodule=%s removed_defs=%s",
            label, module, ", ".join(_symbol_display(s) for s in symbols[:20]),
        )
        if side_effect_removed:
            side_symbols = sorted(side_effect_removed, key=_symbol_sort_key)
            self.logger.info(
                "    [WAKE-MULTI] %smodule=%s side_effect_removed_defs=%s",
                label, module, ", ".join(_symbol_display(s) for s in side_symbols[:20]),
            )
        for removed_symbol in symbols:
            removed_scope, removed_name = removed_symbol
            try:
                local_woke.update(
                    self._wake_up_blocked(
                        module,
                        removed_name,
                        removed_scope=removed_scope,
                        current_filepath=current_filepath,
                    )
                )
            except Exception as e:
                self.logger.warning(
                    "    [WAKE-MULTI] _wake_up_blocked(%s, %s) failed: %s",
                    module, _symbol_display(removed_symbol), e,
                )
        return local_woke

    def _sweep_unblocked_failures(self):
        """Revisit completed files whose cached blockers have disappeared on disk.

        Uses convergence-based stagnation tracking: requeue entries with dead
        blockers only while global progress is being made. With deterministic
        scheduling, one full sweep without progress is a fixed point.
        """
        # 1. Track global stagnation
        if self._progress_version > self._sweep_last_progress_version:
            self._sweep_stagnation = 0
            self._sweep_last_progress_version = self._progress_version
        else:
            self._sweep_stagnation += 1

        if self._sweep_stagnation >= 1:
            if self._failure_entries:
                self.logger.info(
                    "  [CACHE-SWEEP] %d stagnant sweep → stop "
                    "(progress_version=%d, last_progress_version=%d, %d cached failures remain)",
                    self._sweep_stagnation, self._progress_version,
                    self._sweep_last_progress_version, len(self._failure_entries),
                )
            return False

        # 2. Sweep cached failures whose blockers have disappeared.
        # Only requeue entries where blockers are gone or blocker=0. Same-file
        # bundle self-blockers are promoted only by precise wake events.
        woke = 0
        skipped_alive = 0
        failure_entries = sorted(
            self._failure_entries.items(),
            key=lambda item: tuple(str(part) for part in item[0]),
        )
        for cache_key, entry in failure_entries:
            blockers = entry.get("blockers", set())

            if not blockers:
                # blocker=0: isolated entries are skipped during normal rounds,
                # but still get one risk-based final-sweep retry.
                swept_keys = getattr(self, "_zero_final_swept_keys", set())
                if cache_key in swept_keys:
                    skipped_alive += 1
                    self.logger.info(
                        "    [CACHE-SWEEP] '%s' in %s blocker=0 already swept -> skip",
                        _cache_key_display(cache_key), self._rel_path(_cache_key_filepath(cache_key)),
                    )
                    continue
                swept_keys.add(cache_key)
                self._zero_final_swept_keys = swept_keys
                stats = getattr(self, "_zero_retry_stats", None)
                if stats is not None:
                    stats["zero_final_sweep_attempts"] += 1
                self.logger.info(
                    "    [CACHE-SWEEP] '%s' in %s blocker=0 -> requeue for retry",
                    _cache_key_display(cache_key), self._rel_path(_cache_key_filepath(cache_key)),
                )
            else:
                # Check if blockers are still alive
                if entry.get("blocker_origins"):
                    alive, reason = self._blockers_still_alive(
                        _cache_key_display(cache_key),
                        blockers,
                        entry_filepath=entry.get("filepath"),
                        blocker_origins=entry.get("blocker_origins"),
                    )
                else:
                    alive, reason = self._blockers_still_alive(
                        _cache_key_display(cache_key), blockers, entry_filepath=entry.get("filepath")
                    )
                if alive:
                    skipped_alive += 1
                    continue
                self.logger.info(
                    "    [CACHE-SWEEP] '%s' in %s blockers gone -> requeue for retry",
                    _cache_key_display(cache_key), self._rel_path(_cache_key_filepath(cache_key)),
                )

            old_entry = self._invalidate_entry(cache_key)
            if old_entry:
                fp = old_entry.get("filepath")
                if fp:
                    self._dirty_files.add(fp)
                    self._woke_names.setdefault(fp, set()).add(_cache_key_symbol(cache_key))
                    woke += 1
        if woke:
            self.logger.info(
                "  [CACHE-SWEEP] requeued %d entries (skipped %d with live blockers)",
                woke, skipped_alive,
            )
        return woke > 0

    def _invalidate_entry(self, cache_key):
        """Remove a FailureEntry and clean up reverse index.  Returns the old entry or None.

        cache_key is (filepath, name) — ensures files with same-named symbols
        don't share cache entries.
        """
        entry = self._failure_entries.pop(cache_key, None)
        if entry:
            blockers = entry.get("blockers", set())
            for b in blockers:
                self._blocked_by.get(b, set()).discard(cache_key)
                wake_key = self._blocker_wake_key(b, entry.get("filepath"))
                if wake_key and wake_key != b:
                    self._blocked_by.get(wake_key, set()).discard(cache_key)
            self.logger.debug(
                f"    [CACHE-INVAL] '{cache_key}': entry removed (was blocked by {blockers})"
            )
        return entry

    def _wake_up_blocked(self, module, removed_name, removed_scope=None, current_filepath=None):
        """After successful removal, wake up entries blocked by this scoped symbol."""
        keys = []
        if module:
            if removed_scope:
                keys.append(f"{module}:{removed_scope}.{removed_name}")
                keys.append(self._dep_blocker_id(module, removed_name, scope=removed_scope))
                keys.append(self._direct_blocker_id(module, removed_name, scope=removed_scope))
            keys.extend([
                f"{module}.{removed_name}",
                self._dep_blocker_id(module, removed_name),
                self._direct_blocker_id(module, removed_name),
                make_import_wake_key(module, removed_name, local_scope=removed_scope or ""),
                make_cycle_blocker(module),
            ])
        keys = [key for key in keys if key]
        all_blocked = set()
        hits = []
        matched_keys_by_cache = {}
        for key in keys:
            blocked = self._blocked_by.pop(key, set())
            if blocked:
                hits.append(f"{key}→{len(blocked)}names")
            for cache_key in blocked:
                matched_keys_by_cache.setdefault(cache_key, set()).add(key)
            all_blocked |= blocked

        fully_woken = set()
        partially_woken = set()
        remaining_by_cache = {}
        matched_by_cache = {}
        retry_names_by_cache = {}
        local_woke_names = set()
        for cache_key in all_blocked:
            entry = self._failure_entries.get(cache_key)
            if not entry:
                continue

            old_blockers = entry.get("blockers", set())
            matched_keys = matched_keys_by_cache.get(cache_key, set())
            matched_blockers = {
                blocker for blocker in old_blockers
                if blocker in matched_keys
                or self._blocker_wake_key(blocker, entry.get("filepath")) in matched_keys
            }
            matched_by_cache[cache_key] = matched_blockers
            remaining = old_blockers - matched_blockers
            active_remaining, _ = self._filter_active_blockers(
                _cache_key_display(cache_key),
                remaining,
                entry_filepath=entry.get("filepath"),
                blocker_origins=entry.get("blocker_origins"),
            )
            remaining = set(active_remaining)
            remaining_by_cache[cache_key] = remaining

            if remaining:
                self_resolved, retry_names, detail = self._self_resolvable_blockers(
                    cache_key,
                    remaining,
                    blocker_origins=entry.get("blocker_origins"),
                )
                if self_resolved:
                    remaining_by_cache[cache_key] = set()
                    retry_names_by_cache[cache_key] = retry_names
                    self.logger.info(
                        "    [SELF-BLOCKER] '%s' in %s self-resolvable blockers: %s -> requeue",
                        _cache_key_display(cache_key), self._rel_path(_cache_key_filepath(cache_key)), detail,
                    )
                    self._invalidate_entry(cache_key)
                    fully_woken.add(cache_key)
                    if current_filepath:
                        fp = entry.get("filepath")
                        if fp and fp == current_filepath:
                            local_woke_names.update(retry_names)
                        elif fp:
                            self._dirty_files.add(fp)
                            self._woke_names.setdefault(fp, set()).update(retry_names)
                else:
                    for blocker in old_blockers - remaining:
                        self._blocked_by.get(blocker, set()).discard(cache_key)
                        wake_key = self._blocker_wake_key(blocker, entry.get("filepath"))
                        if wake_key and wake_key != blocker:
                            self._blocked_by.get(wake_key, set()).discard(cache_key)
                    entry["blockers"] = remaining
                    old_origins = entry.get("blocker_origins") or {}
                    if old_origins:
                        remaining_origins = {
                            blocker: set(origins)
                            for blocker, origins in old_origins.items()
                            if blocker in remaining and origins
                        }
                        if remaining_origins:
                            entry["blocker_origins"] = remaining_origins
                        else:
                            entry.pop("blocker_origins", None)
                    partially_woken.add(cache_key)
            else:
                self._invalidate_entry(cache_key)
                fully_woken.add(cache_key)
                if current_filepath:
                    fp = entry.get("filepath")
                    names_to_retry = retry_names_by_cache.get(cache_key, {_cache_key_symbol(cache_key)})
                    if fp and fp == current_filepath:
                        local_woke_names.update(names_to_retry)
                    elif fp:
                        self._dirty_files.add(fp)
                        self._woke_names.setdefault(fp, set()).update(names_to_retry)

        if all_blocked:
            parts = []
            if fully_woken:
                full_names = sorted({_cache_key_display(ck) for ck in fully_woken})
                parts.append(f"fully-woken {len(fully_woken)}: {', '.join(full_names[:5])}")
            if partially_woken:
                partial_names = sorted({_cache_key_display(ck) for ck in partially_woken})
                parts.append(
                    f"partial-woken {len(partially_woken)}: {', '.join(partial_names[:5])}"
                )
            detail = "; ".join(parts) if parts else ""
            self.logger.info(
                f"    [WAKE] '{module}.{removed_name}' removed → "
                f"tried {len(keys)} keys, hit {len(hits)}: {', '.join(hits)}, "
                f"{detail}"
            )
            self._log_wake_details(
                fully_woken, partially_woken, matched_by_cache, remaining_by_cache
            )
        elif any(is_blocker_kind(k, "dep", "cycle") for k in keys):
            self.logger.debug(
                f"    [WAKE] '{module}.{removed_name}' → no blocked entries found "
                f"(tried {[k for k in keys if isinstance(k, str) and k.startswith('<')][:3]})"
            )
        return local_woke_names

    def _format_cache_key_for_log(self, cache_key):
        try:
            filepath = _cache_key_filepath(cache_key)
            name = _cache_key_display(cache_key)
        except Exception:
            return repr(cache_key)
        display = filepath
        try:
            if isinstance(filepath, str):
                for lib_path in self.library_paths:
                    lib_abs = os.path.abspath(lib_path)
                    if filepath.startswith(lib_abs):
                        display = os.path.join(
                            os.path.basename(lib_abs),
                            os.path.relpath(filepath, lib_abs),
                        )
                        break
                else:
                    display = os.path.basename(filepath)
        except Exception:
            display = str(filepath)
        return f"{display}:{name}"

    def _format_blockers_for_log(self, blockers, limit=4):
        blockers = sorted(str(b) for b in (blockers or set()))
        if not blockers:
            return "none"
        shown = blockers[:limit]
        suffix = f", ...+{len(blockers) - limit}" if len(blockers) > limit else ""
        return "; ".join(shown) + suffix

    def _log_wake_details(self, fully_woken, partially_woken, matched_by_cache, remaining_by_cache):
        if fully_woken:
            for cache_key in sorted(fully_woken, key=lambda ck: self._format_cache_key_for_log(ck))[:8]:
                self.logger.info(
                    "      [WAKE-DETAIL] fully %s matched=%s",
                    self._format_cache_key_for_log(cache_key),
                    self._format_blockers_for_log(matched_by_cache.get(cache_key)),
                )
            if len(fully_woken) > 8:
                self.logger.info("      [WAKE-DETAIL] fully ... +%d more", len(fully_woken) - 8)
        if partially_woken:
            for cache_key in sorted(partially_woken, key=lambda ck: self._format_cache_key_for_log(ck))[:8]:
                self.logger.info(
                    "      [WAKE-DETAIL] partial %s matched=%s remaining=%s",
                    self._format_cache_key_for_log(cache_key),
                    self._format_blockers_for_log(matched_by_cache.get(cache_key)),
                    self._format_blockers_for_log(remaining_by_cache.get(cache_key)),
                )
            if len(partially_woken) > 8:
                self.logger.info("      [WAKE-DETAIL] partial ... +%d more", len(partially_woken) - 8)

    def _rel_path(self, filepath):
        """Return a short relative path for logging, e.g. 'pandas/core/api.py'."""
        if not filepath:
            return "?"
        for pkg_name, pkg_root in self._package_roots.items():
            if filepath.startswith(pkg_root):
                return os.path.relpath(filepath, os.path.dirname(pkg_root))
        return os.path.basename(filepath)

    def _resolve_current_module_name(self, filepath):
        if not filepath:
            return None
        filepath = os.path.abspath(filepath)
        if filepath in self._module_name_cache:
            return self._module_name_cache[filepath]
        module = None
        if self._symbol_graph is not None:
            module = getattr(self._symbol_graph, "path_to_module", {}).get(filepath)
            if module:
                self._module_name_cache[filepath] = module
                return module
        for pkg_name, pkg_root in self._package_roots.items():
            if filepath.startswith(pkg_root):
                rel = os.path.relpath(filepath, pkg_root)
                if rel.endswith(".py"):
                    rel = rel[:-3]
                parts = [p for p in rel.split(os.sep) if p and p != "__init__"]
                module = pkg_name if not parts else ".".join([pkg_name] + parts)
                break
        self._module_name_cache[filepath] = module
        return module

    def _resolve_import_from_module(self, node, filepath):
        if not isinstance(node, ast.ImportFrom):
            return None
        if node.level == 0:
            return node.module
        current = self._resolve_current_module_name(filepath)
        if not current:
            return None
        current_parts = current.split(".")
        # For non-__init__.py files, _resolve_current_module_name returns
        # the full module path (e.g. numpy._core.numeric), but relative
        # imports resolve from the *package* (e.g. numpy._core).
        # Strip the last component for regular modules.
        if not filepath.replace(os.sep, "/").endswith("/__init__.py"):
            if len(current_parts) > 1:
                current_parts = current_parts[:-1]
        up = max(node.level - 1, 0)
        base_parts = current_parts[: len(current_parts) - up] if up else current_parts
        if node.module:
            return ".".join(base_parts + node.module.split("."))
        return ".".join(base_parts)

    def _candidate_exports_for_star_import(self, node, filepath):
        target_module = self._resolve_import_from_module(node, filepath)
        if not target_module:
            return []
        # Step 1: importlib 获取完整导出名候选（运行时命名空间，含 __all__、动态生成名）
        export_candidates = None
        try:
            mod = importlib.import_module(target_module)
            if hasattr(mod, "__all__") and isinstance(mod.__all__, (list, tuple)):
                export_candidates = set(name for name in mod.__all__ if isinstance(name, str))
            else:
                export_candidates = set(
                    name for name in dir(mod) if isinstance(name, str) and not name.startswith("_")
                )
        except Exception:
            pass
        # Step 2: AST 解析当前文件，获取实际存在的顶层定义名
        current_defined = self._get_current_defined_names(target_module)
        # Step 3: 取交集（importlib 完整性 ∩ AST 当前状态）
        if export_candidates is not None and current_defined is not None:
            result = export_candidates & current_defined
        elif current_defined is not None:
            result = current_defined
        elif export_candidates is not None:
            result = export_candidates
        else:
            return []
        return sorted(result)

    def _resolve_module_filepath(self, module_name):
        """将点分模块名（如 numpy._core.numeric）解析为 .py 文件路径。"""
        parts = module_name.split(".")
        for lib_dir in self.library_paths:
            # library_paths 已经包含顶层包名（如 .../numpy），
            # 需要去掉模块名中与 lib_dir 基名匹配的前缀
            pkg_name = os.path.basename(lib_dir.rstrip(os.sep))
            rel_parts = parts
            if parts[0] == pkg_name and len(parts) > 1:
                rel_parts = parts[1:]
            elif parts[0] == pkg_name and len(parts) == 1:
                # 模块就是包本身 → __init__.py
                init = os.path.join(lib_dir, "__init__.py")
                if os.path.exists(init):
                    return init
                continue
            # package/__init__.py
            pkg_path = os.path.join(lib_dir, *rel_parts, "__init__.py")
            if os.path.exists(pkg_path):
                return pkg_path
            # module.py
            if rel_parts:
                mod_path = os.path.join(lib_dir, *rel_parts[:-1], rel_parts[-1] + ".py")
                if os.path.exists(mod_path):
                    return mod_path
        return None

    def _build_star_import_dag(self):
        """构建文件级 star import 依赖图。

        返回 {filepath: set(dependency_filepaths)}。
        边的含义：filepath 中的 import * 依赖 dependency_filepath 提供的名字。
        """
        dep_graph = {}  # filepath -> set of dependency filepaths
        star_files = set()

        # 收集所有包含 * 失败条目的文件
        for cache_key, entry in sorted(
            self._failure_entries.items(),
            key=lambda item: tuple(str(part) for part in item[0]),
        ):
            if cache_key[1] != "*":
                continue
            filepath_star = cache_key[0]
            if not os.path.exists(filepath_star):
                continue
            star_files.add(filepath_star)

        # 对每个文件解析 AST，找 star import 的目标文件
        for filepath_star in sorted(star_files):
            try:
                with open(filepath_star) as f:
                    tree = ast.parse(f.read())
            except Exception:
                continue
            deps = set()
            for stmt in ast.walk(tree):
                if not isinstance(stmt, ast.ImportFrom):
                    continue
                if not any(a.name == "*" for a in stmt.names):
                    continue
                # 解析目标模块 → 文件路径
                target_module = self._resolve_import_from_module(stmt, filepath_star)
                if target_module:
                    target_path = self._resolve_module_filepath(target_module)
                    if target_path and os.path.exists(target_path):
                        deps.add(target_path)
            dep_graph[filepath_star] = deps

        self.logger.info(
            f"  [STAR-DAG] Built star import DAG: "
            f"{len(dep_graph)} files, "
            f"{sum(len(d) for d in dep_graph.values())} edges"
        )
        return dep_graph

    def _topo_sort_files(self, dep_graph):
        """拓扑排序 star import 依赖图，返回叶子优先的文件列表。

        使用 Kahn 算法（BFS）。叶子节点（无依赖）先处理。
        循环依赖时，将剩余节点按原顺序追加。
        """
        if not dep_graph:
            return []

        # 收集所有节点（包括只作为依赖、不在 dep_graph 中的文件）
        all_nodes = set(dep_graph.keys())
        for deps in dep_graph.values():
            all_nodes.update(deps)

        # 计算入度（只统计在 dep_graph 中的节点间的边）
        in_degree = {n: 0 for n in sorted(all_nodes)}
        # 反向图：dep -> [dependent_files]
        reverse = {n: [] for n in sorted(all_nodes)}
        for filepath, deps in sorted(dep_graph.items()):
            for dep in sorted(deps):
                if dep in all_nodes:
                    in_degree[filepath] = in_degree.get(filepath, 0)
                    reverse.setdefault(dep, []).append(filepath)
                    in_degree[filepath] += 1

        # Kahn BFS：入度为 0 的先出队
        from collections import deque
        queue = deque(sorted(n for n, d in in_degree.items() if d == 0))
        result = []
        while queue:
            node = queue.popleft()
            # 只输出在 dep_graph 中的文件（有 * 需要展开的）
            if node in dep_graph:
                result.append(node)
            newly_ready = []
            for neighbor in sorted(reverse.get(node, [])):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    newly_ready.append(neighbor)
            queue.extend(sorted(newly_ready))

        # 循环依赖：剩余未处理的节点按稳定顺序追加
        remaining = sorted(n for n in dep_graph if n not in set(result))
        if remaining:
            self.logger.debug(
                f"  [STAR-DAG] Cycle detected, appending {len(remaining)} files in stable order"
            )
            result.extend(remaining)

        self.logger.info(
            f"  [STAR-DAG] Topo sort order: "
            f"{[os.path.basename(os.path.dirname(f)) + '/' + os.path.basename(f) for f in result]}"
        )
        return result

    def _get_current_defined_names(self, module_name, _visited=None):
        """解析目标模块的当前 .py 文件，返回顶层定义名集合。

        对于 from .xxx import * 形式的 star import，会递归解析子模块
        以获取完整的当前可用名字集合（而不是直接跳过）。
        _visited 用于防止循环递归。
        """
        if _visited is None:
            _visited = set()
        if module_name in _visited:
            return set()
        _visited.add(module_name)
        target_path = self._resolve_module_filepath(module_name)
        if not target_path or not os.path.exists(target_path):
            return None  # C 扩展或文件不存在，交给 importlib 处理
        try:
            with open(target_path) as f:
                tree = ast.parse(f.read())
        except Exception:
            return None
        defined = set()
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined.add(stmt.name)
            elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                t = stmt.targets[0]
                if isinstance(t, ast.Name) and not t.id.startswith("_"):
                    defined.add(t.id)
            elif isinstance(stmt, ast.ImportFrom):
                for alias in stmt.names:
                    if alias.name == "*":
                        # 递归解析子模块的 star import，而不是跳过
                        sub_module = self._resolve_import_from_module(stmt, target_path)
                        if sub_module:
                            sub_names = self._get_current_defined_names(sub_module, _visited)
                            if sub_names is not None:
                                defined.update(sub_names)
                        continue
                    name = alias.asname if alias.asname else alias.name
                    if not name.startswith("_"):
                        defined.add(name)
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    name = alias.asname if alias.asname else alias.name
                    if not name.startswith("_"):
                        defined.add(name)
        return defined

    def _dd_list(self, nodes_list, root_tree, filepath):
        i = len(nodes_list) - 1
        trials = 0
        while i >= 0:
            if trials >= self.MAX_NODE_TRIALS_PER_FILE:
                return
            node = nodes_list[i]

            removed_node = nodes_list.pop(i)

            if self._write_tree(root_tree, filepath) and self._test():
                print(f"  Pruned node {type(node).__name__} at index {i}")
            else:
                nodes_list.insert(i, removed_node)
                self._dd_node(node, root_tree, filepath)

            i -= 1
            trials += 1

    def _dd_node(self, node, root_tree, filepath):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names):
                exports = self._candidate_exports_for_star_import(node, filepath)
                if exports:
                    old_names = node.names
                    node.names = [ast.alias(name=name, asname=None) for name in exports]
                    if self._write_tree(root_tree, filepath) and self._test():
                        print(f"  Expanded import * into {len(exports)} explicit names")
                    else:
                        node.names = old_names

            names = node.names
            if len(names) > 1:
                j = len(names) - 1
                while j >= 0:
                    if len(names) == 1:
                        break
                    removed_alias = names.pop(j)
                    if self._write_tree(root_tree, filepath) and self._test():
                        print(f"  Pruned import alias {removed_alias.name}")
                    else:
                        names.insert(j, removed_alias)
                    j -= 1

        if isinstance(node, ast.Assign):
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple):
                if isinstance(node.value, ast.Tuple) and len(node.targets[0].elts) == len(node.value.elts):
                    t_elts = node.targets[0].elts
                    v_elts = node.value.elts
                    k = len(t_elts) - 1
                    while k >= 0:
                        if len(t_elts) > 1:
                            r_t = t_elts.pop(k)
                            r_v = v_elts.pop(k)
                            if self._write_tree(root_tree, filepath) and self._test():
                                print(f"  Pruned assignment element {k}")
                            else:
                                t_elts.insert(k, r_t)
                                v_elts.insert(k, r_v)
                        k -= 1

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            original_body = node.body
            node.body = [ast.Pass()]
            if self._write_tree(root_tree, filepath) and self._test():
                print(f"  Pruned body of {getattr(node, 'name', 'unnamed block')} to pass")
            else:
                node.body = original_body
            return

    def cleanup(self):
        for bp in self.backup_paths:
            if os.path.exists(bp):
                if os.path.isdir(bp):
                    shutil.rmtree(bp)
                else:
                    os.remove(bp)
