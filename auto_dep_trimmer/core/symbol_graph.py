import ast
import importlib.util
import os
from dataclasses import dataclass, field


@dataclass
class Provider:
    kind: str
    module_name: str | None = None
    symbol_name: str | None = None
    node: ast.AST | None = None


@dataclass
class SymbolRecord:
    name: str
    node: ast.AST
    refs: set[str] = field(default_factory=set)
    scoped_refs: set[tuple[str, str]] = field(default_factory=set)
    external_refs: set[tuple[str, str]] = field(default_factory=set)
    imported_class_member_refs: set[tuple[str, str, str]] = field(default_factory=set)
    lines: set[int] = field(default_factory=set)
    provider: Provider | None = None


@dataclass
class ModuleInfo:
    module_name: str
    filepath: str
    tree: ast.Module
    symbols: dict[str, SymbolRecord] = field(default_factory=dict)
    providers: dict[str, Provider] = field(default_factory=dict)
    star_imports: list[str] = field(default_factory=list)
    literal_assignments: dict[str, ast.AST] = field(default_factory=dict)
    all_exports: set[str] | None = None
    all_exports_exact: bool = True
    loaded_names: set[str] = field(default_factory=set)
    covered_stmt_refs: set[str] = field(default_factory=set)
    covered_stmt_scoped_refs: set[tuple[str, str]] = field(default_factory=set)
    module_aliases: dict[str, str] = field(default_factory=dict)
    module_alias_imports: dict[str, set[str]] = field(default_factory=dict)
    class_member_refs: dict[str, set[str]] = field(default_factory=dict)
    class_attr_refs: dict[str, set[str]] = field(default_factory=dict)
    annotation_refs: dict[str, set[str]] = field(default_factory=dict)
    class_members: dict[str, set[str]] = field(default_factory=dict)
    class_member_nodes: dict[str, dict[str, ast.AST]] = field(default_factory=dict)
    scoped_symbol_refs: dict[tuple[str, str], set[tuple[str, str]]] = field(default_factory=dict)
    cross_imports: dict[str, dict[str, set[tuple[str, str]]]] = field(default_factory=dict)


def _collect_load_names(node):
    """Collect all Name ids used in Load context (iterative, no recursion)."""
    loads = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
    return loads


def collect_module_aliases(tree, resolve_imported_module=None):
    """Return aliases that are statically known to reference imported modules.

    Direct imports are always module aliases. For ``from X import y as z``, the
    caller must prove that ``X.y`` is a module before we treat ``z`` as one;
    otherwise regular objects such as ``from pandas import DataFrame`` would be
    misclassified.
    """
    aliases = {}
    for node in _iter_module_binding_stmts(getattr(tree, "body", [])):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    aliases[alias.asname] = alias.name
                else:
                    root = alias.name.split(".", 1)[0]
                    aliases[root] = root
            continue

        if not isinstance(node, ast.ImportFrom) or resolve_imported_module is None:
            continue
        for alias in node.names:
            if alias.name == "*":
                continue
            imported_module = resolve_imported_module(node, alias.name)
            if imported_module:
                aliases[alias.asname or alias.name] = imported_module
    return aliases


def collect_module_alias_imports(tree, resolve_imported_module=None):
    """Return local module aliases to the full module names proven imported."""
    imports = {}
    for node in _iter_module_binding_stmts(getattr(tree, "body", [])):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = alias.asname or alias.name.split(".", 1)[0]
                imports.setdefault(local_name, set()).add(alias.name)
                if not alias.asname:
                    imports[local_name].add(alias.name.split(".", 1)[0])
            continue

        if not isinstance(node, ast.ImportFrom) or resolve_imported_module is None:
            continue
        for alias in node.names:
            if alias.name == "*":
                continue
            imported_module = resolve_imported_module(node, alias.name)
            if imported_module:
                imports.setdefault(alias.asname or alias.name, set()).add(imported_module)
    return imports


def _function_local_bindings(node):
    """Collect names that shadow module aliases in one function scope."""
    bindings = set()
    global_names = set()

    for arg in (
        list(node.args.posonlyargs)
        + list(node.args.args)
        + list(node.args.kwonlyargs)
    ):
        bindings.add(arg.arg)
    if node.args.vararg:
        bindings.add(node.args.vararg.arg)
    if node.args.kwarg:
        bindings.add(node.args.kwarg.arg)

    class BindingVisitor(ast.NodeVisitor):
        def visit_Global(self, child):
            global_names.update(child.names)

        def visit_Name(self, child):
            if isinstance(child.ctx, ast.Store):
                bindings.add(child.id)

        def visit_Import(self, child):
            for alias in child.names:
                bindings.add(alias.asname or alias.name.split(".", 1)[0])

        def visit_ImportFrom(self, child):
            for alias in child.names:
                bindings.add(alias.asname or alias.name)

        def visit_FunctionDef(self, child):
            bindings.add(child.name)

        def visit_AsyncFunctionDef(self, child):
            bindings.add(child.name)

        def visit_ClassDef(self, child):
            bindings.add(child.name)

        def visit_Lambda(self, child):
            return

    visitor = BindingVisitor()
    for stmt in node.body:
        visitor.visit(stmt)
    return bindings - global_names


def _attribute_chain(node):
    attrs = []
    cur = node
    while isinstance(cur, ast.Attribute):
        attrs.append(cur.attr)
        cur = cur.value
    if not isinstance(cur, ast.Name):
        return None, []
    return cur.id, list(reversed(attrs))


