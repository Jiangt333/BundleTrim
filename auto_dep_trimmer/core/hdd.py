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


# ---------------------------------------------------------------------------
# HDD Phase B: function / class-suite body pruning (after Detailed HDD).
# L1: remove fully-uncovered If / For / While / Try / With with dependency bundle
#     in the same stmt list (siblings after the candidate).
# ---------------------------------------------------------------------------

MAX_PHASE_B_TRIALS_PER_FILE = 40


def _phase_b_covered_set_for_file(covered_files, filepath):
    """Resolve covered line numbers for filepath; None means skip Phase B for this file."""
    if not isinstance(covered_files, dict):
        return None
    ap = os.path.abspath(filepath)
    for k, lines in covered_files.items():
        if os.path.abspath(k) == ap:
            if not lines:
                return None
            return set(int(x) for x in lines if isinstance(x, int))
    return None


def _phase_b_line_set_for_node(subtree):
    """All source lines touched by nodes in subtree (best-effort)."""
    lines = set()
    for n in ast.walk(subtree):
        ln = getattr(n, "lineno", None)
        if ln is None:
            continue
        try:
            lo = int(ln)
        except (TypeError, ValueError):
            continue
        hi = getattr(n, "end_lineno", None) or lo
        try:
            hi = int(hi)
        except (TypeError, ValueError):
            hi = lo
        if lo > hi:
            lo, hi = hi, lo
        lines.update(range(lo, hi + 1))
    return lines


def _phase_b_stmt_fully_uncovered(stmt, covered_set):
    if not covered_set:
        return False
    hit = _phase_b_line_set_for_node(stmt) & covered_set
    return not hit


class _PhaseBDefCollector(ast.NodeVisitor):
    """Names bound at the suite's scope inside stmt (skip nested class/function bodies)."""

    def __init__(self):
        self.defs = set()

    def visit_NamedExpr(self, node):
        if isinstance(node.target, ast.Name):
            self.defs.add(node.target.id)
        self.generic_visit(node)

    def visit_Assign(self, node):
        for t in node.targets:
            self._store_target(t)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self._store_target(node.target)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._store_target(node.target)
        self.generic_visit(node)

    def visit_Import(self, node):
        for a in node.names:
            self.defs.add(a.asname or a.name.split(".")[0])

    def visit_ImportFrom(self, node):
        for a in node.names:
            self.defs.add(a.asname or a.name)

    def visit_FunctionDef(self, node):
        self.defs.add(node.name)

    def visit_AsyncFunctionDef(self, node):
        self.defs.add(node.name)

    def visit_ClassDef(self, node):
        self.defs.add(node.name)

    def visit_For(self, node):
        self._store_target(node.target)
        self.generic_visit(node)

    def visit_AsyncFor(self, node):
        self._store_target(node.target)
        self.generic_visit(node)

    def visit_With(self, node):
        for item in node.items:
            if item.optional_vars is not None:
                self._store_target(item.optional_vars)
        self.generic_visit(node)

    def visit_AsyncWith(self, node):
        for item in node.items:
            if item.optional_vars is not None:
                self._store_target(item.optional_vars)
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if getattr(node, "name", None):
            self.defs.add(node.name)
        self.generic_visit(node)

    def _store_target(self, t):
        if isinstance(t, ast.Name):
            self.defs.add(t.id)
        elif isinstance(t, (ast.Tuple, ast.List)):
            for elt in t.elts:
                self._store_target(elt)
        elif isinstance(t, ast.Subscript) or isinstance(t, ast.Attribute):
            pass


def _phase_b_defs_in_stmt_for_bundle(stmt):
    c = _PhaseBDefCollector()
    c.visit(stmt)
    return c.defs


def _phase_b_uses_in_stmt(stmt):
    uses = set()
    for n in ast.walk(stmt):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            uses.add(n.id)
    return uses


