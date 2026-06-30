import ast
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
    module_aliases: dict[str, str] = field(default_factory=dict)
    class_member_refs: dict[str, set[str]] = field(default_factory=dict)
    class_attr_refs: dict[str, set[str]] = field(default_factory=dict)
    annotation_refs: dict[str, set[str]] = field(default_factory=dict)
    class_members: dict[str, set[str]] = field(default_factory=dict)
    class_member_nodes: dict[str, dict[str, ast.AST]] = field(default_factory=dict)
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


def collect_direct_module_attr_refs(node, module_aliases):
    """Collect proven direct module_alias.attr references from an AST node."""

    refs = set()

    def visit(child, aliases):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Decorators/defaults/annotations execute in the enclosing scope.
            for decorator in child.decorator_list:
                visit(decorator, aliases)
            for default in list(child.args.defaults) + [
                item for item in child.args.kw_defaults if item is not None
            ]:
                visit(default, aliases)
            if child.returns is not None:
                visit(child.returns, aliases)
            for arg in (
                list(child.args.posonlyargs)
                + list(child.args.args)
                + list(child.args.kwonlyargs)
            ):
                if arg.annotation is not None:
                    visit(arg.annotation, aliases)

            local_bindings = _function_local_bindings(child)
            body_aliases = {
                name: module
                for name, module in aliases.items()
                if name not in local_bindings
            }
            for stmt in child.body:
                visit(stmt, body_aliases)
            return

        if isinstance(child, ast.Lambda):
            local_names = {arg.arg for arg in child.args.args}
            lambda_aliases = {
                name: module
                for name, module in aliases.items()
                if name not in local_names
            }
            visit(child.body, lambda_aliases)
            return

        if (
            isinstance(child, ast.Attribute)
            and isinstance(child.value, ast.Name)
            and child.value.id in aliases
        ):
            refs.add((aliases[child.value.id], child.attr))

        for grandchild in ast.iter_child_nodes(child):
            visit(grandchild, aliases)

    visit(node, dict(module_aliases))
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
    """Return class member indexes for import-time class definitions.

    Class bodies execute during import, but function bodies do not. This index
    records members under their class scope so imported Class.member references
    can resolve to (module, class, member) graph nodes.
    """
    members_by_class = {}
    nodes_by_class = {}
    for stmt in _iter_import_executed_stmts(getattr(tree, "body", [])):
        if not isinstance(stmt, ast.ClassDef):
            continue
        members = set()
        member_nodes = {}
        for child in stmt.body:
            for name in _names_defined_by_module_stmt(child):
                members.add(name)
                member_nodes[name] = child
        members_by_class[stmt.name] = members
        nodes_by_class[stmt.name] = member_nodes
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
    """Return same-class member dependencies as {dependent_name: {member_names}}."""
    refs_by_name = {}
    for stmt in _iter_import_executed_stmts(getattr(tree, "body", [])):
        if not isinstance(stmt, ast.ClassDef):
            continue
        member_names = _class_member_names(stmt)
        if not member_names:
            continue
        for child in stmt.body:
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            refs = _collect_receiver_member_refs(child, member_names)
            if refs:
                refs_by_name.setdefault(child.name, set()).update(refs)
    return refs_by_name


