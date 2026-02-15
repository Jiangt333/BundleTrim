import ast
import os

class DefUseAnalyzer(ast.NodeVisitor):
    def __init__(self):
        # 记录被定义的符号 {name: Node}
        self.definitions = {}
        # 记录被使用的符号 {name}
        self.usages = set()
        # 记录 Import 的别名
        self.imported_names = set()

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name
            self.definitions[name] = node
            self.imported_names.add(name)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == '*': continue
            name = alias.asname if alias.asname else alias.name
            self.definitions[name] = node
            self.imported_names.add(name)

    def visit_Assign(self, node):
        # 记录赋值: x = 1
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.definitions[target.id] = node
        self.generic_visit(node)

    def visit_Name(self, node):
        # 如果是读取操作
        if isinstance(node.ctx, ast.Load):
            self.usages.add(node.id)

    def visit_Attribute(self, node):
        self.generic_visit(node)

class DependencyOracle:
    def __init__(self, lib_root):
        self.lib_root = os.path.abspath(lib_root)

    def analyze(self, file_path):
        """
        分析文件，返回:
        1. dead_imports: 没用的引用
        2. dead_assignments: 没用的变量赋值 (这是超越 L-TRIM 的关键)
        """
        with open(file_path, "r", errors="ignore") as f:
            try:
                tree = ast.parse(f.read())
            except:
                return set(), set()

        analyzer = DefUseAnalyzer()
        analyzer.visit(tree)
        
        dead_imports = set()
        dead_assignments = set()

        for name, node in analyzer.definitions.items():
            if name not in analyzer.usages:
                # 排除 __all__ 等特殊变量
                if name.startswith("__") and name.endswith("__"):
                    continue
                
                if name in analyzer.imported_names:
                    dead_imports.add(name)
                else:
                    dead_assignments.add(name) # 这是一个“虽然执行了但没用”的变量
        
        return dead_imports, dead_assignments