def _module_name_available(module_name, known_modules=None, imported_modules=None):
    if not module_name:
        return False
    if imported_modules and module_name in imported_modules:
        return True
    if known_modules and module_name in known_modules:
        return True
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, AttributeError, ValueError, ModuleNotFoundError):
        return False


def _resolve_module_attr_chain(base_name, attrs, aliases, alias_imports=None, known_modules=None):
    if base_name not in aliases or not attrs:
        return None
    base_module = aliases[base_name]
    imported_modules = set((alias_imports or {}).get(base_name, set()))
    imported_modules.add(base_module)

    for split_idx in range(len(attrs) - 1, -1, -1):
        module_parts = [base_module] + attrs[:split_idx]
        module_name = ".".join(part for part in module_parts if part)
        attr_name = attrs[split_idx]
        if _module_name_available(module_name, known_modules, imported_modules):
            return module_name, attr_name
    return base_module, attrs[0]


def collect_direct_module_attr_refs(node, module_aliases, module_alias_imports=None, known_modules=None):
    """Collect proven module_alias[.submodule...].attr references from an AST node."""

    refs = set()

    def visit(child, aliases, alias_imports):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Decorators/defaults/annotations execute in the enclosing scope.
            for decorator in child.decorator_list:
                visit(decorator, aliases, alias_imports)
            for default in list(child.args.defaults) + [
                item for item in child.args.kw_defaults if item is not None
            ]:
                visit(default, aliases, alias_imports)
            if child.returns is not None:
                visit(child.returns, aliases, alias_imports)
            for arg in (
                list(child.args.posonlyargs)
                + list(child.args.args)
                + list(child.args.kwonlyargs)
            ):
                if arg.annotation is not None:
                    visit(arg.annotation, aliases, alias_imports)

            local_bindings = _function_local_bindings(child)
            body_aliases = {
                name: module
                for name, module in aliases.items()
                if name not in local_bindings
            }
            for stmt in child.body:
                visit(stmt, body_aliases, alias_imports)
            return

        if isinstance(child, ast.Lambda):
            local_names = {arg.arg for arg in child.args.args}
            lambda_aliases = {
                name: module
                for name, module in aliases.items()
                if name not in local_names
            }
            visit(child.body, lambda_aliases, alias_imports)
            return

        if isinstance(child, ast.Attribute):
            base_name, attrs = _attribute_chain(child)
            resolved = _resolve_module_attr_chain(
                base_name,
                attrs,
                aliases,
                alias_imports,
                known_modules,
            )
            if resolved:
                refs.add(resolved)
                return

        for grandchild in ast.iter_child_nodes(child):
            visit(grandchild, aliases, alias_imports)

    visit(node, dict(module_aliases), dict(module_alias_imports or {}))
    return refs


def _import_executing_child_lists(node):
    """Child statement lists executed while importing a module."""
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
    elif hasattr(ast, "TryStar") and isinstance(node, ast.TryStar):
        lists.append(node.body)
        lists.append(node.orelse)
        lists.append(node.finalbody)
    elif isinstance(node, (ast.With, ast.AsyncWith)):
        lists.append(node.body)
    elif isinstance(node, ast.ClassDef):
        lists.append(node.body)
    return lists


def _iter_import_executed_stmts(stmt_list):
    for stmt in stmt_list:
        yield stmt
        for child_list in _import_executing_child_lists(stmt):
            yield from _iter_import_executed_stmts(child_list)


def _iter_module_binding_stmts(stmt_list):
    """Yield statements that bind names in the import-time module namespace.

    We enter if/for/while/try/with bodies because those statement lists can run
    during module import. Function bodies are deliberately excluded by
    _import_executing_child_lists. Class bodies also execute during import, but
    their assignments bind class attributes rather than module globals; class
    body scope remains handled by HDD's scope-aware def-use graph.
    """
    for stmt in stmt_list:
        yield stmt
        for child_list in _import_executing_child_lists(stmt):
            if isinstance(stmt, ast.ClassDef):
                continue
            yield from _iter_module_binding_stmts(child_list)


def _scope_label(scope_parts):
    return ".".join(scope_parts) if scope_parts else ""


def _scoped_name(scope, name):
    return (scope or "", name)


def _graph_symbol(module, scope, name):
    return (module, scope or "", name)


def _build_parent_map(tree):
    parent_map = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent_map[child] = node
    return parent_map


def _names_defined_by_scoped_stmt(node):
    out = set()
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        out.add(node.name)
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                out.add(target.id)
            elif isinstance(target, ast.Tuple):
                for elt in ast.walk(target):
                    if isinstance(elt, ast.Name):
                        out.add(elt.id)
    elif isinstance(node, ast.AnnAssign) and isinstance(getattr(node, "target", None), ast.Name):
        out.add(node.target.id)
    elif isinstance(node, ast.Import):
        for alias in node.names:
            out.add(alias.asname or alias.name.split(".", 1)[0])
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            out.add(alias.asname or alias.name)
    return out


