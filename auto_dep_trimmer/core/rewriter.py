import ast
import os

class Rewriter(ast.NodeTransformer):
    def __init__(self, covered_lines):
        self.covered_lines = covered_lines
        self.current_file = None

    def _is_covered(self, node):
        """
        Check if any line in the node's range involves execution.
        """
        # Some nodes might be purely structural or synthetic
        if not hasattr(node, 'lineno'):
            return False
            
        start = node.lineno
        end = getattr(node, 'end_lineno', start)
        # We assume if *any* line of the statement is hit, we keep the statement structure.
        # But for blocks, we might want to prune internals.
        for line in range(start, end + 1):
            if line in self.covered_lines:
                return True
        return False

    def visit_block(self, node):
        """
        Helper for block statements (If, For, While, Try, With, FunctionDef, ClassDef).
        """
        if not self._is_covered(node):
            return ast.Pass()
        # If the header is covered, we visit children (body) to prune inner statements
        self.generic_visit(node)
        return node
    
    def visit_stmt(self, node):
        """
        Helper for simple statements (Assign, Expr, Return, etc).
        """
        if not self._is_covered(node):
            return ast.Pass()
        return node

    # Block Statements
    visit_FunctionDef = visit_block
    visit_AsyncFunctionDef = visit_block
    visit_ClassDef = visit_block
    visit_If = visit_block
    visit_For = visit_block
    visit_AsyncFor = visit_block
    visit_While = visit_block
    visit_With = visit_block
    visit_AsyncWith = visit_block
    visit_Try = visit_block

    # Simple Statements
    visit_Assign = visit_stmt
    visit_AnnAssign = visit_stmt
    visit_AugAssign = visit_stmt
    visit_Expr = visit_stmt
    visit_Return = visit_stmt
    visit_Delete = visit_stmt
    visit_Raise = visit_stmt
    visit_Assert = visit_stmt
    visit_Global = visit_stmt
    visit_Nonlocal = visit_stmt
    visit_Break = visit_stmt
    visit_Continue = visit_stmt
    
    # Imports - defaulting to remove (None) instead of pass for cleaner file
    def visit_Import(self, node):
        if not self._is_covered(node):
            return None 
        return node

    def visit_ImportFrom(self, node):
        if not self._is_covered(node):
            return None
        return node

class ASTRewriter:
    def __init__(self, library_path, covered_lines_map):
        self.library_path = library_path
        self.covered_lines_map = covered_lines_map

    def rewrite(self):
        for filename, covered_lines in self.covered_lines_map.items():
            if not filename.startswith(self.library_path):
                continue
            
            # Skip empty coverage (file not executed at all)
            # Actually, if file is not in map, it wasn't executed. 
            # We don't need to rewrite it, we can just delete it?
            # But the Rewriter class iterates over covered_lines_map items.
            # So we only rewrite files that were touched.
            # Files NOT touched should be removed?
            # The current logic only rewrites touched files.
            # HDD logic should probably handle file deletion for untouched files.
            # For now, let's just rewrite the touched ones.

            try:
                with open(filename, "r") as f:
                    source = f.read()

                tree = ast.parse(source)
                rewriter = Rewriter(covered_lines)
                new_tree = rewriter.visit(tree)
                ast.fix_missing_locations(new_tree)
                
                new_source = ast.unparse(new_tree)
                
                with open(filename, "w") as f:
                    f.write(new_source)
                    
            except Exception as e:
                print(f"Failed to rewrite {filename}: {e}")
