import ast
import copy
import importlib
import json
import re
import os
import shutil
import subprocess
import sys
import logging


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


def _build_def_use_map(tree):
    """
    Build Def-Use on the survivor module tree (after Tracer + ASTRewriter).
    Returns:
      def_names: dict[stmt, set[str]]  -- names defined by each module-level stmt
      use_stmts: dict[str, set[stmt]]   -- module-level stmts that contain a Load of that name
    """
    parent_map = _build_parent_map(tree)
    body_list = tree.body
    def_names = {}
    use_stmts = {}

    for stmt in body_list:
        names = _names_defined_by_stmt(stmt)
        if names:
            def_names[stmt] = names
    for name in set().union(*(def_names.values())):
        use_stmts.setdefault(name, set())

    class UseCollector(ast.NodeVisitor):
        def __init__(self):
            self._parent_map = parent_map
            self._tree = tree

        def _enclosing(self, node):
            current = node
            while current is not None:
                if current in self._tree.body:
                    return current
                current = self._parent_map.get(current)
            return None

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load):
                stmt = self._enclosing(node)
                if stmt is not None:
                    use_stmts.setdefault(node.id, set()).add(stmt)
            self.generic_visit(node)

        def visit_Attribute(self, node):
            if isinstance(node.value, ast.Name):
                stmt = self._enclosing(node)
                if stmt is not None:
                    use_stmts.setdefault(node.value.id, set()).add(stmt)
            self.generic_visit(node)

    collector = UseCollector()
    collector.visit(tree)
    return def_names, use_stmts


def _build_local_def_use(stmt_list, root_tree):
    """
    Build Def-Use map for an arbitrary statement list (not just tree.body).
    This is the generalized version of _build_def_use_map that works at any nesting level.

    stmt_list: list of ast stmts (e.g., if_node.orelse, try_node.body)
    root_tree: the module-level tree (used for parent_map)

    Returns:
      def_names: dict[stmt, set[str]]  -- names defined by each stmt in stmt_list
      use_stmts: dict[str, set[stmt]]   -- stmts in stmt_list that contain a Load of that name
    """
    parent_map = _build_parent_map(root_tree)
    def_names = {}
    use_stmts = {}

    for stmt in stmt_list:
        names = _names_defined_by_stmt(stmt)
        if names:
            def_names[stmt] = names
    for name in set().union(*(def_names.values())) if def_names else set():
        use_stmts.setdefault(name, set())

    stmt_ids = set(id(s) for s in stmt_list)

    class UseCollector(ast.NodeVisitor):
        def _enclosing_local(self, node):
            """Find the enclosing statement in stmt_list."""
            current = node
            while current is not None:
                if id(current) in stmt_ids:
                    return current
                current = parent_map.get(current)
            return None

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load):
                stmt = self._enclosing_local(node)
                if stmt is not None:
                    use_stmts.setdefault(node.id, set()).add(stmt)
            self.generic_visit(node)

        def visit_Attribute(self, node):
            if isinstance(node.value, ast.Name):
                stmt = self._enclosing_local(node)
                if stmt is not None:
                    use_stmts.setdefault(node.value.id, set()).add(stmt)
            self.generic_visit(node)

    for stmt in stmt_list:
        collector = UseCollector()
        collector.visit(stmt)

    return def_names, use_stmts


def _compute_bundle(def_names, use_stmts, decl_stmt):
    """
    Compute the atomic bundle for a declaration: decl_stmt plus all stmts that
    use any name defined in the bundle (transitive closure).
    """
    bundle = {decl_stmt}
    names_in_bundle = set(def_names.get(decl_stmt, []))
    changed = True
    while changed:
        changed = False
        for n in list(names_in_bundle):
            for stmt in use_stmts.get(n, []):
                if stmt not in bundle:
                    bundle.add(stmt)
                    names_in_bundle |= def_names.get(stmt, set())
                    changed = True
    return bundle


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


def _apply_bundle_replacement(module_tree, bundle_indices):
    """
    Mutate module_tree: replace each stmt at index in bundle_indices with safe placeholder.
    bundle_indices: set of int indices into module_tree.body.
    """
    new_body = []
    for i, stmt in enumerate(module_tree.body):
        if i in bundle_indices:
            new_body.append(_replace_stmt_with_safe_placeholder(stmt))
        else:
            new_body.append(stmt)
    module_tree.body = new_body
    ast.fix_missing_locations(module_tree)