def _build_scoped_def_use(tree):
    """Build import-time scoped def-use maps for module and class scopes."""
    parent_map = _build_parent_map(tree)
    all_stmts = {}
    stmt_scopes = {}
    stmt_id_set = set()
    class_body_scopes = set()

    def collect(stmt_list, scope_parts=()):
        scope = _scope_label(scope_parts)
        for stmt in stmt_list:
            sid = id(stmt)
            all_stmts[sid] = stmt
            stmt_scopes[sid] = scope
            stmt_id_set.add(sid)
            if isinstance(stmt, ast.ClassDef):
                class_scope = _scope_label(scope_parts + (stmt.name,))
                class_body_scopes.add(class_scope)
            for child_list in _import_executing_child_lists(stmt):
                is_class_body = isinstance(stmt, ast.ClassDef) and child_list is stmt.body
                child_parts = scope_parts + (stmt.name,) if is_class_body else scope_parts
                collect(child_list, child_parts)

    collect(getattr(tree, "body", []))

    def_names = {}
    defined_symbols = set()
    for sid, stmt in all_stmts.items():
        scope = stmt_scopes.get(sid, "")
        raw_names = _names_defined_by_scoped_stmt(stmt)
        if not raw_names:
            continue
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
                    is_all = False
                    if isinstance(grandparent, ast.Assign):
                        is_all = (
                            len(grandparent.targets) == 1
                            and isinstance(grandparent.targets[0], ast.Name)
                            and grandparent.targets[0].id == "__all__"
                        )
                    elif isinstance(grandparent, ast.AugAssign):
                        is_all = isinstance(grandparent.target, ast.Name) and grandparent.target.id == "__all__"
                    if is_all:
                        enclosing = self._enclosing_tracked(node)
                        if enclosing is not None:
                            scope = stmt_scopes.get(id(enclosing), "")
                            self._note_use(resolve_ref(node.value, scope), enclosing)
            self.generic_visit(node)

    UseCollector().visit(tree)
    refs_by_sid = {}
    symbol_refs = {}
    for dependency_symbol, user_sids in use_stmts.items():
        for sid in user_sids:
            refs_by_sid.setdefault(sid, set()).add(dependency_symbol)
            for defined_symbol in def_names.get(sid, set()):
                if defined_symbol[1] and defined_symbol[1] != "*":
                    symbol_refs.setdefault(defined_symbol, set()).add(dependency_symbol)
    return def_names, use_stmts, refs_by_sid, symbol_refs


def _names_defined_by_target(target):
    names = set()
    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            names.update(_names_defined_by_target(elt))
    return names


def _names_defined_by_module_stmt(node):
    names = set()
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        names.add(node.name)
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            names.update(_names_defined_by_target(target))
    elif isinstance(node, ast.AnnAssign):
        names.update(_names_defined_by_target(node.target))
    elif isinstance(node, ast.Import):
        for alias in node.names:
            names.add(alias.asname or alias.name.split(".", 1)[0])
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            names.add(alias.asname or alias.name)
    return names


def _class_member_names(class_node):
    members = set()
    for stmt in class_node.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            members.add(stmt.name)
        elif isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                members.update(_names_defined_by_target(target))
        elif isinstance(stmt, ast.AnnAssign):
            members.update(_names_defined_by_target(stmt.target))
    return members


def collect_class_members(tree):
    """Return class member indexes keyed by full class scope labels."""
    members_by_class = {}
    nodes_by_class = {}

    def collect(stmt_list, scope_parts=()):
        for stmt in stmt_list:
            if isinstance(stmt, ast.ClassDef):
                class_parts = scope_parts + (stmt.name,)
                class_scope = _scope_label(class_parts)
                members = set()
                member_nodes = {}
                for child in stmt.body:
                    for name in _names_defined_by_module_stmt(child):
                        members.add(name)
                        member_nodes[name] = child
                members_by_class[class_scope] = members
                nodes_by_class[class_scope] = member_nodes
                collect(stmt.body, class_parts)
                continue
            for child_list in _import_executing_child_lists(stmt):
                collect(child_list, scope_parts)

    collect(getattr(tree, "body", []) or [])
    return members_by_class, nodes_by_class


def _decorator_name(decorator):
    if isinstance(decorator, ast.Name):
        return decorator.id
    if isinstance(decorator, ast.Attribute):
        return decorator.attr
    if isinstance(decorator, ast.Call):
        return _decorator_name(decorator.func)
    return ""


def _method_receiver_names(method_node):
    decorators = {_decorator_name(item) for item in getattr(method_node, "decorator_list", [])}
    if "staticmethod" in decorators:
        return set()
    if not getattr(method_node, "args", None) or not method_node.args.args:
        return set()
    return {method_node.args.args[0].arg}


def _collect_receiver_member_refs(method_node, member_names):
    receivers = _method_receiver_names(method_node)
    if not receivers:
        return set()
    refs = set()

    class Visitor(ast.NodeVisitor):
        def visit_Attribute(self, child):
            if (
                isinstance(child.value, ast.Name)
                and child.value.id in receivers
                and child.attr in member_names
                and isinstance(child.ctx, ast.Load)
            ):
                refs.add(child.attr)
            self.generic_visit(child)

        def visit_FunctionDef(self, child):
            return

        def visit_AsyncFunctionDef(self, child):
            return

        def visit_ClassDef(self, child):
            return

        def visit_Lambda(self, child):
            return

    visitor = Visitor()
    for stmt in method_node.body:
        visitor.visit(stmt)
    return refs


def collect_class_member_refs(tree):
    """Return same-class member dependencies keyed by full dependent scope."""
    refs_by_symbol = {}

    def collect(stmt_list, scope_parts=()):
        for stmt in stmt_list:
            if isinstance(stmt, ast.ClassDef):
                class_parts = scope_parts + (stmt.name,)
                class_scope = _scope_label(class_parts)
                member_names = _class_member_names(stmt)
                if member_names:
                    for child in stmt.body:
                        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            continue
                        refs = _collect_receiver_member_refs(child, member_names)
                        if refs:
                            refs_by_symbol.setdefault((class_scope, child.name), set()).update(
                                (class_scope, ref) for ref in refs
                            )
                collect(stmt.body, class_parts)
                continue
            for child_list in _import_executing_child_lists(stmt):
                collect(child_list, scope_parts)

    collect(getattr(tree, "body", []) or [])
    return refs_by_symbol


