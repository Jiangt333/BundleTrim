import os
import ast
import shutil
from .tracer import Tracer
from .rewriter import Rewriter

class HDDController:
    def __init__(self, target_script, library_path, output_dir=None):
        self.target_script = target_script
        self.library_path = library_path
        self.backup_path = library_path + ".bak"
        # Create a backup immediately
        if os.path.exists(self.library_path):
             # Remove existing backup if any (from previous interrupted runs)
             if os.path.exists(self.backup_path):
                 shutil.rmtree(self.backup_path)
             shutil.copytree(self.library_path, self.backup_path, dirs_exist_ok=True)
             
    def _restore(self):
        if os.path.exists(self.library_path):
            shutil.rmtree(self.library_path)
        shutil.copytree(self.backup_path, self.library_path)

    def _test(self):
        """
        Runs the target script and returns True if successful (Exit code 0).
        """
        ret = os.system(f"python3 {self.target_script} > /dev/null 2>&1")
        return ret == 0

    def prune(self, covered_files=None):
        print("Starting HDD Pruning...")
        
        # If covered_files is provided, use it. Otherwise walk logic.
        files_to_process = []
        if covered_files:
             files_to_process = [f for f in covered_files if f.startswith(self.library_path)]
        else:
            for root, dirs, files in os.walk(self.library_path):
                for file in files:
                    if file.endswith(".py"):
                        files_to_process.append(os.path.join(root, file))
        
        print(f"HDD Pruning will process {len(files_to_process)} files.")
        
        for filepath in files_to_process:
            if not os.path.exists(filepath):
                continue
            self._prune_file(filepath)
            
        print("HDD Pruning Completed.")
        
    def _prune_file(self, filepath):
        print(f"HDD Pruning {filepath}...")
        try:
            with open(filepath, "r") as f:
                source = f.read()
            tree = ast.parse(source)
        except Exception as e:
            print(f"Failed to parse {filepath}: {e}")
            return

        # Start recursive pruning on the module body
        self._dd_list(tree.body, filepath)
        
        # Write final result (though _dd_list updates file on successful prunes, 
        # we might want a final write if we modified in memory structure that wasn't flushed?
        # No, _dd_list writes on success. But for blocks, we modify children.
        # So we should write at the end to be sure?)
        # Actually _dd_list logic: "Try delete -> Test".
        # If delete success, file IS written without node.
        # If delete fail -> Restore.
        # If Restore -> We might need to recurse. Recursive calls modify children and write file.
        # So file should be consistent.

    def _write_tree(self, tree, filepath):
        try:
            with open(filepath, "w") as f:
                f.write(ast.unparse(tree))
            return True
        except Exception as e:
            print(f"Unparse failed: {e}")
            return False

    def _dd_list(self, nodes_list, filepath):
        """
        Iterates over a list of nodes (statements) and tries to prune them.
        """
        # We iterate backwards to allow deletion without index issues
        # (Though we are modifying the list in place)
        
        i = len(nodes_list) - 1
        while i >= 0:
            node = nodes_list[i]
            
            # Optimization: Only prune specific types to save time, 
            # or allow everything? User wants "aggressive".
            # Let's focus on logic/imports/vars.
            # Skip docstrings (Expr -> Constant string) usually?
            # But "unwanted code" includes docstrings? LTrim usually keeps structure.
            # Let's try to prune everything that is a statement.
            
            # 1. Try removing the node entirely
            removed_node = nodes_list.pop(i)
            
            # We need to construct a FULL tree to write the file.
            # But we only have reference to 'nodes_list'.
            # 'nodes_list' is part of the 'tree' object we parsed in _prune_file.
            # Wait, Python objects are references. 
            # 'tree.body' passed to _dd_list IS the same list object.
            # So modifying 'nodes_list' modifies 'tree'.
            # BUT we need 'tree' to unparse.
            # We don't have 'tree' here.
            # FIX: We need to parse/unparse from ROOT.
            # This is hard if we only pass list.
            # Solution: We need to pass 'root_tree' or just Read-Modify-Write at file level?
            # Or use 'ast.Module(body=nodes_list)' for fragments? No, unparse needs valid context sometimes.
            # Valid Context strategy: 
            # We assume 'nodes_list' is attached to the tree we parsed in _prune_file.
            # We can't easily access ROOT from a node or list in standard AST.
            
            # Workaround: Re-parse file every time? Slow.
            # Better: Pass 'tree' explicitly?
            # If we are deep in recursion, 'tree' (Module) doesn't help unparse a sub-list.
            # 'ast.unparse(root_tree)' works if we modified the tree in place.
            # So we MUST have reference to root_tree.
            
            # Let's change signature: _dd_list(nodes_list, root_tree, filepath)
            pass