def _apply_bundle_replacement_in_list(stmt_list, bundle_indices):
    """
    Mutate stmt_list in-place: replace each stmt at index in bundle_indices with safe placeholder.
    Unlike _apply_bundle_replacement which operates on module_tree.body, this works on any stmt list.
    Caller must call ast.fix_missing_locations(root_tree) afterwards.
    """
    for i in bundle_indices:
        stmt_list[i] = _replace_stmt_with_safe_placeholder(stmt_list[i])


def _get_child_stmt_lists(node):
    """Return all statement-list fields of a compound AST node (for recursive descent)."""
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
        for handler in node.handlers:
            lists.append(handler.body)
    elif hasattr(ast, "TryStar") and isinstance(node, ast.TryStar):
        lists.append(node.body)
        lists.append(node.orelse)
        lists.append(node.finalbody)
        for handler in node.handlers:
            lists.append(handler.body)
    elif isinstance(node, (ast.With, ast.AsyncWith)):
        lists.append(node.body)
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        lists.append(node.body)
    return lists


def _is_compound_stmt(node):
    """True if the node has child statement lists worth recursing into."""
    return bool(_get_child_stmt_lists(node))


def _append_slimmer_marker(filepath):
    """Append a '#slimmer' marker as the last meaningful line if not already present."""
    try:
        with open(filepath, "r") as f:
            content = f.read()
    except Exception:
        return
    lines = content.splitlines()
    last_nonempty_idx = None
    for idx in range(len(lines) - 1, -1, -1):
        if lines[idx].strip():
            last_nonempty_idx = idx
            break
    last_line_stripped = lines[last_nonempty_idx].strip() if last_nonempty_idx is not None else ""
    if last_line_stripped == "#slimmer":
        return
    # Append marker
    if not content.endswith("\n"):
        content += "\n"
    content += "#slimmer\n"
    try:
        with open(filepath, "w") as f:
            f.write(content)
    except Exception:
        return


