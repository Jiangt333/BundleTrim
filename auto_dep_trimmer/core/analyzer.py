import ast

class Analyzer:
    def __init__(self):
        pass

    def analyze(self, filepath):
        """
        Builds a hierarchical map of the file's AST.
        Returns a structure suitable for HDD processing.
        """
        try:
            with open(filepath, "r") as f:
                tree = ast.parse(f.read())
            return tree
        except Exception as e:
            return None