class HDDController:
    def __init__(self, target_script, library_path, output_dir=None):
        self.target_script = target_script
        self.library_path = library_path
        self.backup_path = library_path + ".bak"
        if os.path.exists(self.library_path):
             if os.path.exists(self.backup_path):
                 shutil.rmtree(self.backup_path)
             shutil.copytree(self.library_path, self.backup_path, dirs_exist_ok=True)
             
    def _restore(self):
        if os.path.exists(self.library_path):
            shutil.rmtree(self.library_path)
        shutil.copytree(self.backup_path, self.library_path)

    def _test(self):
        ret = os.system(f"python3 {self.target_script} > /dev/null 2>&1")
        return ret == 0

    def prune(self, covered_files=None):
        print("Starting HDD Pruning...")
        files_to_process = []
        if covered_files:
             files_to_process = [f for f in covered_files if f.startswith(self.library_path)]
        else:
            for root, dirs, files in os.walk(self.library_path):
                for file in files:
                    if file.endswith(".py"):
                        files_to_process.append(os.path.join(root, file))
        
        print(f"HDD Pruning will process {len(files_to_process)} files.")
        for filepath in files_to_process:
            if not os.path.exists(filepath):
                continue
            self._prune_file(filepath)
        print("HDD Pruning Completed.")
        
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

    def _write_tree(self, tree, filepath):
        try:
            with open(filepath, "w") as f:
                f.write(ast.unparse(tree))
            return True
        except Exception as e:
            print(f"Unparse failed: {e}")
            return False

    def _dd_list(self, nodes_list, root_tree, filepath):
        i = len(nodes_list) - 1
        while i >= 0:
            node = nodes_list[i]
            
            # skip purely structural/synthetic nodes matching 'pass' if strictly not needed?
            # NO, keep Logic simply: Try delete.
            
            # 1. Try removing node
            removed_node = nodes_list.pop(i)
            
            if self._write_tree(root_tree, filepath) and self._test():
                print(f"  Pruned node {type(node).__name__} at index {i}")
                # Node removed successfully. Continue to next (i-1).
            else:
                # Restore node
                nodes_list.insert(i, removed_node)
                # 2. Try minimizing (Splitting Imports, Recursing)
                self._dd_node(node, root_tree, filepath)
            
            i -= 1

    def _dd_node(self, node, root_tree, filepath):
        # Handle Import splitting
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = node.names
            if len(names) > 1:
                # Iterate names and try removing them
                j = len(names) - 1
                while j >= 0:
                    removed_alias = names.pop(j)
                    if self._write_tree(root_tree, filepath) and self._test():
                        print(f"  Pruned alias {removed_alias.name}")
                    else:
                        names.insert(j, removed_alias)
                    j -= 1
        
        # Handle Container Recursion (If, Try, FunctionDef, ClassDef, module body is handled by _dd_list)
        # Note: FunctionDef/ClassDef body pruning is risky if the function IS used.
        # But if parts of the function are unused (e.g. imports inside function), we should prune them.
        # So yes, recurse.
        
        if hasattr(node, 'body') and isinstance(node.body, list):
            self._dd_list(node.body, root_tree, filepath)
            
        if hasattr(node, 'orelse') and isinstance(node.orelse, list):
            self._dd_list(node.orelse, root_tree, filepath)
        
        if hasattr(node, 'finalbody') and isinstance(node.finalbody, list):
             self._dd_list(node.finalbody, root_tree, filepath)

    def cleanup(self):
        if os.path.exists(self.backup_path):
             shutil.rmtree(self.backup_path)