class HDDController:
    MAX_NODE_TRIALS_PER_FILE = 40
    ENABLE_DETAILED_HDD = True  # Default ON: dependency-aware AST-level pruning
    def __init__(self, target_script, library_paths, output_dir=None, protected_files=None):
        self.logger = logging.getLogger("AutoTrimmer")
        self.target_script = target_script
        self.library_paths = [os.path.abspath(lp) for lp in library_paths]
        self.backup_paths = [lp + ".bak" for lp in self.library_paths]
        self.protected_files = {os.path.abspath(path) for path in (protected_files or set())}
        self._last_oracle_error = None
        self._oracle_case_list_logged = False
        self._last_failure_meta = {
            "failure_class": "",
            "should_block": True,
            "failed_case_name": "",
            "failed_exception_type": "",
            "failed_trace_file_line": "",
        }
        # Oracle run statistics for this HDDController instance (one inner trim pass).
        self._oracle_stats = {
            "attempts": 0,
            "pass_strict": 0,
            "fail_nonzero": 0,
            "timeouts": 0,
            "nonblocking_failures": 0,
        }
        self.oracle_timeout_seconds = int(
            (os.environ.get("AUTO_TRIMMER_HDD_ORACLE_TIMEOUT_SECONDS") or "180").strip() or "180"
        )
        if self.oracle_timeout_seconds <= 0:
            self.oracle_timeout_seconds = 180
        self.enable_alive_shrink = (os.environ.get("AUTO_TRIMMER_HDD_ALIVE_SHRINK") or "1").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        self.alive_miss_threshold = int(
            (os.environ.get("AUTO_TRIMMER_HDD_ALIVE_MISS_THRESHOLD") or "2").strip() or "2"
        )
        if self.alive_miss_threshold < 1:
            self.alive_miss_threshold = 1
        self._alive_modules = None  # type: set[str] | None
        self._alive_miss_counts = {}  # type: dict[str, int]
        self._candidate_modules = set()  # type: set[str]

        self._package_roots = {}
        for lp in self.library_paths:
            base_dir = os.path.dirname(lp)
            if base_dir not in sys.path:
                sys.path.insert(0, base_dir)
            pkg_name = os.path.basename(lp)
            self._package_roots[pkg_name] = lp

        for lp, bp in zip(self.library_paths, self.backup_paths):
            if os.path.exists(lp):
                self._snapshot_python_sources(lp, bp)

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
        for root, _, files in os.walk(src):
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
        }

    def get_oracle_stats(self) -> dict:
        """Snapshot of oracle counters for this HDD run (after prune returns)."""
        return dict(self._oracle_stats)

    def get_last_oracle_error(self) -> str:
        return self._last_oracle_error or ""

    def get_last_failure_metadata(self) -> dict:
        return dict(self._last_failure_meta)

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
            for root, _, files in os.walk(bp):
                rel_root = os.path.relpath(root, bp)
                dest_root = lp if rel_root == "." else os.path.join(lp, rel_root)
                os.makedirs(dest_root, exist_ok=True)
                for filename in files:
                    shutil.copy2(os.path.join(root, filename), os.path.join(dest_root, filename))

    def _log_oracle_case_failures(self, combined_text: str) -> None:
        """Log only testcase failure payloads from lambda_autotrim_entry.py ([AUTO_TRIM][FAIL])."""
        if not combined_text:
            return
        prefix = "[AUTO_TRIM][FAIL] "
        for line in combined_text.splitlines():
            s = line.strip()
            if s.startswith(prefix):
                self.logger.warning("HDD oracle testcase failure: %s", s[len(prefix) :].strip())

    def _update_alive_modules_from_output(self, combined_text: str) -> None:
        if not self.enable_alive_shrink or not self._candidate_modules:
            return
        marker = "[AUTO_TRIM][MODULES] "
        payload = None
        for line in combined_text.splitlines():
            s = line.strip()
            if s.startswith(marker):
                payload = s[len(marker) :].strip()
        if payload is None:
            return
        try:
            data = json.loads(payload)
            if not isinstance(data, list):
                return
            observed = {m for m in data if isinstance(m, str)}
        except (json.JSONDecodeError, TypeError, ValueError):
            return
        observed = {m for m in observed if m in self._candidate_modules}
        if self._alive_modules is None:
            self._alive_modules = set(self._candidate_modules)
        protected_modules = {
            self._resolve_current_module_name(f)
            for f in self.protected_files
            if isinstance(f, str)
        }
        protected_modules = {m for m in protected_modules if m}
        removed = []
        for mod in sorted(self._alive_modules):
            if mod in protected_modules:
                continue
            if mod in observed:
                self._alive_miss_counts[mod] = 0
                continue
            miss = int(self._alive_miss_counts.get(mod, 0)) + 1
            self._alive_miss_counts[mod] = miss
            if miss >= self.alive_miss_threshold:
                removed.append(mod)
        if removed:
            for mod in removed:
                self._alive_modules.discard(mod)
            self.logger.info(
                "HDD alive-shrink removed %d modules (threshold=%d): %s",
                len(removed),
                self.alive_miss_threshold,
                ", ".join(removed[:12]) + (" ..." if len(removed) > 12 else ""),
            )

    def _test(self):
        self._last_oracle_error = None
        self._oracle_stats["attempts"] += 1
        try:
            script_dir = os.path.dirname(self.target_script)
            env = os.environ.copy()
            env["AUTO_TRIM_EMIT_MODULES"] = "1" if self.enable_alive_shrink else "0"
            if self._package_roots:
                env["AUTO_TRIM_LIB_PREFIXES"] = ",".join(sorted(self._package_roots.keys()))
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

            # Surface the testcase list once per HDDController run (helps auditing).
            if not self._oracle_case_list_logged:
                for line in (out + "\n" + err).splitlines():
                    if "[AUTO_TRIM][CASES]" in line:
                        self.logger.info("HDD oracle testcase list: %s", line.strip())
                        self._oracle_case_list_logged = True
                        break

            self._log_oracle_case_failures(out + "\n" + err)
            self._update_alive_modules_from_output(out + "\n" + err)

            if ret.returncode != 0:
                self._oracle_stats["fail_nonzero"] += 1
                self._last_oracle_error = snippet[:5000]
                self._last_failure_meta = self._classify_oracle_failure(snippet, is_timeout=False)
                if not self._last_failure_meta.get("should_block", True):
                    self._oracle_stats["nonblocking_failures"] += 1
                # Increase truncation to preserve oracle testcase list printed by entry script.
                fc = (self._last_failure_meta or {}).get("failed_case_name") or ""
                if fc:
                    self.logger.error("HDD oracle failed at testcase: %s", fc)
                self.logger.error(
                    f"HDD oracle run failed (code={ret.returncode}). Output snippet:\n{snippet[:2000]}"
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
        self.logger.info("Starting HDD pruning (Fast + Detailed HDD)...")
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
            for fpath, lines in covered_files.items():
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
                    if '/tests/' in root or '/testing/' in root or root.endswith('/tests') or root.endswith('/testing'):
                        continue
                    for file in files:
                        if file.endswith(".py"):
                            files_to_process.append(os.path.join(root, file))

        # Fast path: first try collapsing non-covered modules to `pass`.
        if uncovered_files:
            self.logger.info(f"HDD fast pass on {len(uncovered_files)} non-covered files.")
            for filepath in uncovered_files:
                self._fast_prune_file(filepath)

        if self.ENABLE_DETAILED_HDD:
            self._candidate_modules = set()
            for f in files_to_process:
                mn = self._resolve_current_module_name(f)
                if mn:
                    self._candidate_modules.add(mn)
            if self.enable_alive_shrink and self._alive_modules is None:
                self._alive_modules = set(self._candidate_modules)
            n_protected = sum(1 for f in files_to_process if os.path.abspath(f) in self.protected_files)
            self.logger.info(f"HDD detailed pruning will process {len(files_to_process)} covered files (including {n_protected} protected).")
            for filepath in files_to_process:
                if not os.path.exists(filepath):
                    continue
                if self.enable_alive_shrink:
                    mn = self._resolve_current_module_name(filepath)
                    if mn and self._alive_modules is not None and mn not in self._alive_modules:
                        self.logger.info("HDD detailed skip not-alive module: %s (%s)", mn, filepath)
                        continue
                # Allow HDD on protected files too (e.g. __init__.py can still be bundle-pruned).
                self._prune_file(filepath)

        if not self._test():
            if self._last_failure_meta.get("should_block", True):
                self.logger.error("Final verification after HDD failed! Restoring.")
                self._restore()
                return False
            self.logger.warning(
                "Final verification reported non-blocking stress/scale failure (%s); keep current trim. failed_case=%s",
                self._last_failure_meta.get("failure_class", "unknown"),
                self._last_failure_meta.get("failed_case_name") or "n/a",
            )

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
    # SA-HDD: Scope-Aware Hierarchical Delta Debugging
    # ------------------------------------------------------------------
    MAX_RECURSE_DEPTH = 10

    def _recursive_prune(self, stmt_list, filepath, root_tree, depth=0):
        """
        Recursively prune a statement list at any nesting depth.

        Three phases at each level:
          Phase 1: Bundle-based greedy pruning (def-use aware)
          Phase 2: Recurse into compound statement children
          Phase 3: Merged import DD (whole-statement first, per-alias second)
        """
        if depth > self.MAX_RECURSE_DEPTH:
            return

        prefix = "  " * depth

        # === Phase 1: bundle-based greedy pruning at this level ===
        made_progress = True
        while made_progress:
            made_progress = False
            try:
                def_names, use_stmts = _build_local_def_use(stmt_list, root_tree)
            except Exception:
                break
            for i in range(len(stmt_list) - 1, -1, -1):
                stmt = stmt_list[i]
                if _is_placeholder_stmt(stmt):
                    continue
                names = _names_defined_by_stmt(stmt)
                if not names:
                    continue
                bundle = _compute_bundle(def_names, use_stmts, stmt)
                if not bundle:
                    continue
                bundle_indices = {j for j, s in enumerate(stmt_list) if s in bundle}
                n_deps = len(bundle) - 1
                node_desc = self._stmt_desc(stmt)
                self.logger.info(
                    f"{prefix}[SA-HDD depth={depth}] Bundle pruning: 主节点={node_desc}, "
                    f"依赖数={n_deps}, stmt_list索引={sorted(bundle_indices)}"
                )

                # Snapshot-then-modify approach (avoids deepcopy of entire tree)
                snapshot = [copy.deepcopy(s) for s in stmt_list]
                _apply_bundle_replacement_in_list(stmt_list, bundle_indices)
                ast.fix_missing_locations(root_tree)

                if self._write_tree(root_tree, filepath) and self._test():
                    self.logger.info(
                        f"{prefix}[SA-HDD depth={depth}] Oracle 通过 -> 已移除 bundle "
                        f"(1 个声明 + {n_deps} 个依赖)"
                    )
                    made_progress = True
                    break
                else:
                    # Rollback from snapshot
                    stmt_list[:] = snapshot
                    ast.fix_missing_locations(root_tree)
                    self._write_tree(root_tree, filepath)
                    err_msg = (self._last_oracle_error or "unknown")[:200]
                    self.logger.info(
                        f"{prefix}[SA-HDD depth={depth}] Oracle 失败 -> 已回滚. 原因: {err_msg}"
                    )

        # === Phase 2: recurse into compound statements ===
        for stmt in list(stmt_list):  # list() to avoid mutation issues
            if not _is_placeholder_stmt(stmt) and _is_compound_stmt(stmt):
                child_lists = _get_child_stmt_lists(stmt)
                if child_lists:
                    self.logger.info(
                        f"{prefix}[SA-HDD depth={depth}] Recursing into "
                        f"{type(stmt).__name__} ({sum(len(cl) for cl in child_lists)} child stmts)"
                    )
                    for child_list in child_lists:
                        if child_list:  # skip empty lists
                            self._recursive_prune(child_list, filepath, root_tree, depth + 1)

        # === Phase 3: merged import DD at this level ===
        self._dd_imports_in_stmt_list(stmt_list, filepath, root_tree, depth)

    def _dd_imports_in_stmt_list(self, stmt_list, filepath, root_tree, depth):
        """
        Merged per-statement + per-alias DD for import nodes in stmt_list.

        For each import statement:
          Step A: Try replacing the entire statement with pass (1 oracle call)
          Step B: If that fails and it's ImportFrom with >1 alias,
                  try removing individual aliases (N oracle calls)

        This "whole-first, per-alias-second" strategy is optimal because:
        - If the whole import can be removed, we save N-1 oracle calls vs per-alias
        - Removing the whole import also cuts the import chain (prevents .so dlopen)
        """
        prefix = "  " * depth
        made_progress = True
        while made_progress:
            made_progress = False
            for idx in range(len(stmt_list) - 1, -1, -1):
                stmt = stmt_list[idx]
                if not isinstance(stmt, (ast.Import, ast.ImportFrom)):
                    continue
                if _is_placeholder_stmt(stmt):
                    continue
                if isinstance(stmt, ast.ImportFrom) and any(a.name == "*" for a in stmt.names):
                    continue

                # --- Step A: try removing the ENTIRE import statement ---
                original = stmt
                pass_node = ast.Pass()
                ast.copy_location(pass_node, original)
                stmt_list[idx] = pass_node
                ast.fix_missing_locations(root_tree)

                if self._write_tree(root_tree, filepath) and self._test():
                    self.logger.info(
                        f"{prefix}[import DD depth={depth}] Removed ENTIRE import: "
                        f"{self._stmt_desc(original)} in {os.path.basename(filepath)}"
                    )
                    made_progress = True
                    break  # restart scan with updated list

                # Restore
                stmt_list[idx] = original
                ast.fix_missing_locations(root_tree)
                self._write_tree(root_tree, filepath)

                # --- Step B: try removing individual aliases ---
                if isinstance(stmt, ast.ImportFrom) and len(stmt.names) > 1:
                    j = len(stmt.names) - 1
                    alias_progress = False
                    while j >= 0 and len(stmt.names) > 1:
                        removed = stmt.names.pop(j)
                        ast.fix_missing_locations(root_tree)
                        if self._write_tree(root_tree, filepath) and self._test():
                            self.logger.info(
                                f"{prefix}[import DD depth={depth}] Removed alias '%s' "
                                f"from import in %s", removed.name, os.path.basename(filepath),
                            )
                            alias_progress = True
                        else:
                            stmt.names.insert(j, removed)
                            ast.fix_missing_locations(root_tree)
                            self._write_tree(root_tree, filepath)
                        j -= 1
                    if alias_progress:
                        made_progress = True
                        break  # restart outer scan

    def _prune_file(self, filepath):
        """Dependency-aware Hierarchical HDD (SA-HDD)."""
        self.logger.info(f"[SA-HDD] Pruning file: {filepath}")
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            self.logger.warning(f"Failed to parse {filepath}: {e}")
            return

        root_tree = tree
        self._recursive_prune(root_tree.body, filepath, root_tree, depth=0)

        # Write final version and mark as slimmed
        if self._write_tree(root_tree, filepath):
            _append_slimmer_marker(filepath)
            self.logger.info(f"[SA-HDD] Completed for {filepath}")

    def _dd_aliases_in_tree(self, tree, filepath):
        """Per-alias delta debugging for ImportFrom nodes in __init__.py.

        For each ``from .xxx import a, b, c, ...`` line, try removing
        individual aliases one-by-one (in reverse order).  If the oracle
        still passes, the alias is genuinely unused by the handler and
        can be dropped.

        Uses ast.walk to find ImportFrom nodes at ALL nesting levels,
        not just tree.body (critical for numpy/__init__.py where imports
        are inside if/else blocks).
        """
        made_progress = True
        while made_progress:
            made_progress = False
            # Collect all ImportFrom nodes with >1 alias across the entire tree.
            # ast.walk visits every node regardless of nesting depth.
            import_nodes = [
                node for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom)
                and not any(alias.name == "*" for alias in node.names)
                and len(node.names) > 1
            ]
            for node in import_nodes:
                names = node.names
                j = len(names) - 1
                while j >= 0 and len(names) > 1:
                    removed = names.pop(j)
                    if self._write_tree(tree, filepath) and self._test():
                        self.logger.info(
                            "  [per-alias DD] Removed alias '%s' from import in %s",
                            removed.name, os.path.basename(filepath),
                        )
                        made_progress = True
                    else:
                        names.insert(j, removed)
                        self._write_tree(tree, filepath)
                    j -= 1
                if made_progress:
                    break  # restart outer loop with updated tree
        return tree

    def _fast_prune_file(self, filepath):
        if not os.path.exists(filepath):
            return
        if os.path.abspath(filepath) in self.protected_files:
            return
        try:
            with open(filepath, "r") as f:
                original = f.read()
        except Exception:
            return

        if not original.strip():
            return

        try:
            with open(filepath, "w") as f:
                f.write("pass\n")
            if self._test():
                # Mark as slimmed only after successful oracle test.
                _append_slimmer_marker(filepath)
                self.logger.info(f"  Fast-pruned module to pass: {filepath}")
            else:
                with open(filepath, "w") as f:
                    f.write(original)
        except Exception:
            try:
                with open(filepath, "w") as f:
                    f.write(original)
            except Exception:
                pass

    def _write_tree(self, tree, filepath):
        try:
            with open(filepath, "w") as f:
                f.write(ast.unparse(tree))
            return True
        except Exception as e:
            print(f"Unparse failed: {e}")
            return False

    def _resolve_current_module_name(self, filepath):
        for pkg_name, pkg_root in self._package_roots.items():
            if filepath.startswith(pkg_root):
                rel = os.path.relpath(filepath, pkg_root)
                if rel.endswith(".py"):
                    rel = rel[:-3]
                parts = [p for p in rel.split(os.sep) if p and p != "__init__"]
                if not parts:
                    return pkg_name
                return ".".join([pkg_name] + parts)
        return None

    def _resolve_import_from_module(self, node, filepath):
        if not isinstance(node, ast.ImportFrom):
            return None
        if node.level == 0:
            return node.module
        current = self._resolve_current_module_name(filepath)
        if not current:
            return None
        current_parts = current.split(".")
        up = max(node.level - 1, 0)
        base_parts = current_parts[: len(current_parts) - up] if up else current_parts
        if node.module:
            return ".".join(base_parts + node.module.split("."))
        return ".".join(base_parts)

    def _candidate_exports_for_star_import(self, node, filepath):
        target_module = self._resolve_import_from_module(node, filepath)
        if not target_module:
            return []
        try:
            mod = importlib.import_module(target_module)
            if hasattr(mod, "__all__") and isinstance(mod.__all__, (list, tuple)):
                exports = [name for name in mod.__all__ if isinstance(name, str)]
            else:
                exports = [name for name in dir(mod) if isinstance(name, str) and not name.startswith("_")]
            return sorted(set(exports))
        except Exception:
            return []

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