import ast
import json
import logging
import os
import time
from typing import Callable, Optional

from support.stage_marker import strip_markers, reapply_markers


SAFE_DUNDER_FUNCTIONS = {"__getattr__", "__dir__", "__getattribute__", "__setattr__"}


def _node_is_covered(node, covered_lines):
    if not hasattr(node, "lineno"):
        return False
    start = node.lineno
    end = getattr(node, "end_lineno", start)
    return any(line in covered_lines for line in range(start, end + 1))


def _docstring_node(body):
    if not body:
        return None
    first = body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return first
    return None


def _function_body_covered(node, covered_lines):
    body = list(getattr(node, "body", []) or [])
    doc = _docstring_node(body)
    if doc is not None:
        body = body[1:]
    return any(_node_is_covered(stmt, covered_lines) for stmt in body)


def _is_special_dunder(name):
    return name.startswith("__") and name.endswith("__")


def _has_yield(node):
    class YieldFinder(ast.NodeVisitor):
        def __init__(self):
            self.found = False

        def visit_Yield(self, child):
            self.found = True

        def visit_YieldFrom(self, child):
            self.found = True

        def visit_FunctionDef(self, child):
            if child is node:
                self.generic_visit(child)

        def visit_AsyncFunctionDef(self, child):
            if child is node:
                self.generic_visit(child)

        def visit_ClassDef(self, child):
            if child is node:
                self.generic_visit(child)

    finder = YieldFinder()
    finder.visit(node)
    return finder.found


def _false_generator_stmt(node):
    yield_expr = ast.Expr(value=ast.Yield(value=ast.Constant(value=None)))
    false_if = ast.If(test=ast.Constant(value=False), body=[yield_expr], orelse=[])
    return ast.copy_location(false_if, node)


def _stub_block_body(node):
    doc = _docstring_node(getattr(node, "body", []) or [])
    if _has_yield(node):
        new_body = [_false_generator_stmt(node)]
    else:
        new_body = [ast.copy_location(ast.Pass(), node)]
    if doc is not None:
        new_body = [doc] + new_body
    node.body = new_body
    return node


def _stub_class_body(node):
    doc = _docstring_node(getattr(node, "body", []) or [])
    new_body = [ast.copy_location(ast.Pass(), node)]
    if doc is not None:
        new_body = [doc] + new_body
    node.body = new_body
    return node


def _has_class_metaclass(node):
    return any(getattr(keyword, "arg", None) == "metaclass" for keyword in getattr(node, "keywords", []) or [])


def _class_body_only_defs(node):
    doc = _docstring_node(getattr(node, "body", []) or [])
    for stmt in getattr(node, "body", []) or []:
        if stmt is doc:
            continue
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if getattr(stmt, "decorator_list", None):
                return False
            continue
        return False
    return True


class _PreSlimModuleRewriter:
    """Dependency-neutral pre-slimming: preserve imports/exports, shrink cold bodies."""

    def __init__(self, module_info, covered_lines, symbol_graph, static_gate=None):
        self.module_info = module_info
        self.covered_lines = covered_lines
        self.symbol_graph = symbol_graph
        self.static_gate = static_gate
        self.stats = {
            "funcs_stubbed": 0,
            "classes_stubbed": 0,
            "methods_stubbed": 0,
            "imports_touched": 0,
            "exports_touched": 0,
        }

    def _is_live(self, name, scope=""):
        return self.symbol_graph.is_live_symbol(self.module_info.module_name, name, scope)

    def _can_stub_function(self, node, name=None, kind="function", scope=""):
        func_name = name or getattr(node, "name", "")
        if _is_special_dunder(func_name) or func_name in SAFE_DUNDER_FUNCTIONS:
            return False
        if getattr(node, "decorator_list", None):
            return False
        if self._is_live(func_name, scope):
            return False
        if _function_body_covered(node, self.covered_lines):
            return False
        if self.static_gate is not None:
            try:
                if not self.static_gate.allow_preslim_stub(
                    self.module_info.module_name,
                    func_name,
                    kind,
                    scope,
                ):
                    return False
            except Exception:
                return False
        return True

    def _rewrite_class_body(self, node):
        changed = False
        new_body = []
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and self._can_stub_function(stmt, kind="method", scope=node.name):
                new_body.append(_stub_block_body(stmt))
                self.stats["methods_stubbed"] += 1
                changed = True
            else:
                new_body.append(stmt)
        if changed:
            node.body = new_body
        return node

    def rewrite(self):
        new_body = []
        for node in self.module_info.tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                new_body.append(node)
                continue

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if self._can_stub_function(node):
                    new_body.append(_stub_block_body(node))
                    self.stats["funcs_stubbed"] += 1
                else:
                    new_body.append(node)
                continue

            if isinstance(node, ast.ClassDef):
                class_live = self._is_live(node.name, "")
                class_gate_allows = True
                if self.static_gate is not None:
                    try:
                        class_gate_allows = self.static_gate.allow_preslim_stub(
                            self.module_info.module_name,
                            node.name,
                            "class",
                            "",
                        )
                    except Exception:
                        class_gate_allows = False
                class_safe_to_stub = (
                    class_gate_allows
                    and not class_live
                    and not getattr(node, "decorator_list", None)
                    and not _has_class_metaclass(node)
                    and _class_body_only_defs(node)
                    and not any(
                        _function_body_covered(stmt, self.covered_lines)
                        for stmt in node.body
                        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
                    )
                )
                if class_safe_to_stub:
                    new_body.append(_stub_class_body(node))
                    self.stats["classes_stubbed"] += 1
                else:
                    new_body.append(self._rewrite_class_body(node))
                continue

            new_body.append(node)

        self.module_info.tree.body = new_body
        ast.fix_missing_locations(self.module_info.tree)
        return self.module_info.tree


