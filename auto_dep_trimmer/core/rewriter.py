import ast
import json
import os
import logging
from typing import Callable, Optional


SAFE_DUNDER_FUNCTIONS = {"__getattr__", "__dir__", "__getattribute__", "__setattr__"}


def _node_is_covered(node, covered_lines):
    if not hasattr(node, "lineno"):
        return False
    start = node.lineno
    end = getattr(node, "end_lineno", start)
    for line in range(start, end + 1):
        if line in covered_lines:
            return True
    return False


def _preserve_def(node):
    name = getattr(node, "name", "")
    if name in SAFE_DUNDER_FUNCTIONS:
        return True
    if getattr(node, "decorator_list", None):
        return True
    return False


def _pass_with_location(node):
    return ast.copy_location(ast.Pass(), node)


def _shrink_block_body(node):
    docstring = None
    if getattr(node, "body", None):
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            docstring = first
    new_body = [ast.Pass()]
    if docstring:
        new_body = [docstring, ast.Pass()]
    node.body = new_body
    return node


class ModuleRewriter:
    def __init__(self, module_info, covered_lines, symbol_graph):
        self.module_info = module_info
        self.covered_lines = covered_lines
        self.symbol_graph = symbol_graph

    def _is_live(self, name):
        return self.symbol_graph.is_live_symbol(self.module_info.module_name, name)

    def _keep_alias(self, node, local_name):
        module_is_live = bool(self.symbol_graph.live_symbols.get(self.module_info.module_name)) or bool(self.covered_lines)
        # __init__.py 在 import 时从头到尾执行，coverage 无区分能力。
        # 对 __init__.py 不使用宽松的条件 (4)（module_is_live + loaded_names），
        # 只保留基于 live symbol 分析的条件，配合 HDD per-alias DD 保证正确性。
        is_init = (self.module_info.module_name.endswith(".__init__")
                   or "." not in self.module_info.module_name)
        result = (
            _node_is_covered(node, self.covered_lines)
            or self._is_live(local_name)
            or local_name in self.module_info.covered_stmt_refs
        )
        if not is_init:
            result = result or (module_is_live and local_name in self.module_info.loaded_names)
        return result

    def _rewrite_import(self, node):
        kept = []
        for alias in node.names:
            local_name = alias.asname or alias.name.split(".")[0]
            if self._keep_alias(node, local_name):
                kept.append(alias)
        if not kept:
            return _pass_with_location(node)
        node.names = kept
        return node

    def _rewrite_import_from(self, node):
        if any(alias.name == "*" for alias in node.names):
            if not self.module_info.all_exports_exact:
                return node
            is_package = os.path.basename(self.module_info.filepath) == "__init__.py"
            target_module = self.symbol_graph._resolve_relative_module(
                self.module_info.module_name,
                node.module,
                node.level,
                is_package=is_package,
            )
            if not target_module:
                return node if _node_is_covered(node, self.covered_lines) else _pass_with_location(node)
            needed_names = sorted(self.symbol_graph.names_needed_from_star(self.module_info.module_name, target_module))
            if not needed_names:
                return node if _node_is_covered(node, self.covered_lines) else _pass_with_location(node)
            node.names = [ast.alias(name=name, asname=None) for name in needed_names]
            return node

        kept = []
        for alias in node.names:
            local_name = alias.asname or alias.name
            if self._keep_alias(node, local_name):
                kept.append(alias)
        if not kept:
            return _pass_with_location(node)
        node.names = kept
        return node

    def _rewrite_assign(self, node):
        if _node_is_covered(node, self.covered_lines):
            return node

        target_names = []
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    target_names.append(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_names.append(node.target.id)

        if "__all__" in target_names:
            public_live = sorted(
                name
                for name in self.symbol_graph.live_symbols.get(self.module_info.module_name, set())
                if not (name.startswith("_") and not name.startswith("__"))
            )
            node.value = ast.List(elts=[ast.Constant(value=name) for name in public_live], ctx=ast.Load())
            return node

        if target_names and any(self._is_live(name) for name in target_names):
            return node
        return _pass_with_location(node)

    def _rewrite_augassign(self, node):
        if isinstance(node.target, ast.Name) and node.target.id == "__all__":
            if not self.module_info.all_exports_exact or _node_is_covered(node, self.covered_lines):
                return node
            return _pass_with_location(node)
        return node if _node_is_covered(node, self.covered_lines) else _pass_with_location(node)

    def _rewrite_expr(self, node):
        if isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Name) and call.func.id == "extend_all":
                if not self.module_info.all_exports_exact or _node_is_covered(node, self.covered_lines):
                    return node
            if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name) and call.func.value.id == "__all__":
                if not self.module_info.all_exports_exact or _node_is_covered(node, self.covered_lines):
                    return node
        return node if _node_is_covered(node, self.covered_lines) else _pass_with_location(node)

    def rewrite(self):
        new_body = []
        for node in self.module_info.tree.body:
            if isinstance(node, ast.Import):
                new_body.append(self._rewrite_import(node))
                continue

            if isinstance(node, ast.ImportFrom):
                new_body.append(self._rewrite_import_from(node))
                continue

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if _preserve_def(node) or _node_is_covered(node, self.covered_lines) or self._is_live(node.name):
                    new_body.append(node)
                else:
                    new_body.append(_shrink_block_body(node))
                continue

            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                new_body.append(self._rewrite_assign(node))
                continue

            if isinstance(node, ast.AugAssign):
                new_body.append(self._rewrite_augassign(node))
                continue

            if isinstance(node, ast.Expr):
                new_body.append(self._rewrite_expr(node))
                continue

            if _node_is_covered(node, self.covered_lines):
                new_body.append(node)
            else:
                new_body.append(_pass_with_location(node))

        self.module_info.tree.body = new_body
        ast.fix_missing_locations(self.module_info.tree)
        return self.module_info.tree

