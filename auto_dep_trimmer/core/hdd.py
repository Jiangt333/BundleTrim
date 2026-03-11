import ast
import importlib
import os
import shutil
import subprocess
import sys


class HDDController:
    MAX_NODE_TRIALS_PER_FILE = 40
    ENABLE_DETAILED_HDD = False
    def __init__(self, target_script, library_paths, output_dir=None, protected_files=None):
        self.target_script = target_script
        self.library_paths = [os.path.abspath(lp) for lp in library_paths]
        self.backup_paths = [lp + ".bak" for lp in self.library_paths]
        self.protected_files = {os.path.abspath(path) for path in (protected_files or set())}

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
        try:
            ret = subprocess.run(
                [sys.executable, self.target_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=15,
            )
            return ret.returncode == 0
        except subprocess.TimeoutExpired:
            return False

    def prune(self, covered_files=None):
        print("Starting HDD Pruning...")

        if not self._test():
            print("ERROR: Baseline test failed BEFORE HDD started! Restoring and aborting.")
            self._restore()
            return False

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
            print(f"HDD fast pass on {len(uncovered_files)} non-covered files.")
            for filepath in uncovered_files:
                self._fast_prune_file(filepath)

        if self.ENABLE_DETAILED_HDD:
            print(f"HDD detailed pruning will process {len(files_to_process)} covered files.")
            for filepath in files_to_process:
                if not os.path.exists(filepath):
                    continue
                self._prune_file(filepath)

        if not self._test():
            print("ERROR: Final verification failed! Restoring.")
            self._restore()
            return False

        print("HDD Pruning Completed Successfully.")
        return True

    def _prune_file(self, filepath):
        print(f"HDD Pruning {filepath}...")
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            print(f"Failed to parse {filepath}: {e}")
            return

        self._dd_list(tree.body, tree, filepath)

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
                print(f"  Fast-pruned module to pass: {filepath}")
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