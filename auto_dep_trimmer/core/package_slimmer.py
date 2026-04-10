from __future__ import annotations

import ast
import copy
import json
import logging
import os
import re
from typing import Callable, Dict, Optional, Set, Tuple

# Cap oracle invocations per package __init__ to avoid pathological loops.
_MAX_INCREMENTAL_ORACLE_STEPS = 2000
_INCREMENTAL_ENV = "AUTO_TRIMMER_PACKAGE_SLIMMER_INCREMENTAL"


def _node_line_range(node: ast.AST) -> Set[int]:
    if getattr(node, "lineno", None) is None:
        return set()
    end = getattr(node, "end_lineno", None) or node.lineno
    return set(range(node.lineno, end + 1))


class PackageEntrySlimmer:
    def __init__(
        self,
        library_paths,
        target_usage,
        symbol_graph,
        validate_callback: Optional[Callable[[], tuple[bool, dict]]] = None,
        logger: Optional[logging.Logger] = None,
        covered_lines_map: Optional[Dict[str, Set[int]]] = None,
    ):
        self.library_paths = [os.path.abspath(path) for path in library_paths]
        self.target_usage = target_usage
        self.symbol_graph = symbol_graph
        self.validate_callback = validate_callback
        self.logger = logger or logging.getLogger("AutoTrimmer")
        self.covered_lines_map = covered_lines_map or {}

    def _library_name_from_path(self, library_path):
        base = os.path.basename(library_path)
        if base.endswith(".py"):
            return os.path.splitext(base)[0]
        return base

    def slim(self):
        for library_path in self.library_paths:
            if not os.path.isdir(library_path):
                continue
            init_path = os.path.join(library_path, "__init__.py")
            if not os.path.exists(init_path):
                continue
            library_name = self._library_name_from_path(library_path)
            used_attrs = set(self.target_usage.get(library_name, set()))
            used_attrs.update(self.symbol_graph.required_root_exports(library_name))
            if not used_attrs or "*" in used_attrs:
                continue
            self._slim_package_init(library_name, library_path, init_path, used_attrs)

    def _covered_lines_for_init(self, init_path: str) -> Set[int]:
        ap = os.path.abspath(init_path)
        raw = self.covered_lines_map.get(ap)
        if raw is not None:
            return set(raw)
        return set()

    def _slim_package_init(self, library_name, library_path, init_path, used_attrs):
        with open(init_path, "r") as f:
            original_source = f.read()

        # Debug/experiment mode only: per-step dd-like slimming is expensive.
        incremental_on = (os.environ.get(_INCREMENTAL_ENV) or "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        if self.validate_callback and incremental_on:
            covered = self._covered_lines_for_init(init_path)
            self._slim_package_init_incremental(
                library_name, library_path, init_path, used_attrs, original_source, covered
            )
            return

        if self.validate_callback:
            covered = self._covered_lines_for_init(init_path)
            self._slim_package_init_fast_with_fallback(
                library_name, library_path, init_path, used_attrs, original_source, covered
            )
            return

        self._slim_package_init_regenerate(library_name, library_path, init_path, used_attrs, original_source)

    def _slim_package_init_fast_with_fallback(
        self,
        library_name: str,
        library_path: str,
        init_path: str,
        used_attrs: Set[str],
        original_source: str,
        covered_lines: Set[int],
    ) -> None:
        """
        Fast default mode:
        1) Try static regenerated init from used_attrs.
        2) If oracle fails, fallback to regenerated init + covered pkg-internal import
           statements (side-effect protection).
        3) If still fails, rollback to original.
        """
        built = self._build_regenerated_init_source(
            library_name=library_name,
            library_path=library_path,
            used_attrs=used_attrs,
            original_source=original_source,
            init_path=init_path,
        )
        if built is None:
            return
        new_source, _deduped_exports = built

        def _run_candidate(candidate: str) -> tuple[bool, dict]:
            with open(init_path, "w", encoding="utf-8") as f:
                f.write(candidate)
            ok, detail = self.validate_callback()
            return ok, (detail if isinstance(detail, dict) else {})

        ok, detail = _run_candidate(new_source)
        if ok:
            self.logger.info("[PackageEntrySlimmer] fast 通过 oracle: %s", init_path)
            return

        preserve_lines = self._collect_preserved_import_lines(
            original_source=original_source,
            library_name=library_name,
            covered_lines=covered_lines,
        )
        if preserve_lines:
            fallback = self._inject_preserved_imports(
                regenerated_source=new_source,
                preserve_lines=preserve_lines,
            )
            if fallback != new_source:
                ok2, detail2 = _run_candidate(fallback)
                if ok2:
                    self.logger.info(
                        "[PackageEntrySlimmer] fast fallback 通过 oracle: %s (保留 covered 副作用 import=%d)",
                        init_path,
                        len(preserve_lines),
                    )
                    return
                detail = detail2

        with open(init_path, "w", encoding="utf-8") as f:
            f.write(original_source)
        structured = {
            "phase": "PackageEntrySlimmer",
            "action": "rollback",
            "failed_file": init_path,
            "exception_type": str(detail.get("exception_type") or "unknown"),
            "traceback_first_frame": str(detail.get("traceback_first_frame") or ""),
            "reason_snippet": str(detail.get("reason_snippet") or "")[:400],
        }
        self.logger.warning(
            "PackageEntrySlimmer rollback summary: %s",
            json.dumps(structured, ensure_ascii=False),
        )

    def _collect_preserved_import_lines(
        self,
        original_source: str,
        library_name: str,
        covered_lines: Set[int],
    ) -> list[str]:
        if not covered_lines:
            return []
        try:
            tree = ast.parse(original_source)
        except SyntaxError:
            return []
        out: list[str] = []
        seen = set()
        prefix = f"{library_name}."
        for node in tree.body:
            if not isinstance(node, ast.Import):
                continue
            node_lines = _node_line_range(node)
            if not (node_lines & covered_lines):
                continue
            keep_stmt = any(alias.name.startswith(prefix) for alias in node.names)
            if not keep_stmt:
                continue
            seg = ast.get_source_segment(original_source, node) or ast.unparse(node)
            seg = seg.strip()
            if seg and seg not in seen:
                seen.add(seg)
                out.append(seg)
        return out

    def _inject_preserved_imports(self, regenerated_source: str, preserve_lines: list[str]) -> str:
        lines = regenerated_source.splitlines()
        if not lines:
            return regenerated_source
        insert_at = 1 if lines[0].startswith('"""Slimmed package entrypoint') else 0
        for i, ln in enumerate(lines):
            if re.match(r"^from \.", ln):
                insert_at = i
                break
        merged = lines[:insert_at] + preserve_lines + lines[insert_at:]
        return "\n".join(merged) + ("\n" if regenerated_source.endswith("\n") else "")

    def _slim_package_init_incremental(
        self,
        library_name: str,
        library_path: str,
        init_path: str,
        used_attrs: Set[str],
        original_source: str,
        covered_lines: Set[int],
    ):
        """
        Edit original __init__.py in small steps; oracle after each step.
        - ImportFrom: drop one unused alias at a time (not in used_attrs).
        - import pkg.sub... (top-level name == library_name): drop one alias or whole stmt
          only if the statement has no line overlap with Tracer coverage (side-effect
          protection for executed lines like ``import pandas.core.config_init``).
        Failed step is skipped (forbidden) and prior successful edits remain.
        """
        current = original_source
        forbidden: Set[Tuple[str, str, str]] = set()
        steps_ok = 0
        steps_fail = 0
        g = self.symbol_graph

        for _round in range(_MAX_INCREMENTAL_ORACLE_STEPS):
            try:
                tree = ast.parse(current)
            except SyntaxError as e:
                self.logger.warning(
                    "[PackageEntrySlimmer] incremental parse failed %s: %s", init_path, e
                )
                break

            edit = self._next_incremental_edit(
                tree, library_name, used_attrs, covered_lines, forbidden, g
            )
            if edit is None:
                break
            fk = self._edit_forbidden_key(edit)

            new_tree = self._apply_incremental_edit(copy.deepcopy(tree), edit)
            if new_tree is None:
                forbidden.add(fk)
                continue

            try:
                new_source = ast.unparse(new_tree)
                if not new_source.endswith("\n"):
                    new_source += "\n"
            except Exception as e:
                self.logger.warning(
                    "[PackageEntrySlimmer] incremental unparse failed %s: %s", init_path, e
                )
                forbidden.add(fk)
                continue

            if new_source == current:
                forbidden.add(fk)
                continue

            self.logger.info(
                "[PackageEntrySlimmer] incremental 尝试: %s | %s",
                init_path,
                self._edit_description(edit),
            )
            with open(init_path, "w", encoding="utf-8") as f:
                f.write(new_source)
            ok, detail = self.validate_callback()
            if ok:
                current = new_source
                steps_ok += 1
                self.logger.info(
                    "[PackageEntrySlimmer] incremental 通过 oracle (%d): %s",
                    steps_ok,
                    self._edit_description(edit),
                )
            else:
                steps_fail += 1
                with open(init_path, "w", encoding="utf-8") as f:
                    f.write(current)
                forbidden.add(fk)
                detail = detail if isinstance(detail, dict) else {}
                structured = {
                    "phase": "PackageEntrySlimmer",
                    "action": "incremental_rollback_step",
                    "failed_file": init_path,
                    "edit": self._edit_description(edit),
                    "exception_type": str(detail.get("exception_type") or "unknown"),
                    "traceback_first_frame": str(detail.get("traceback_first_frame") or ""),
                    "reason_snippet": str(detail.get("reason_snippet") or "")[:400],
                }
                self.logger.warning(
                    "PackageEntrySlimmer incremental rollback: %s",
                    json.dumps(structured, ensure_ascii=False),
                )

        if steps_ok == 0 and current == original_source:
            self.logger.info(
                "[PackageEntrySlimmer] incremental 无可用删改: package=%s path=%s",
                library_name,
                init_path,
            )
        else:
            n_before = len(original_source.splitlines())
            n_after = len(current.splitlines())
            self.logger.info(
                "[PackageEntrySlimmer] incremental 完成 package=%s path=%s lines=%d→%d ok_steps=%d fail_steps=%d",
                library_name,
                init_path,
                n_before,
                n_after,
                steps_ok,
                steps_fail,
            )

    def _edit_forbidden_key(self, edit) -> Tuple[str, str, str]:
        """Stable across re-parses: do not use statement indices."""
        kind = edit[0]
        if kind == "remove_importfrom_alias":
            _, _stmt_i, alias_name, resolved_mod = edit
            return ("IFrom", resolved_mod, alias_name)
        if kind == "remove_import_alias":
            _, _stmt_i, mod_name = edit
            return ("Imp", mod_name, "")
        return ("?", "", "")

    def _edit_description(self, edit) -> str:
        kind = edit[0]
        if kind == "remove_importfrom_alias":
            return f"remove_importfrom_alias from={edit[3]} name={edit[2]}"
        if kind == "remove_import_alias":
            return f"remove_import_alias module={edit[2]}"
        return str(edit)

    def _next_incremental_edit(
        self,
        tree: ast.Module,
        library_name: str,
        used_attrs: Set[str],
        covered_lines: Set[int],
        forbidden: Set[Tuple[str, str, str]],
        g,
    ):
        # Prefer trimming ImportFrom unused names first (large re-export lines).
        for i, node in enumerate(tree.body):
            if isinstance(node, ast.ImportFrom):
                if any(a.name == "*" for a in node.names):
                    continue
                resolved = g._resolve_relative_module(
                    library_name, node.module, node.level, is_package=True
                )
                if not resolved or not resolved.startswith(f"{library_name}."):
                    continue
                for alias in node.names:
                    pub = alias.asname or alias.name
                    if pub in used_attrs:
                        continue
                    fk = ("IFrom", resolved, alias.name)
                    if fk in forbidden:
                        continue
                    return ("remove_importfrom_alias", i, alias.name, resolved)

        for i, node in enumerate(tree.body):
            if not isinstance(node, ast.Import):
                continue
            stmt_lines = _node_line_range(node)
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top != library_name:
                    continue
                if covered_lines and stmt_lines & covered_lines:
                    continue
                fk = ("Imp", alias.name, "")
                if fk in forbidden:
                    continue
                return ("remove_import_alias", i, alias.name)
        return None

    def _apply_incremental_edit(self, tree: ast.Module, edit) -> Optional[ast.Module]:
        kind = edit[0]
        if kind == "remove_importfrom_alias":
            _, stmt_i, alias_name, _resolved = edit
            if stmt_i >= len(tree.body):
                return None
            node = tree.body[stmt_i]
            if not isinstance(node, ast.ImportFrom):
                return None
            kept = [a for a in node.names if a.name != alias_name]
            if len(kept) == len(node.names):
                return None
            if not kept:
                tree.body.pop(stmt_i)
            else:
                node.names = kept
            ast.fix_missing_locations(tree)
            return tree

        if kind == "remove_import_alias":
            _, stmt_i, mod_name = edit
            if stmt_i >= len(tree.body):
                return None
            node = tree.body[stmt_i]
            if not isinstance(node, ast.Import):
                return None
            kept = [a for a in node.names if a.name != mod_name]
            if len(kept) == len(node.names):
                return None
            if not kept:
                tree.body.pop(stmt_i)
            else:
                node.names = kept
            ast.fix_missing_locations(tree)
            return tree
        return None

    def _slim_package_init_regenerate(
        self, library_name, library_path, init_path, used_attrs, original_source: str
    ):
        built = self._build_regenerated_init_source(
            library_name=library_name,
            library_path=library_path,
            used_attrs=used_attrs,
            original_source=original_source,
            init_path=init_path,
        )
        if built is None:
            return
        new_source, _deduped_exports = built
        with open(init_path, "w") as f:
            f.write(new_source)

    def _build_regenerated_init_source(
        self,
        library_name: str,
        library_path: str,
        used_attrs: Set[str],
        original_source: str,
        init_path: str,
    ) -> Optional[Tuple[str, list[str]]]:
        inline_assignments = {}
        grouped_imports = {}
        exported = []
        unresolved = set()

        for attr in sorted(used_attrs):
            rendered = self.symbol_graph.import_render_for_root(library_name, attr)
            if not rendered:
                child_dir = os.path.join(library_path, attr)
                child_py = os.path.join(library_path, f"{attr}.py")
                if os.path.isdir(child_dir) or os.path.isfile(child_py):
                    grouped_imports.setdefault(None, []).append((attr, attr))
                    exported.append(attr)
                    continue
                unresolved.add(attr)
                continue
            if rendered[0] == "literal":
                inline_assignments[attr] = rendered[1]
            else:
                _, module_name, original_name, export_name = rendered
                grouped_imports.setdefault(module_name, []).append((original_name, export_name))
            exported.append(attr)

        if unresolved:
            self.logger.info(
                "[PackageEntrySlimmer] 跳过 package=%s: 未解析的根导出 %s",
                library_name,
                sorted(unresolved),
            )
            return None

        lines = [
            '"""Slimmed package entrypoint generated by auto_dep_trimmer."""',
        ]

        for attr, value_src in sorted(inline_assignments.items()):
            lines.append(f"{attr} = {value_src}")

        for module_name, names in sorted(grouped_imports.items(), key=lambda item: "" if item[0] is None else item[0]):
            if module_name is None:
                rendered = ", ".join(sorted({name for _, name in names}))
                lines.append(f"from . import {rendered}")
                continue
            rendered_names = []
            for original_name, export_name in sorted(names):
                if original_name == export_name:
                    rendered_names.append(original_name)
                else:
                    rendered_names.append(f"{original_name} as {export_name}")
            lines.append(f"from .{module_name} import {', '.join(rendered_names)}")

        if exported:
            deduped = sorted(set(exported))
            rendered = ", ".join(repr(name) for name in deduped)
            lines.append(f"__all__ = [{rendered}]")

        lines.append("")
        new_source = "\n".join(lines)

        if new_source.strip() == original_source.strip():
            self.logger.info(
                "[PackageEntrySlimmer] 跳过 package=%s: __init__.py 无需改写",
                library_name,
            )
            return None

        deduped_exports = sorted(set(exported))
        n_before = len(original_source.splitlines())
        n_after = len(new_source.splitlines())
        preview = deduped_exports[:24]
        more = "" if len(deduped_exports) <= 24 else f" ...(+{len(deduped_exports) - 24})"
        self.logger.info(
            "[PackageEntrySlimmer] 瘦身摘要 package=%s path=%s root_exports=%d lines=%d→%d __all__=%s%s",
            library_name,
            init_path,
            len(deduped_exports),
            n_before,
            n_after,
            preview,
            more,
        )
        return new_source, deduped_exports