def collect_class_attr_refs(tree):
    """Return explicit class attribute deps keyed by full dependent scope."""
    def_names, use_stmts, _refs_by_sid, _symbol_refs = _build_scoped_def_use(tree)
    defined_symbols = {symbol for symbols in def_names.values() for symbol in symbols}
    refs_by_symbol = {}
    for dependency_symbol, user_sids in use_stmts.items():
        if dependency_symbol not in defined_symbols or not dependency_symbol[0]:
            continue
        for sid in user_sids:
            for dependent_symbol in def_names.get(sid, set()):
                if dependent_symbol != dependency_symbol:
                    refs_by_symbol.setdefault(dependent_symbol, set()).add(dependency_symbol)
    return refs_by_symbol


def _has_future_annotations(tree):
    for stmt in getattr(tree, "body", []):
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            if any(alias.name == "annotations" for alias in stmt.names):
                return True
    return False


def _node_has_annotation(node):
    for child in ast.walk(node):
        if isinstance(child, ast.arg) and child.annotation is not None:
            return True
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.returns is not None:
            return True
        if isinstance(child, ast.AnnAssign) and child.annotation is not None:
            return True
    return False


def collect_future_annotation_refs(tree):
    """Return future-annotations dependencies as {dependent_name: {"annotations"}}."""
    if not _has_future_annotations(tree):
        return {}
    refs_by_name = {}
    for stmt in _iter_module_binding_stmts(getattr(tree, "body", [])):
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            continue
        if not _node_has_annotation(stmt):
            continue
        for defined_name in _names_defined_by_module_stmt(stmt):
            refs_by_name.setdefault(defined_name, set()).add("annotations")
    return refs_by_name


def _node_lines(node):
    start = getattr(node, "lineno", None)
    end = getattr(node, "end_lineno", start)
    if start is None or end is None:
        return set()
    return set(range(start, end + 1))


def _safe_literal_export_names(node):
    try:
        value = ast.literal_eval(node)
    except Exception:
        return None
    if isinstance(value, (list, tuple, set)):
        result = {item for item in value if isinstance(item, str)}
        return result
    return None


