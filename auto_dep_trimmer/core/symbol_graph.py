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


def _collect_load_names(node):
    """Collect all Name ids used in Load context (iterative, no recursion)."""
    loads = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
    return loads


def collect_module_aliases(tree):
    """Return aliases that are statically known to reference imported modules.

    Phase one intentionally handles only direct import-module aliases. A
    from-import binding may be either a submodule or a regular attribute, so
    resolving it is left to the later multi-level analysis.
    """
    aliases = {}
    for node in getattr(tree, "body", []):
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            if alias.asname:
                aliases[alias.asname] = alias.name
            else:
                root = alias.name.split(".", 1)[0]
                aliases[root] = root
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

    def _build(self):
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
                        info = self._parse_module(module_name, filepath)
                        if info:
                            self.module_infos[module_name] = info

    def _parse_module(self, module_name, filepath):
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source, filename=filepath)
        except Exception:
            return None

        info = ModuleInfo(module_name=module_name, filepath=filepath, tree=tree)
        info.module_aliases = collect_module_aliases(tree)
        is_package = os.path.basename(filepath) == "__init__.py"
        info.loaded_names = _collect_load_names(tree)
        covered_lines = self.covered_lines_map.get(filepath, set())

        for node in tree.body:
            node_lines = _node_lines(node)
            if covered_lines and node_lines.intersection(covered_lines):
                info.covered_stmt_refs.update(_collect_load_names(node))

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                record = SymbolRecord(
                    name=node.name,
                    node=node,
                    refs=_collect_load_names(node),
                    external_refs=collect_direct_module_attr_refs(node, info.module_aliases),
                    lines=node_lines,
                )
                info.symbols[node.name] = record
                info.providers[node.name] = Provider(kind="local_symbol", module_name=module_name, symbol_name=node.name, node=node)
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
                    record = SymbolRecord(
                        name=name,
                        node=node,
                        refs=_collect_load_names(node.value),
                        external_refs=collect_direct_module_attr_refs(node.value, info.module_aliases),
                        lines=node_lines,
                    )
                    info.symbols[name] = record
                    info.providers[name] = Provider(kind="local_symbol", module_name=module_name, symbol_name=name, node=node)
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
                )
                info.symbols[name] = record
                info.providers[name] = Provider(kind="local_symbol", module_name=module_name, symbol_name=name, node=node)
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
                    record = SymbolRecord(name=local_name, node=node, refs=set(), lines=node_lines)
                    info.symbols[local_name] = record
                    info.providers[local_name] = Provider(kind="import_module", module_name=alias.name, symbol_name=None, node=node)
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
                    record = SymbolRecord(name=local_name, node=node, refs=set(), lines=node_lines)
                    info.symbols[local_name] = record
                    info.providers[local_name] = Provider(
                        kind="import_symbol",
                        module_name=target_module,
                        symbol_name=alias.name,
                        node=node,
                    )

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