def _phase_b_compute_bundle_indices(body_list, start_idx):
    """
    Transitive bundle: start stmt + later siblings in body_list that Load any name
    defined in the bundle (same idea as module-level HDD bundle, scoped to one suite).
    """
    n = len(body_list)
    if start_idx < 0 or start_idx >= n:
        return set()
    bundle = {start_idx}
    names = set(_phase_b_defs_in_stmt_for_bundle(body_list[start_idx]))
    changed = True
    while changed:
        changed = False
        for j in range(start_idx + 1, n):
            if j in bundle:
                continue
            uses = _phase_b_uses_in_stmt(body_list[j])
            if uses & names:
                bundle.add(j)
                names |= _phase_b_defs_in_stmt_for_bundle(body_list[j])
                changed = True
    return bundle


def _phase_b_replace_suite_indices_with_pass(suite, indices):
    for i in indices:
        if 0 <= i < len(suite):
            ph = ast.Pass()
            ast.copy_location(ph, suite[i])
            suite[i] = ph


def _phase_b_compile_ok(tree, filepath):
    try:
        ast.fix_missing_locations(tree)
        src = ast.unparse(tree)
        compile(src, filepath, "exec", dont_inherit=True)
        return True
    except Exception:
        return False


def _phase_b_walk_pairs(orig, trial):
    """Parallel DFS; raises ValueError on structural mismatch."""
    if type(orig) is not type(trial):
        raise ValueError("Phase B: AST type mismatch in deepcopy mirror")
    yield orig, trial
    fo = list(ast.iter_fields(orig))
    ft = list(ast.iter_fields(trial))
    if len(fo) != len(ft):
        raise ValueError("Phase B: AST field count mismatch")
    for (no, vo), (nt, vt) in zip(fo, ft):
        if no != nt:
            raise ValueError("Phase B: AST field name mismatch")
        if isinstance(vo, ast.AST) and isinstance(vt, ast.AST):
            yield from _phase_b_walk_pairs(vo, vt)
        elif isinstance(vo, list) and isinstance(vt, list):
            if len(vo) != len(vt):
                raise ValueError("Phase B: AST list length mismatch")
            for a, b in zip(vo, vt):
                if isinstance(a, ast.AST) and isinstance(b, ast.AST):
                    yield from _phase_b_walk_pairs(a, b)


def _phase_b_trial_counterpart(orig_root, trial_root, target_node):
    for o, t in _phase_b_walk_pairs(orig_root, trial_root):
        if o is target_node:
            return t
    return None