def collect_class_attr_refs(tree):
    """Return explicit ClassName.member deps as {dependent_name: {member_names}}."""
    class_members = {}
    for stmt in _iter_import_executed_stmts(getattr(tree, "body", [])):
        if isinstance(stmt, ast.ClassDef):
            class_members[stmt.name] = _class_member_names(stmt)
    if not class_members:
        return {}

    refs_by_name = {}

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.refs = set()

        def visit_Attribute(self, child):
            if (
                isinstance(child.value, ast.Name)
                and child.value.id in class_members
                and child.attr in class_members[child.value.id]
                and isinstance(child.ctx, ast.Load)
            ):
                self.refs.add(child.attr)
            self.generic_visit(child)

    for stmt in _iter_import_executed_stmts(getattr(tree, "body", [])):
        defined_names = _names_defined_by_module_stmt(stmt)
        if not defined_names:
            continue
        visitor = Visitor()
        visitor.visit(stmt)
        if not visitor.refs:
            continue
        for defined_name in defined_names:
            refs_by_name.setdefault(defined_name, set()).update(visitor.refs)
    return refs_by_name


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
        self.live_symbols = {}
        self.static_gatekeeper = {}
        self.cross_imports = {}

        for library_path in self.library_paths:
            library_name = self._library_name_from_path(library_path)
            self.library_roots[library_name] = library_path

        self._build()
        self.static_gatekeeper = self._compute_static_gatekeeper()
        self.live_symbols = self._compute_live_symbols()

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
            if not (
                isinstance(child, ast.Attribute)
                and isinstance(child.value, ast.Name)
                and isinstance(child.ctx, ast.Load)
                and child.value.id in active_names
            ):
                return
            resolved = self.resolve_symbol(module_name, child.value.id)
            if not resolved:
                return
            provider_module, provider_symbol = resolved
            if self._has_class_member(provider_module, provider_symbol, child.attr):
                refs.add((provider_module, provider_symbol, child.attr))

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
                    for ref_name in sorted(record.refs):
                        if ref_name in local_names or ref_name not in exported:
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
        info.module_aliases = collect_module_aliases(
            tree,
            resolve_imported_module=lambda stmt, alias_name: self._resolve_imported_module_alias(
                module_name, filepath, stmt, alias_name
            ),
        )
        info.class_member_refs = collect_class_member_refs(tree)
        info.class_attr_refs = collect_class_attr_refs(tree)
        info.annotation_refs = collect_future_annotation_refs(tree)
        info.class_members, info.class_member_nodes = collect_class_members(tree)
        is_package = os.path.basename(filepath) == "__init__.py"
        info.loaded_names = _collect_load_names(tree)
        covered_lines = self.covered_lines_map.get(filepath, set())

        for node in _iter_module_binding_stmts(tree.body):
            node_lines = _node_lines(node)
            if covered_lines and node_lines.intersection(covered_lines):
                info.covered_stmt_refs.update(_collect_load_names(node))

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                provider = Provider(kind="local_symbol", module_name=module_name, symbol_name=node.name, node=node)
                record = SymbolRecord(
                    name=node.name,
                    node=node,
                    refs=_collect_load_names(node),
                    external_refs=collect_direct_module_attr_refs(node, info.module_aliases),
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
                        external_refs=collect_direct_module_attr_refs(node.value, info.module_aliases),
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
                refs = _collect_load_names(node.value) if node.value is not None else set()
                provider = Provider(kind="local_symbol", module_name=module_name, symbol_name=name, node=node)
                record = SymbolRecord(
                    name=name,
                    node=node,
                    refs=refs,
                    external_refs=(
                        collect_direct_module_attr_refs(node.value, info.module_aliases)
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
                    local_name = alias.asname or alias.name.split(".")[0]
                    provider = Provider(kind="import_module", module_name=alias.name, symbol_name=None, node=node)
                    record = SymbolRecord(name=local_name, node=node, refs=set(), lines=node_lines, provider=provider)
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
                    provider = Provider(
                        kind="import_symbol",
                        module_name=target_module,
                        symbol_name=alias.name,
                        node=node,
                    )
                    record = SymbolRecord(name=local_name, node=node, refs=set(), lines=node_lines, provider=provider)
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

    def required_root_exports(self, library_name):
        required = set()
        for module_name, live_names in self.live_symbols.items():
            if not live_names:
                continue
            info = self.module_infos.get(module_name)
            if not info:
                continue

            names_needed = set(info.covered_stmt_refs)
            for live_name in live_names:
                record = info.symbols.get(live_name)
                if record:
                    names_needed.update(record.refs)

            for local_name in names_needed:
                provider = info.providers.get(local_name)
                if provider and provider.kind == "import_symbol" and provider.module_name == library_name and provider.symbol_name:
                    required.add(provider.symbol_name)
        return required

    def _bfs_propagate(self, seeds):
        """BFS propagation from seed symbols through import chains and references.

        Shared by live-symbol propagation helpers.
        """
        from collections import deque

        live = {module_name: set() for module_name in self.module_infos}
        queue = deque(sorted(seeds))
        seen = set(queue)

        while queue:
            module_name, symbol_name = queue.popleft()
            live.setdefault(module_name, set()).add(symbol_name)
            info = self.module_infos.get(module_name)
            if not info:
                continue
            record = info.symbols.get(symbol_name)
            if not record:
                continue

            provider = record.provider
            if provider:
                if provider.kind == "import_symbol" and provider.module_name and provider.symbol_name:
                    resolved = self.resolve_symbol(provider.module_name, provider.symbol_name)
                    target = resolved or (provider.module_name, provider.symbol_name)
                    if target not in seen:
                        seen.add(target)
                        queue.append(target)
                elif provider.kind == "import_module" and provider.module_name in self.module_infos:
                    module_target = self.module_infos[provider.module_name]
                    for exported_name in sorted(self.export_names(module_target.module_name)):
                        target = self.resolve_symbol(module_target.module_name, exported_name) or (module_target.module_name, exported_name)
                        if target not in seen:
                            seen.add(target)
                            queue.append(target)

            for ref_name in sorted(record.refs):
                if ref_name in info.providers:
                    local_ref = (module_name, ref_name)
                    if local_ref not in seen:
                        seen.add(local_ref)
                        queue.append(local_ref)
                resolved = self.resolve_symbol(module_name, ref_name)
                if not resolved:
                    if ref_name not in info.providers:
                        continue
                if resolved not in seen:
                    seen.add(resolved)
                    queue.append(resolved)

        return live

    def _seed_static_gatekeeper(self):
        """Seeds from target_usage only (no coverage). Used by _compute_static_gatekeeper."""
        seeds = set()

        for library_name, attrs in self.target_usage.items():
            if "*" in attrs:
                for export_name in self.export_names(library_name):
                    root_info = self.module_infos.get(library_name)
                    if root_info and export_name in root_info.providers:
                        seeds.add((library_name, export_name))
                    resolved = self.resolve_root_export(library_name, export_name)
                    if resolved:
                        seeds.add(resolved)
            for attr in attrs:
                if attr == "*":
                    continue
                root_info = self.module_infos.get(library_name)
                provider = None
                if root_info and attr in root_info.providers:
                    provider = root_info.providers.get(attr)
                    seeds.add((library_name, attr))
                resolved = self.resolve_root_export(library_name, attr)
                if resolved:
                    seeds.add(resolved)
                if (
                    provider
                    and provider.kind == "import_symbol"
                    and provider.module_name
                    and provider.module_name.startswith(f"{library_name}.")
                    and provider.symbol_name == attr
                ):
                    for export_name in self.export_names(provider.module_name):
                        seeds.add((provider.module_name, export_name))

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
                    seeds.add((info.module_name, name))

        for library_name, attrs in self.target_usage.items():
            if "*" in attrs:
                for export_name in self.export_names(library_name):
                    root_info = self.module_infos.get(library_name)
                    if root_info and export_name in root_info.providers:
                        seeds.add((library_name, export_name))
                    resolved = self.resolve_root_export(library_name, export_name)
                    if resolved:
                        seeds.add(resolved)
            for attr in attrs:
                if attr == "*":
                    continue
                root_info = self.module_infos.get(library_name)
                provider = None
                if root_info and attr in root_info.providers:
                    provider = root_info.providers.get(attr)
                    seeds.add((library_name, attr))
                resolved = self.resolve_root_export(library_name, attr)
                if resolved:
                    seeds.add(resolved)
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
                        seeds.add((provider.module_name, export_name))

        return seeds

    def _compute_live_symbols(self):
        return self._bfs_propagate(self._seed_live_symbols())

    def is_live_symbol(self, module_name, symbol_name):
        return symbol_name in self.live_symbols.get(module_name, set())

    def is_gatekeeper_symbol(self, module_name, symbol_name):
        """True if symbol is in the static gatekeeper set (must not be deleted)."""
        return symbol_name in self.static_gatekeeper.get(module_name, set())

    def names_needed_from_star(self, module_name, star_module):
        info = self.module_infos.get(module_name)
        if not info:
            return set()

        local_names = set(info.providers)
        used_names = set(info.covered_stmt_refs)
        for symbol_name in self.live_symbols.get(module_name, set()):
            record = info.symbols.get(symbol_name)
            if record:
                used_names.update(record.refs)

        export_names = self.export_names(star_module)
        return {name for name in used_names if name not in local_names and name in export_names}
