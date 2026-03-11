import ast
import os


def _library_name_from_path(library_path):
    base = os.path.basename(library_path)
    if base.endswith(".py"):
        return os.path.splitext(base)[0]
    return base


class _TargetUsageVisitor(ast.NodeVisitor):
    def __init__(self, library_names):
        self.library_names = set(library_names)
        self.alias_to_library = {}
        self.direct_name_to_library_attr = {}
        self.usage = {name: set() for name in library_names}

    def visit_Import(self, node):
        for alias in node.names:
            root_name = alias.name.split(".")[0]
            if root_name in self.library_names:
                local_name = alias.asname or root_name
                self.alias_to_library[local_name] = root_name
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if not node.module:
            return
        root_name = node.module.split(".")[0]
        if root_name not in self.library_names:
            return
        for alias in node.names:
            if alias.name == "*":
                self.usage[root_name].add("*")
                continue
            local_name = alias.asname or alias.name
            self.direct_name_to_library_attr[local_name] = (root_name, alias.name)
            self.usage[root_name].add(alias.name)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name):
            library_name = self.alias_to_library.get(node.value.id)
            if library_name:
                self.usage[library_name].add(node.attr)
        self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in {"getattr", "hasattr", "delattr"}:
            if len(node.args) >= 2 and isinstance(node.args[0], ast.Name):
                library_name = self.alias_to_library.get(node.args[0].id)
                if library_name:
                    attr_arg = node.args[1]
                    if isinstance(attr_arg, ast.Constant) and isinstance(attr_arg.value, str):
                        self.usage[library_name].add(attr_arg.value)
                    else:
                        self.usage[library_name].add("*")
        self.generic_visit(node)

    def visit_Name(self, node):
        hit = self.direct_name_to_library_attr.get(node.id)
        if hit:
            library_name, attr_name = hit
            self.usage[library_name].add(attr_name)


def analyze_target_usage(target_script, library_paths):
    library_names = [_library_name_from_path(path) for path in library_paths]
    with open(target_script, "r") as f:
        source = f.read()
    tree = ast.parse(source, filename=target_script)
    visitor = _TargetUsageVisitor(library_names)
    visitor.visit(tree)
    return visitor.usage