class LibrarySymbolGraph:
    def __init__(self, library_paths, covered_lines_map, target_usage=None):
        self.library_paths = [os.path.abspath(path) for path in library_paths]
        self.covered_lines_map = covered_lines_map or {}
        self.target_usage = target_usage or {}
        self.module_infos = {}
        self.path_to_module = {}
        self.library_roots = {}
        self.cross_imports = {}
        self.static_gatekeeper_graph_symbols = set()
        self.live_graph_symbols = set()
        self.live_symbols = {}
        self.static_gatekeeper = {}

        for library_path in self.library_paths:
            library_name = self._library_name_from_path(library_path)
            self.library_roots[library_name] = library_path

        self._build()
        self.static_gatekeeper_graph_symbols = self._compute_static_gatekeeper()
        self.live_graph_symbols = self._compute_live_symbols()
        self.static_gatekeeper = self._compat_symbols_by_module(self.static_gatekeeper_graph_symbols)
        self.live_symbols = self._compat_symbols_by_module(self.live_graph_symbols)

    def _library_name_from_path(self, library_path):
        base = os.path.basename(library_path)
        if base.endswith(".py"):
            return os.path.splitext(base)[0]
        return base

    def _module_name_from_path(self, library_name, library_root, filepath):
        rel = os.path.relpath(filepath, library_root)
        if rel.endswith(".py"):
            rel = rel[:-3]
        parts = [part for part in rel.split(os.sep) if part and part != "__init__"]
        if not parts:
            return library_name
        return ".".join([library_name] + parts)

    def _resolve_relative_module(self, current_module, module, level, alias_name=None, is_package=False):
        if level == 0:
            if module:
                return module
            if alias_name:
                return alias_name
            return None

        parts = current_module.split(".")
        base_parts = parts if is_package else parts[:-1]
        if level > 1:
            base_parts = base_parts[: len(base_parts) - (level - 1)]
        if module:
            return ".".join(base_parts + module.split("."))
        if alias_name:
            return ".".join(base_parts + [alias_name])
        return ".".join(base_parts) if base_parts else None

    def _resolve_imported_module_alias(self, current_module, filepath, stmt, alias_name):
        if not isinstance(stmt, ast.ImportFrom) or alias_name == "*":
            return None
        is_package = os.path.basename(filepath) == "__init__.py"
        base_module = self._resolve_relative_module(
            current_module,
            stmt.module,
            stmt.level,
            is_package=is_package,
        )
        if not base_module:
            return None
        candidate = f"{base_module}.{alias_name}"
        if candidate in getattr(self, "known_modules", set()):
            return candidate
        return None

    def _build(self):
        module_paths = []
        for library_path in self.library_paths:
            if os.path.isdir(library_path):
                library_name = self._library_name_from_path(library_path)
                for root, dirs, files in os.walk(library_path):
                    dirs.sort()
                    for filename in sorted(files):
                        if not filename.endswith(".py"):
                            continue
                        filepath = os.path.join(root, filename)
                        module_name = self._module_name_from_path(library_name, library_path, filepath)
                        self.path_to_module[filepath] = module_name
                        module_paths.append((module_name, filepath))
            elif os.path.isfile(library_path) and library_path.endswith(".py"):
                library_name = self._library_name_from_path(library_path)
                self.path_to_module[library_path] = library_name
                module_paths.append((library_name, library_path))

        self.known_modules = {module_name for module_name, _ in module_paths}
        for module_name, filepath in sorted(module_paths):
            info = self._parse_module(module_name, filepath)
            if info:
                self.module_infos[module_name] = info
        self._populate_imported_class_member_refs()
        self.cross_imports = self._build_cross_imports()

    def _has_class_member(self, module_name, class_name, member_name):
        info = self.module_infos.get(module_name)
        if not info:
            return False
        return member_name in info.class_members.get(class_name, set())

    def _collect_imported_class_member_refs(self, module_name, node):
        info = self.module_infos.get(module_name)
        if not info:
            return set()
        refs = set()

        def active_imported_classes(active_names):
            return {
                name
                for name in active_names
                if info.providers.get(name) and info.providers[name].kind == "import_symbol"
            }

        def note_attr(child, active_names):
            if not isinstance(child, ast.Attribute) or not isinstance(child.ctx, ast.Load):
                return
            base_name, attrs = _attribute_chain(child)
            if not base_name or base_name not in active_names or not attrs:
                return
            resolved = self.resolve_symbol(module_name, base_name)
            if not resolved:
                return
            provider_module, provider_symbol = resolved
            current_scope = provider_symbol
            for idx, attr_name in enumerate(attrs):
                if not self._has_class_member(provider_module, current_scope, attr_name):
                    return
                if idx == len(attrs) - 1:
                    refs.add((provider_module, current_scope, attr_name))
                    return
                current_scope = f"{current_scope}.{attr_name}"

        def visit(child, active_names):
            active_names = active_imported_classes(active_names)
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for decorator in child.decorator_list:
                    visit(decorator, active_names)
                for default in list(child.args.defaults) + [
                    item for item in child.args.kw_defaults if item is not None
                ]:
                    visit(default, active_names)
                if child.returns is not None:
                    visit(child.returns, active_names)
                for arg in (
                    list(child.args.posonlyargs)
                    + list(child.args.args)
                    + list(child.args.kwonlyargs)
                ):
                    if arg.annotation is not None:
                        visit(arg.annotation, active_names)
                body_names = active_names - _function_local_bindings(child)
                for stmt in child.body:
                    visit(stmt, body_names)
                return

            if isinstance(child, ast.Lambda):
                local_names = {arg.arg for arg in child.args.args}
                visit(child.body, active_names - local_names)
                return

            note_attr(child, active_names)
            for grandchild in ast.iter_child_nodes(child):
                visit(grandchild, active_names)

        visit(node, set(info.providers))
        return refs

    def _populate_imported_class_member_refs(self):
        for module_name, info in sorted(self.module_infos.items()):
            for record in info.symbols.values():
                record.imported_class_member_refs = self._collect_imported_class_member_refs(module_name, record.node)

    def _build_cross_imports(self):
        """Return static cross-file import edges discovered from parsed modules.

        Shape: {target_module: {importer_module: {source_name: {(scope, local_name)}}}}.
        These are first-class graph inputs for HDD's name-dependency graph.
        """
        cross_imports = {}
        for importer_mod, info in sorted(self.module_infos.items()):
            for local_name, provider in sorted(info.providers.items()):
                if not provider or provider.kind not in {"import_symbol", "import_module"}:
                    continue
                target_mod = provider.module_name
                if provider.kind == "import_module":
                    target_mod = (target_mod or "").split(".", 1)[0]
                    source_name = target_mod
                else:
                    source_name = provider.symbol_name
                if not target_mod or not source_name or target_mod == importer_mod:
                    continue
                bucket = (
                    cross_imports
                    .setdefault(target_mod, {})
                    .setdefault(importer_mod, {})
                    .setdefault(source_name, set())
                )
                bucket.add(("", local_name))
            for star_module in info.star_imports:
                if not star_module or star_module == importer_mod:
                    continue
                exported = self.export_names(star_module)
                if not exported:
                    bucket = (
                        cross_imports
                        .setdefault(star_module, {})
                        .setdefault(importer_mod, {})
                        .setdefault("*", set())
                    )
                    bucket.add(("", "*"))
                    continue
                local_names = set(info.providers)
                for dependent_name, record in sorted(info.symbols.items()):
                    for ref_scope, ref_name in sorted(record.scoped_refs):
                        if ref_scope or ref_name in local_names or ref_name not in exported:
                            continue
                        bucket = (
                            cross_imports
                            .setdefault(star_module, {})
                            .setdefault(importer_mod, {})
                            .setdefault(ref_name, set())
                        )
                        bucket.add(("", dependent_name))
        for target_mod, importer_map in cross_imports.items():
            for importer_mod, source_to_locals in importer_map.items():
                info = self.module_infos.get(importer_mod)
                if info is not None:
                    info.cross_imports.setdefault(target_mod, {}).update(source_to_locals)
        return cross_imports

    def _parse_module(self, module_name, filepath):
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source, filename=filepath)
        except Exception:
            return None

        info = ModuleInfo(module_name=module_name, filepath=filepath, tree=tree)
        resolve_imported_module = lambda stmt, alias_name: self._resolve_imported_module_alias(
            module_name, filepath, stmt, alias_name
        )
        info.module_aliases = collect_module_aliases(
            tree,
            resolve_imported_module=resolve_imported_module,
        )
        info.module_alias_imports = collect_module_alias_imports(
            tree,
            resolve_imported_module=resolve_imported_module,
        )
        info.class_member_refs = collect_class_member_refs(tree)
        info.class_attr_refs = collect_class_attr_refs(tree)
        info.annotation_refs = collect_future_annotation_refs(tree)
        info.class_members, info.class_member_nodes = collect_class_members(tree)
        _def_names, _use_stmts, refs_by_sid, scoped_symbol_refs = _build_scoped_def_use(tree)
        info.scoped_symbol_refs = scoped_symbol_refs
        is_package = os.path.basename(filepath) == "__init__.py"
        info.loaded_names = _collect_load_names(tree)
        covered_lines = self.covered_lines_map.get(filepath, set())

        def scoped_refs_for(node):
            return set(refs_by_sid.get(id(node), set()))

        def legacy_refs(scoped_refs):
            return {name for _scope, name in scoped_refs}

        for node in _iter_module_binding_stmts(tree.body):
            node_lines = _node_lines(node)
            if covered_lines and node_lines.intersection(covered_lines):
                scoped_refs = scoped_refs_for(node)
                info.covered_stmt_scoped_refs.update(scoped_refs)
                info.covered_stmt_refs.update(legacy_refs(scoped_refs))

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                provider = Provider(kind="local_symbol", module_name=module_name, symbol_name=node.name, node=node)
                record = SymbolRecord(
                    name=node.name,
                    node=node,
                    refs=_collect_load_names(node),
                    scoped_refs=scoped_refs_for(node),
                    external_refs=collect_direct_module_attr_refs(node, info.module_aliases, info.module_alias_imports, self.known_modules),
                    lines=node_lines,
                    provider=provider,
                )
                info.symbols[node.name] = record
                info.providers[node.name] = provider
                continue

            if isinstance(node, ast.Assign):
                literal_exports = None
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__":
                        literal_exports = _safe_literal_export_names(node.value)
                        if literal_exports is not None:
                            info.all_exports = set(literal_exports)
                            info.all_exports_exact = True
                for target in node.targets:
                    if not isinstance(target, ast.Name):
                        continue
                    name = target.id
                    provider = Provider(kind="local_symbol", module_name=module_name, symbol_name=name, node=node)
                    record = SymbolRecord(
                        name=name,
                        node=node,
                        refs=_collect_load_names(node.value),
                        scoped_refs=scoped_refs_for(node),
                        external_refs=collect_direct_module_attr_refs(node.value, info.module_aliases, info.module_alias_imports, self.known_modules),
                        lines=node_lines,
                        provider=provider,
                    )
                    info.symbols[name] = record
                    info.providers[name] = provider
                    try:
                        ast.literal_eval(node.value)
                    except Exception:
                        pass
                    else:
                        info.literal_assignments[name] = node.value
                continue

            if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
                info.all_exports_exact = False
                continue

            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                name = node.target.id
                scoped_refs = scoped_refs_for(node)
                provider = Provider(kind="local_symbol", module_name=module_name, symbol_name=name, node=node)
                record = SymbolRecord(
                    name=name,
                    node=node,
                    refs=_collect_load_names(node.value) if node.value is not None else set(),
                    scoped_refs=scoped_refs,
                    external_refs=(
                        collect_direct_module_attr_refs(node.value, info.module_aliases, info.module_alias_imports, self.known_modules)
                        if node.value is not None
                        else set()
                    ),
                    lines=node_lines,
                    provider=provider,
                )
                info.symbols[name] = record
                info.providers[name] = provider
                continue

            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                call = node.value
                if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name) and call.func.value.id == "__all__":
                    info.all_exports_exact = False
                elif isinstance(call.func, ast.Name) and call.func.id == "extend_all":
                    info.all_exports_exact = False

            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.asname:
                        local_name = alias.asname
                        provider_module = alias.name
                    else:
                        local_name = alias.name.split(".", 1)[0]
                        provider_module = local_name
                    provider = Provider(kind="import_module", module_name=provider_module, symbol_name=None, node=node)
                    record = SymbolRecord(name=local_name, node=node, refs=set(), scoped_refs=set(), lines=node_lines, provider=provider)
                    info.symbols[local_name] = record
                    info.providers[local_name] = provider
                continue

            if isinstance(node, ast.ImportFrom):
                if any(alias.name == "*" for alias in node.names):
                    target_module = self._resolve_relative_module(module_name, node.module, node.level, is_package=is_package)
                    if target_module:
                        info.star_imports.append(target_module)
                    continue

                for alias in node.names:
                    local_name = alias.asname or alias.name
                    target_module = self._resolve_relative_module(
                        module_name,
                        node.module,
                        node.level,
                        alias_name=alias.name if node.module is None else None,
                        is_package=is_package,
                    )
                    imported_module = self._resolve_imported_module_alias(module_name, filepath, node, alias.name)
                    if imported_module:
                        provider = Provider(
                            kind="import_module",
                            module_name=imported_module,
                            symbol_name=None,
                            node=node,
                        )
                    else:
                        provider = Provider(
                            kind="import_symbol",
                            module_name=target_module,
                            symbol_name=alias.name,
                            node=node,
                        )
                    record = SymbolRecord(name=local_name, node=node, refs=set(), scoped_refs=set(), lines=node_lines, provider=provider)
                    info.symbols[local_name] = record
                    info.providers[local_name] = provider

        return info

    def get_module_info_by_path(self, filepath):
        module_name = self.path_to_module.get(os.path.abspath(filepath))
        if not module_name:
            return None
        return self.module_infos.get(module_name)

    def export_names(self, module_name, seen=None):
        seen = seen or set()
        if module_name in seen:
            return set()
        seen.add(module_name)
        info = self.module_infos.get(module_name)
        if not info:
            return set()
        if info.all_exports is not None and info.all_exports_exact:
            return set(info.all_exports)

        exports = set(info.all_exports or set())
        exports.update({name for name in info.providers if not name.startswith("_")})
        for star_module in info.star_imports:
            exports.update(self.export_names(star_module, seen))
        return exports

    def resolve_symbol(self, module_name, symbol_name, seen=None):
        seen = seen or set()
        key = (module_name, symbol_name)
        if key in seen:
            return None
        seen.add(key)

        info = self.module_infos.get(module_name)
        if not info:
            return None

        provider = info.providers.get(symbol_name)
        if provider:
            if provider.kind == "local_symbol":
                return (module_name, symbol_name)
            if provider.kind == "import_symbol" and provider.module_name:
                resolved = self.resolve_symbol(provider.module_name, provider.symbol_name, seen)
                return resolved or (provider.module_name, provider.symbol_name)
            if provider.kind == "import_module":
                return (module_name, symbol_name)

        for star_module in info.star_imports:
            if symbol_name in self.export_names(star_module):
                resolved = self.resolve_symbol(star_module, symbol_name, seen)
                return resolved or (star_module, symbol_name)

        return None

    def resolve_root_export(self, library_name, symbol_name):
        return self.resolve_symbol(library_name, symbol_name)

    def import_render_for_root(self, library_name, symbol_name):
        info = self.module_infos.get(library_name)
        if not info:
            return None

        provider = info.providers.get(symbol_name)
        if provider and provider.kind == "local_symbol":
            literal_node = info.literal_assignments.get(symbol_name)
            if literal_node is not None:
                return ("literal", ast.unparse(literal_node))
            return None

        resolved = self.resolve_root_export(library_name, symbol_name)
        if not resolved:
            return None

        provider_module, provider_symbol = resolved
        if provider_module == library_name:
            literal_node = info.literal_assignments.get(provider_symbol)
            if literal_node is not None:
                return ("literal", ast.unparse(literal_node))
            return None

        relative_module = provider_module[len(library_name) + 1 :] if provider_module.startswith(f"{library_name}.") else provider_module
        return ("import", relative_module, provider_symbol, symbol_name)

    def _compat_symbols_by_module(self, graph_symbols):
        by_module = {module_name: set() for module_name in self.module_infos}
        for module_name, _scope, symbol_name in graph_symbols:
            by_module.setdefault(module_name, set()).add(symbol_name)
        return by_module

    def module_live_graph_symbols(self, module_name):
        return {symbol for symbol in self.live_graph_symbols if symbol[0] == module_name}

    def _resolve_graph_ref(self, module_name, scope, symbol_name):
        if not module_name or not symbol_name:
            return None
        info = self.module_infos.get(module_name)
        if not info:
            return None
        if scope:
            if symbol_name in info.class_members.get(scope, set()):
                return _graph_symbol(module_name, scope, symbol_name)
            return None
        provider = info.providers.get(symbol_name)
        if provider:
            if provider.kind == "local_symbol":
                return _graph_symbol(module_name, "", symbol_name)
            if provider.kind == "import_symbol" and provider.module_name and provider.symbol_name:
                resolved = self.resolve_symbol(provider.module_name, provider.symbol_name)
                target_mod, target_name = resolved or (provider.module_name, provider.symbol_name)
                return _graph_symbol(target_mod, "", target_name)
            if provider.kind == "import_module":
                return _graph_symbol(module_name, "", symbol_name)
        resolved = self.resolve_symbol(module_name, symbol_name)
        if resolved:
            return _graph_symbol(resolved[0], "", resolved[1])
        return None

    def required_root_exports(self, library_name):
        required = set()
        for module_name in sorted(self.module_infos):
            info = self.module_infos.get(module_name)
            if not info:
                continue
            names_needed = {name for scope, name in info.covered_stmt_scoped_refs if not scope}
            for _mod, scope, live_name in sorted(self.module_live_graph_symbols(module_name)):
                if scope:
                    continue
                record = info.symbols.get(live_name)
                if record:
                    names_needed.update(name for ref_scope, name in record.scoped_refs if not ref_scope)
            for local_name in names_needed:
                provider = info.providers.get(local_name)
                if provider and provider.kind == "import_symbol" and provider.module_name == library_name and provider.symbol_name:
                    required.add(provider.symbol_name)
        return required

    def _bfs_propagate(self, seeds):
        """BFS through scoped graph symbols: (module, scope, name)."""
        from collections import deque

        def enqueue(target):
            if target and target not in seen:
                seen.add(target)
                queue.append(target)

        queue = deque(sorted(seeds))
        seen = set(queue)
        live = set()

        while queue:
            module_name, scope, symbol_name = queue.popleft()
            current = _graph_symbol(module_name, scope, symbol_name)
            live.add(current)
            info = self.module_infos.get(module_name)
            if not info:
                continue

            record = info.symbols.get(symbol_name) if not scope else None
            if record and record.provider:
                provider = record.provider
                if provider.kind == "import_symbol" and provider.module_name and provider.symbol_name:
                    resolved = self.resolve_symbol(provider.module_name, provider.symbol_name)
                    target_mod, target_name = resolved or (provider.module_name, provider.symbol_name)
                    enqueue(_graph_symbol(target_mod, "", target_name))
                elif provider.kind == "import_module" and provider.module_name in self.module_infos:
                    module_target = self.module_infos[provider.module_name]
                    for exported_name in sorted(self.export_names(module_target.module_name)):
                        resolved = self.resolve_symbol(module_target.module_name, exported_name)
                        target_mod, target_name = resolved or (module_target.module_name, exported_name)
                        enqueue(_graph_symbol(target_mod, "", target_name))

            for ref_scope, ref_name in sorted(info.scoped_symbol_refs.get((scope or "", symbol_name), set())):
                enqueue(self._resolve_graph_ref(module_name, ref_scope, ref_name))

            if record:
                for provider_mod, provider_name in sorted(getattr(record, "external_refs", set())):
                    enqueue(_graph_symbol(provider_mod, "", provider_name))
                for provider_mod, class_name, member_name in sorted(getattr(record, "imported_class_member_refs", set())):
                    enqueue(_graph_symbol(provider_mod, class_name, member_name))

        return live

    def _seed_static_gatekeeper(self):
        """Seeds from target_usage only (no coverage). Used by _compute_static_gatekeeper."""
        seeds = set()

        for library_name, attrs in self.target_usage.items():
            if "*" in attrs:
                for export_name in self.export_names(library_name):
                    root_info = self.module_infos.get(library_name)
                    if root_info and export_name in root_info.providers:
                        seeds.add(_graph_symbol(library_name, "", export_name))
                    resolved = self.resolve_root_export(library_name, export_name)
                    if resolved:
                        seeds.add(_graph_symbol(resolved[0], "", resolved[1]))
            for attr in attrs:
                if attr == "*":
                    continue
                root_info = self.module_infos.get(library_name)
                provider = None
                if root_info and attr in root_info.providers:
                    provider = root_info.providers.get(attr)
                    seeds.add(_graph_symbol(library_name, "", attr))
                resolved = self.resolve_root_export(library_name, attr)
                if resolved:
                    seeds.add(_graph_symbol(resolved[0], "", resolved[1]))
                if (
                    provider
                    and provider.kind == "import_symbol"
                    and provider.module_name
                    and provider.module_name.startswith(f"{library_name}.")
                    and provider.symbol_name == attr
                ):
                    for export_name in self.export_names(provider.module_name):
                        seeds.add(_graph_symbol(provider.module_name, "", export_name))

        return seeds

    def _compute_static_gatekeeper(self):
        """Symbols transitively required by target_usage alone (no coverage)."""
        return self._bfs_propagate(self._seed_static_gatekeeper())

    def _seed_live_symbols(self):
        import os as _os
        seeds = set()

        for filepath, lines in self.covered_lines_map.items():
            info = self.get_module_info_by_path(filepath)
            if not info:
                continue
            # __init__.py 在 import 时会被 Python 从头到尾执行，
            # coverage 对它没有区分能力（所有行都覆盖）。
            # 跳过 coverage seeding，只用 target_usage seed，
            # 配合 HDD per-alias DD + oracle 验证保证正确性。
            is_init = _os.path.basename(filepath) == "__init__.py"
            if is_init:
                continue
            for name, record in info.symbols.items():
                if record.lines.intersection(lines):
                    seeds.add(_graph_symbol(info.module_name, "", name))

        for library_name, attrs in self.target_usage.items():
            if "*" in attrs:
                for export_name in self.export_names(library_name):
                    root_info = self.module_infos.get(library_name)
                    if root_info and export_name in root_info.providers:
                        seeds.add(_graph_symbol(library_name, "", export_name))
                    resolved = self.resolve_root_export(library_name, export_name)
                    if resolved:
                        seeds.add(_graph_symbol(resolved[0], "", resolved[1]))
            for attr in attrs:
                if attr == "*":
                    continue
                root_info = self.module_infos.get(library_name)
                provider = None
                if root_info and attr in root_info.providers:
                    provider = root_info.providers.get(attr)
                    seeds.add(_graph_symbol(library_name, "", attr))
                resolved = self.resolve_root_export(library_name, attr)
                if resolved:
                    seeds.add(_graph_symbol(resolved[0], "", resolved[1]))
                # Special-case: root attribute is effectively a submodule alias
                #   e.g. in chdb: `from . import session`, and user uses `chdb.session`.
                # In this case, provider.kind == import_symbol, provider.module_name is
                # the real submodule (like \"chdb.session\"), but there is no symbol
                # named `session` inside that submodule. We still want to seed all
                # exported names of that submodule (Session, etc.).
                if (
                    provider
                    and provider.kind == "import_symbol"
                    and provider.module_name
                    and provider.module_name.startswith(f"{library_name}.")
                    and provider.symbol_name == attr
                ):
                    for export_name in self.export_names(provider.module_name):
                        seeds.add(_graph_symbol(provider.module_name, "", export_name))

        return seeds

    def _compute_live_symbols(self):
        return self._bfs_propagate(self._seed_live_symbols())

    def is_live_symbol(self, module_name, symbol_name, scope=""):
        return _graph_symbol(module_name, scope, symbol_name) in self.live_graph_symbols

    def is_gatekeeper_symbol(self, module_name, symbol_name, scope=""):
        """True if symbol is in the scoped static gatekeeper set."""
        return _graph_symbol(module_name, scope, symbol_name) in self.static_gatekeeper_graph_symbols

    def names_needed_from_star(self, module_name, star_module):
        info = self.module_infos.get(module_name)
        if not info:
            return set()

        local_names = set(info.providers)
        used_names = {name for scope, name in info.covered_stmt_scoped_refs if not scope}
        for _mod, scope, symbol_name in sorted(self.module_live_graph_symbols(module_name)):
            if scope:
                continue
            record = info.symbols.get(symbol_name)
            if record:
                used_names.update(name for ref_scope, name in record.scoped_refs if not ref_scope)

        export_names = self.export_names(star_module)
        return {name for name in used_names if name not in local_names and name in export_names}
