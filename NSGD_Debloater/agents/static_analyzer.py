import ast
import os

class UsageAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.used_symbols = set()      # 被使用的符号 (Load)
        self.defined_symbols = set()   # 被定义的符号 (Import/Assign)
        self.symbol_type = {}          # 记录符号类型: 'import' 或 'assign'

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name
            self.defined_symbols.add(name)
            self.symbol_type[name] = 'import'

    def visit_Assign(self, node):
        # 记录顶层赋值: x = ...
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.defined_symbols.add(target.id)
                self.symbol_type[target.id] = 'assign'

    def visit_Name(self, node):
        # 如果符号被读取 (Load)，则视为“被使用”
        if isinstance(node.ctx, ast.Load):
            self.used_symbols.add(node.id)

    def visit_Attribute(self, node):
        self.generic_visit(node)

class DependencyOracle:
    def __init__(self, lib_root):
        self.lib_root = os.path.abspath(lib_root)
        self.dead_symbols = {} # {filepath: {symbol_names}}

    def analyze_usage(self, file_path):
        with open(file_path, "r", errors="ignore") as f:
            try:
                tree = ast.parse(f.read())
            except:
                return set()

        analyzer = UsageAnalyzer()
        analyzer.visit(tree)
        
        # 找出“定义了”但“没被使用”的符号
        # 注意：排除 __all__，因为它通常是被外部使用的
        dead = set()
        for sym in analyzer.defined_symbols:
            if sym not in analyzer.used_symbols:
                # 保守策略：不删 __all__ 里的东西，防止破坏导出
                if sym == "__all__": continue
                dead.add(sym)
        
        return dead

    def build_kill_list(self):
        print("🕸️ [Static] 正在分析静态符号使用情况 (Imports & Assigns)...")
        for root, _, files in os.walk(self.lib_root):
            for file in files:
                if not file.endswith(".py"): continue
                path = os.path.join(root, file)
                
                unused = self.analyze_usage(path)
                if unused:
                    self.dead_symbols[path] = unused
        return self.dead_symbols