class PreSlimRewriter:
    def __init__(
        self,
        library_paths,
        covered_lines_map,
        symbol_graph,
        validate_callback: Optional[Callable[[], tuple[bool, dict]]] = None,
        static_gate=None,
    ):
        self.library_paths = library_paths
        self.covered_lines_map = covered_lines_map
        self.symbol_graph = symbol_graph
        self.validate_callback = validate_callback
        self.static_gate = static_gate
        import sys
        for lp in self.library_paths:
            base_dir = os.path.dirname(lp)
            if base_dir not in sys.path:
                sys.path.insert(0, base_dir)

    def _in_library(self, filename):
        return any(filename.startswith(lp) for lp in self.library_paths)

    def _is_test_file(self, filename):
        normalized = filename.replace(os.sep, "/")
        return "/tests/" in normalized or "/testing/" in normalized

    def _eligible(self, module_info, covered_lines):
        if covered_lines:
            return True
        return bool(self.symbol_graph.module_live_graph_symbols(module_info.module_name))

    def _validate(self):
        if not self.validate_callback:
            return True, {}
        return self.validate_callback()

    def _log_summary(self, logger, stats):
        logger.info(
            "[PRE-SLIM-SUMMARY] "
            "files_seen=%d files_considered=%d files_changed=%d "
            "files_accepted=%d files_rollback=%d parse_failed=%d "
            "funcs_stubbed=%d classes_stubbed=%d methods_stubbed=%d "
            "candidate_bytes_before=%d candidate_bytes_after=%d "
            "accepted_bytes_before=%d accepted_bytes_after=%d "
            "oracle_calls=%d oracle_time_sec=%.3f external_wait_sec=%.3f imports_touched=%d exports_touched=%d",
            stats["files_seen"],
            stats["files_considered"],
            stats["files_changed"],
            stats["files_accepted"],
            stats["files_rollback"],
            stats["parse_failed"],
            stats["funcs_stubbed"],
            stats["classes_stubbed"],
            stats["methods_stubbed"],
            stats["candidate_bytes_before"],
            stats["candidate_bytes_after"],
            stats["accepted_bytes_before"],
            stats["accepted_bytes_after"],
            stats["oracle_calls"],
            stats["oracle_time_sec"],
            stats["external_wait_seconds"],
            stats["imports_touched"],
            stats["exports_touched"],
        )

    def _run_oracle(self, stats):
        start = time.time()
        ok, detail = self._validate()
        if self.validate_callback:
            stats["oracle_calls"] += 1
            stats["oracle_time_sec"] += time.time() - start
            if isinstance(detail, dict):
                stats["external_wait_seconds"] += float(detail.get("external_wait_seconds", 0.0) or 0.0)
        return ok, detail

    def _rollback_all(self, rewrites):
        for item in rewrites:
            with open(item["filename"], "w") as f:
                f.write(item["source"])

    def rewrite(self):
        logger = logging.getLogger("AutoTrimmer")
        stats = {
            "files_seen": 0,
            "files_considered": 0,
            "files_changed": 0,
            "files_accepted": 0,
            "files_rollback": 0,
            "parse_failed": 0,
            "funcs_stubbed": 0,
            "classes_stubbed": 0,
            "methods_stubbed": 0,
            "candidate_bytes_before": 0,
            "candidate_bytes_after": 0,
            "accepted_bytes_before": 0,
            "accepted_bytes_after": 0,
            "oracle_calls": 0,
            "oracle_time_sec": 0.0,
            "external_wait_seconds": 0.0,
            "imports_touched": 0,
            "exports_touched": 0,
        }
        rewrites = []

        for filename, covered_lines in self.covered_lines_map.items():
            stats["files_seen"] += 1
            if not self._in_library(filename) or self._is_test_file(filename):
                continue

            try:
                with open(filename, "r") as f:
                    source = f.read()

                source_clean, existing_markers = strip_markers(source)
                tree = ast.parse(source_clean)
                module_info = self.symbol_graph.get_module_info_by_path(filename)
                if not module_info or not self._eligible(module_info, covered_lines):
                    continue

                stats["files_considered"] += 1
                module_info.tree = tree
                rewriter = _PreSlimModuleRewriter(module_info, covered_lines, self.symbol_graph, self.static_gate)
                new_tree = rewriter.rewrite()
                new_source = ast.unparse(new_tree)

                if new_source.strip() == source_clean.strip():
                    continue

                new_source = reapply_markers(new_source, existing_markers, "PreSlimRewriter")
                rewrites.append({
                    "filename": filename,
                    "source": source,
                    "new_source": new_source,
                    "stats": rewriter.stats,
                    "bytes_before": len(source.encode("utf-8")),
                    "bytes_after": len(new_source.encode("utf-8")),
                })
            except Exception as exc:
                stats["parse_failed"] += 1
                logger.warning("PreSlimRewriter failed to prepare %s: %s", filename, exc)

        if not rewrites:
            self._log_summary(logger, stats)
            return stats

        stats["files_changed"] = len(rewrites)
        for item in rewrites:
            item_stats = item["stats"]
            stats["funcs_stubbed"] += item_stats["funcs_stubbed"]
            stats["classes_stubbed"] += item_stats["classes_stubbed"]
            stats["methods_stubbed"] += item_stats["methods_stubbed"]
            stats["imports_touched"] += item_stats["imports_touched"]
            stats["exports_touched"] += item_stats["exports_touched"]
            stats["candidate_bytes_before"] += item["bytes_before"]
            stats["candidate_bytes_after"] += item["bytes_after"]

        for item in rewrites:
            with open(item["filename"], "w") as f:
                f.write(item["new_source"])

        ok, detail = self._run_oracle(stats)
        if ok:
            stats["files_accepted"] = len(rewrites)
            stats["accepted_bytes_before"] = stats["candidate_bytes_before"]
            stats["accepted_bytes_after"] = stats["candidate_bytes_after"]
            self._log_summary(logger, stats)
            return stats

        self._rollback_all(rewrites)
        detail = detail if isinstance(detail, dict) else {}
        logger.warning(
            "PreSlimRewriter batch rollback summary: %s",
            json.dumps({
                "phase": "PreSlimRewriter",
                "action": "batch_rollback",
                "files": len(rewrites),
                "exception_type": str(detail.get("exception_type") or "unknown"),
                "traceback_first_frame": str(detail.get("traceback_first_frame") or ""),
                "reason_snippet": str(detail.get("reason_snippet") or "")[:400],
            }, ensure_ascii=False),
        )

        fallback_limit_raw = os.environ.get("AUTO_TRIMMER_PRESLIM_FALLBACK_ORACLE_LIMIT", "0")
        try:
            fallback_limit = int(fallback_limit_raw.strip() or "0")
        except ValueError:
            fallback_limit = 0
        if fallback_limit <= 0:
            stats["files_rollback"] = len(rewrites)
            logger.warning(
                "PreSlimRewriter per-file fallback skipped after batch rollback: "
                "files=%d limit=%d. Set AUTO_TRIMMER_PRESLIM_FALLBACK_ORACLE_LIMIT "
                "to a positive value to enable bounded fallback.",
                len(rewrites),
                fallback_limit,
            )
            self._log_summary(logger, stats)
            return stats

        fallback_items = rewrites[:fallback_limit]
        skipped_items = rewrites[fallback_limit:]
        if skipped_items:
            stats["files_rollback"] += len(skipped_items)
            logger.warning(
                "PreSlimRewriter per-file fallback capped: total=%d limit=%d skipped=%d",
                len(rewrites),
                fallback_limit,
                len(skipped_items),
            )

        for idx, item in enumerate(fallback_items, 1):
            logger.info(
                "PreSlimRewriter per-file fallback oracle %d/%d: %s",
                idx,
                len(fallback_items),
                item["filename"],
            )
            with open(item["filename"], "w") as f:
                f.write(item["new_source"])
            ok, detail = self._run_oracle(stats)
            if ok:
                stats["files_accepted"] += 1
                stats["accepted_bytes_before"] += item["bytes_before"]
                stats["accepted_bytes_after"] += item["bytes_after"]
                continue

            with open(item["filename"], "w") as f:
                f.write(item["source"])
            stats["files_rollback"] += 1
            detail = detail if isinstance(detail, dict) else {}
            logger.warning(
                "PreSlimRewriter rollback summary: %s",
                json.dumps({
                    "phase": "PreSlimRewriter",
                    "action": "file_rollback",
                    "failed_file": item["filename"],
                    "exception_type": str(detail.get("exception_type") or "unknown"),
                    "traceback_first_frame": str(detail.get("traceback_first_frame") or ""),
                    "reason_snippet": str(detail.get("reason_snippet") or "")[:400],
                }, ensure_ascii=False),
            )

        self._log_summary(logger, stats)
        return stats


class ASTRewriter(PreSlimRewriter):
    """Backward-compatible name for the pre-slimming pass."""
