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
             shutil.copytree(self.library_path, self.backup_path, dirs_exist_ok=True)
             
    def _restore(self):
        shutil.rmtree(self.library_path)
        shutil.copytree(self.backup_path, self.library_path)

    def _test(self):
        """
        Runs the target script and returns True if successful (Exit code 0).
        Actually we can reuse Tracer or just run os.system.
        We need to make sure functionality is PRESERVED.
        For lambda, return value checking might be needed, but exit code 0 is checking basic crash.
        """
        # Simple run
        ret = os.system(f"python3 {self.target_script} > /dev/null 2>&1")
        return ret == 0

    def prune(self):
        print("Starting HDD Pruning...")
        
        # 1. Level 1: Prune imports in __init__.py
        init_file = os.path.join(self.library_path, "__init__.py")
        if os.path.exists(init_file):
            self._prune_file(init_file)
            
        print("HDD Pruning Completed.")
        
    def _prune_file(self, filepath):
        print(f"HDD Pruning {filepath}...")
        with open(filepath, "r") as f:
            source = f.read()
        
        tree = ast.parse(source)
        original_tree = tree
        
        # We iterate over top-level nodes in reverse to safely delete
        # This is a comprehensive implementation, for brevity let's handle Imports specifically
        # as requested by user.
        
        candidates = [] # list of (index, node)
        for i, node in enumerate(tree.body):
            # Expanded candidates to include blocks (If, Try) which might contain the failing code
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Expr, ast.Assign, ast.If, ast.Try)):
                candidates.append((i, node))
        
        # Try removing each candidate
        # We need to work on a copy of the list to avoid index shifting issues if we modify one by one
        # Actually, simpler: iterate candidates, try removing one, test, if success -> keep removed.
        
        # We modify 'tree.body' in place.
        # But we need to rollback if test fails.
        
        # Strategy:
        # Loop through candidates.
        # For each candidate:
        #   Remove it from tree.
        #   Write tree to file.
        #   Test.
        #   If fail: Restore node (add back).
        
        # To handle index shifts, we can work on the list logic carefully or rebuild tree every time.
        # Rebuilding is safer.
        
        kept_indices = set(range(len(tree.body)))
        
        original_body = list(tree.body) # Keep reference to original nodes
        
        # Optimize: Batch removal? (Delta Debugging) - For now, sequential (Simple HDD)
        for i, node in reversed(candidates):
            # Try removing node i
            kept_indices.remove(i)
            
            # Reconstruct body using ORIGINAL nodes
            new_body = [original_body[k] for k in sorted(kept_indices)]
            tree.body = new_body

            
            # Write
            try:
                with open(filepath, "w") as f:
                    f.write(ast.unparse(tree))
            except Exception as e:
                print(f"Unparse failed: {e}")
                kept_indices.add(i) # treat as fail
                continue
            
            # Test
            if self._test():
                print(f"  Successfully pruned node {i} type {type(node).__name__}")
            else:
                # Restore
                print(f"  Pruning node {i} failed, restoring.")
                kept_indices.add(i)
                # We need to restore the file content for next iteration? 
                # Yes, conceptually. But in next iteration we write again.
                # But if execution crashes, we might have corrupted state.
                # Re-writing valid tree (with i restored) is needed immediately?
                # Yes, because next test depends on it?
                # Actually, next iteration removes i-1.
                # If we don't restore i, next iteration runs with i deleted?
                # No, we assume i IS deleted if test passed.
                # If test FAILED, we must Add i back (kept_indices.add(i)).
                pass
        
        # Final write using ORIGINAL nodes
        new_body = [original_body[k] for k in sorted(kept_indices)]
        tree.body = new_body
        with open(filepath, "w") as f:
            f.write(ast.unparse(tree))

    def cleanup(self):
        if os.path.exists(self.backup_path):
             shutil.rmtree(self.backup_path)