class ASTRewriter:
    def __init__(
        self,
        library_paths,
        covered_lines_map,
        symbol_graph,
        validate_callback: Optional[Callable[[], tuple[bool, dict]]] = None,
    ):
        self.library_paths = library_paths
        self.covered_lines_map = covered_lines_map
        self.symbol_graph = symbol_graph
        self.validate_callback = validate_callback
        import sys
        for lp in self.library_paths:
            base_dir = os.path.dirname(lp)
            if base_dir not in sys.path:
                sys.path.insert(0, base_dir)

    def rewrite(self):
        logger = logging.getLogger("AutoTrimmer")
        for filename, covered_lines in self.covered_lines_map.items():
            if not any(filename.startswith(lp) for lp in self.library_paths):
                continue
            if '/tests/' in filename or '/testing/' in filename:
                continue
            
            try:
                with open(filename, "r") as f:
                    source = f.read()

                tree = ast.parse(source)
                module_info = self.symbol_graph.get_module_info_by_path(filename)
                if not module_info:
                    continue
                module_info.tree = tree
                rewriter = ModuleRewriter(module_info, covered_lines, self.symbol_graph)
                new_tree = rewriter.rewrite()
                new_source = ast.unparse(new_tree)

                # Only mark as slimmed and overwrite when content actually changes.
                if new_source.strip() != source.strip():
                    lines = new_source.splitlines()
                    # Find last non-empty line for marker check
                    last_nonempty_idx = None
                    for idx in range(len(lines) - 1, -1, -1):
                        if lines[idx].strip():
                            last_nonempty_idx = idx
                            break
                    last_line_stripped = lines[last_nonempty_idx].strip() if last_nonempty_idx is not None else ""
                    if last_line_stripped != "#slimmer":
                        # Ensure file ends with a newline before appending marker
                        if not new_source.endswith("\n"):
                            new_source += "\n"
                        new_source += "#slimmer\n"
                    with open(filename, "w") as f:
                        f.write(new_source)
                    # Guard against over-aggressive rewrites: validate each file-level change immediately.
                    if self.validate_callback:
                        ok, detail = self.validate_callback()
                        if not ok:
                            with open(filename, "w") as f:
                                f.write(source)
                            detail = detail if isinstance(detail, dict) else {}
                            structured = {
                                "phase": "ASTRewriter",
                                "action": "rollback",
                                "failed_file": filename,
                                "exception_type": str(detail.get("exception_type") or "unknown"),
                                "traceback_first_frame": str(detail.get("traceback_first_frame") or ""),
                                "reason_snippet": str(detail.get("reason_snippet") or "")[:400],
                            }
                            logger.warning(
                                "ASTRewriter rollback summary: %s",
                                json.dumps(structured, ensure_ascii=False),
                            )
                            continue
                    logger.debug("ASTRewriter slimmed %s", filename)

            except Exception as e:
                logger.warning(f"Failed to rewrite {filename}: {e}")