def _phase_b_short_desc(stmt):
    if isinstance(stmt, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return f"{type(stmt).__name__}({stmt.name})"
    return type(stmt).__name__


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

    def _test(self):
        self._last_oracle_error = None
        self._oracle_stats["attempts"] += 1
        try:
            script_dir = os.path.dirname(self.target_script)
            ret = subprocess.run(
                [sys.executable, self.target_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=self.oracle_timeout_seconds,
                cwd=script_dir,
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
        except subprocess.TimeoutExpired:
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
        self.logger.info("Starting HDD pruning (Fast + Detailed HDD + Phase B body)...")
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
            n_protected = sum(1 for f in files_to_process if os.path.abspath(f) in self.protected_files)
            self.logger.info(f"HDD detailed pruning will process {len(files_to_process)} covered files (including {n_protected} protected).")
            for filepath in files_to_process:
                if not os.path.exists(filepath):
                    continue
                # Allow HDD on protected files too (e.g. __init__.py can still be bundle-pruned).
                self._prune_file(filepath)

        self.logger.info("HDD Phase B: function/class-suite body pruning (dependency-aware)...")
        for filepath in files_to_process:
            if not os.path.exists(filepath):
                continue
            self._phase_b_prune_file(filepath, covered_files)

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

    def _prune_file(self, filepath):
        """Dependency-aware Detailed HDD: Def-Use map + atomic bundle pruning."""
        self.logger.info(f"HDD detailed pruning file: {filepath}")
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            print(f"Failed to parse {filepath}: {e}")
            return

        current_tree = tree
        made_progress = True
        while made_progress:
            made_progress = False
            try:
                def_names, use_stmts = _build_def_use_map(current_tree)
            except Exception as e:
                self.logger.warning(f"  Def-Use build failed for {filepath}: {e}")
                break
            body = current_tree.body
            for i in range(len(body) - 1, -1, -1):
                stmt = body[i]
                if _is_placeholder_stmt(stmt):
                    continue
                names = _names_defined_by_stmt(stmt)
                if not names:
                    continue
                bundle = _compute_bundle(def_names, use_stmts, stmt)
                if not bundle:
                    continue
                n_deps = len(bundle) - 1
                node_desc = self._stmt_desc(stmt)
                bundle_indices = {i for i, s in enumerate(current_tree.body) if s in bundle}
                bundle_descs = [self._stmt_desc(current_tree.body[idx]) for idx in sorted(bundle_indices)]
                self.logger.info(f"  HDD 触发依赖感知剪枝：节点 {node_desc} 连同其 {n_deps} 个依赖节点被打包测试")
                self.logger.info(f"  [Detailed HDD] 尝试剪枝: 文件={filepath}, 主节点={node_desc}, 依赖数={n_deps}, body索引={sorted(bundle_indices)}, bundle内容=[{', '.join(bundle_descs)}]")
                trial = copy.deepcopy(current_tree)
                _apply_bundle_replacement(trial, bundle_indices)
                if not self._write_tree(trial, filepath):
                    self.logger.info(f"  [Detailed HDD] 写入 trial 失败，跳过本 bundle")
                    continue
                if self._test():
                    self.logger.info(f"  [Detailed HDD] Oracle 通过 -> 已应用此次剪枝 (移除 1 个声明及 {n_deps} 个依赖节点)")
                    self.logger.info(f"  Bundle 剪枝成功：已移除 1 个声明及 {n_deps} 个依赖节点")
                    current_tree = trial
                    made_progress = True
                    break
                else:
                    self._write_tree(current_tree, filepath)
                    err_msg = (self._last_oracle_error or "unknown")[:400]
                    fc = (self._last_failure_meta or {}).get("failed_case_name") or "n/a"
                    self.logger.info(
                        f"  [Detailed HDD] Oracle 失败 -> 已回滚. failed_case={fc} 失败原因摘要: {err_msg}"
                    )
        # Write final version and mark as slimmed
        if self._write_tree(current_tree, filepath):
            _append_slimmer_marker(filepath)
            self.logger.info(f"HDD detailed slimming applied to {filepath}")

    def _phase_b_prepare_nested(self, stmt, filepath, covered_set, trials_dict, module_tree):
        if isinstance(stmt, ast.ClassDef):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, ast.If):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
            self._phase_b_visit_suite(stmt, "orelse", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, ast.For):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
            self._phase_b_visit_suite(stmt, "orelse", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, ast.While):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
            self._phase_b_visit_suite(stmt, "orelse", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, ast.Try):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
            for h in stmt.handlers:
                self._phase_b_visit_suite(h, "body", filepath, covered_set, trials_dict, module_tree)
            self._phase_b_visit_suite(stmt, "orelse", filepath, covered_set, trials_dict, module_tree)
            self._phase_b_visit_suite(stmt, "finalbody", filepath, covered_set, trials_dict, module_tree)
        elif isinstance(stmt, ast.With):
            self._phase_b_visit_suite(stmt, "body", filepath, covered_set, trials_dict, module_tree)
        else:
            match_cls = getattr(ast, "Match", None)
            if match_cls is not None and isinstance(stmt, match_cls):
                for c in stmt.cases:
                    self._phase_b_visit_suite(c, "body", filepath, covered_set, trials_dict, module_tree)

    def _phase_b_visit_suite(self, suite_parent, field_name, filepath, covered_set, trials_dict, module_tree):
        suite = getattr(suite_parent, field_name, None)
        if not isinstance(suite, list) or not suite:
            return
        for stmt in suite:
            self._phase_b_prepare_nested(stmt, filepath, covered_set, trials_dict, module_tree)

        i = len(suite) - 1
        while i >= 0:
            if trials_dict["count"] >= MAX_PHASE_B_TRIALS_PER_FILE:
                break
            stmt = suite[i]
            if isinstance(stmt, ast.Pass):
                i -= 1
                continue
            if isinstance(stmt, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                if _phase_b_stmt_fully_uncovered(stmt, covered_set):
                    bundle_idx = _phase_b_compute_bundle_indices(suite, i)
                    descs = [_phase_b_short_desc(suite[k]) for k in sorted(bundle_idx)]
                    self.logger.info(
                        "  [HDD Phase B] 尝试剪枝: 文件=%s 字段=%s 索引=%s 节点=[%s]",
                        filepath,
                        field_name,
                        sorted(bundle_idx),
                        ", ".join(descs),
                    )
                    try:
                        trial_root = copy.deepcopy(module_tree)
                        trial_parent = _phase_b_trial_counterpart(module_tree, trial_root, suite_parent)
                        if trial_parent is None:
                            self.logger.info("  [HDD Phase B] trial mirror failed, skip bundle")
                            i -= 1
                            continue
                        trial_suite = getattr(trial_parent, field_name)
                        if not isinstance(trial_suite, list):
                            i -= 1
                            continue
                        _phase_b_replace_suite_indices_with_pass(trial_suite, bundle_idx)
                        if not _phase_b_compile_ok(trial_root, filepath):
                            self.logger.info("  [HDD Phase B] compile 检查未通过 -> 跳过")
                            i -= 1
                            continue
                        if not self._write_tree(trial_root, filepath):
                            self.logger.info("  [HDD Phase B] 写入 trial 失败 -> 跳过")
                            i -= 1
                            continue
                        if self._test():
                            _phase_b_replace_suite_indices_with_pass(suite, bundle_idx)
                            trials_dict["count"] += 1
                            self.logger.info(
                                "  [HDD Phase B] Oracle 通过 -> 已应用 (字段=%s 索引=%s)",
                                field_name,
                                sorted(bundle_idx),
                            )
                            if not self._write_tree(module_tree, filepath):
                                self.logger.warning("  [HDD Phase B] 写回主 AST 失败")
                            i = len(suite) - 1
                            continue
                        self._write_tree(module_tree, filepath)
                        err_msg = (self._last_oracle_error or "unknown")[:400]
                        fc = (self._last_failure_meta or {}).get("failed_case_name") or "n/a"
                        self.logger.info(
                            "  [HDD Phase B] Oracle 失败 -> 已回滚 failed_case=%s 摘要: %s",
                            fc,
                            err_msg,
                        )
                    except ValueError as e:
                        self.logger.warning("  [HDD Phase B] AST 镜像异常: %s", e)
            i -= 1

    def _phase_b_prune_file(self, filepath, covered_files):
        covered_set = _phase_b_covered_set_for_file(covered_files, filepath)
        if covered_set is None:
            self.logger.info("HDD Phase B skipped (no usable line coverage): %s", filepath)
            return
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            self.logger.warning("HDD Phase B parse failed for %s: %s", filepath, e)
            return
        trials_dict = {"count": 0}
        try:
            self._phase_b_visit_suite(tree, "body", filepath, covered_set, trials_dict, tree)
        except ValueError as e:
            self.logger.warning("HDD Phase B aborted for %s: %s", filepath, e)
            return
        if self._write_tree(tree, filepath):
            _append_slimmer_marker(filepath)
            if trials_dict["count"] > 0:
                self.logger.info(
                    "HDD Phase B slimming applied to %s (%d accepted bundle(s))",
                    filepath,
                    trials_dict["count"],
                )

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