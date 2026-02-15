import ast
import os
import sys

# 确保环境支持 (Python 3.9+)
if sys.version_info < (3, 9):
    raise RuntimeError("NSGD v4.0 需要 Python 3.9+ 以支持 ast.unparse")

class AstPruner(ast.NodeTransformer):
    def __init__(self, active_lines, dead_imports, dead_assignments):
        self.active_lines = active_lines
        self.dead_imports = dead_imports
        self.dead_assignments = dead_assignments
        self.modified = False
        self.modified_count = 0

    def _is_active(self, node):
        """检查节点是否被 Trace 覆盖"""
        if not hasattr(node, 'lineno'): return True # 无行号节点保守保留
        # 获取节点行号范围
        start = node.lineno
        end = getattr(node, 'end_lineno', start)
        # 只要有一行被 trace，就视为 active
        node_lines = set(range(start, end + 1))
        return not node_lines.isdisjoint(self.active_lines)

    # --- 1. Docstring 清洗 (强力) ---
    def visit_Module(self, node):
        self.generic_visit(node)
        # 移除文件头部的 Docstring
        if (node.body and isinstance(node.body[0], ast.Expr) and 
            isinstance(node.body[0].value, ast.Constant) and 
            isinstance(node.body[0].value.value, str)):
            self.modified_count += 1
            node.body.pop(0)
        return node

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        # 1. 函数未执行 -> Stub
        if not self._is_active(node):
            self.modified_count += 1
            node.body = [ast.Pass()]
            node.decorator_list = []
            return node
        
        # 2. 移除函数内 Docstring
        if (node.body and isinstance(node.body[0], ast.Expr) and 
            isinstance(node.body[0].value, ast.Constant) and 
            isinstance(node.body[0].value.value, str)):
            self.modified_count += 1
            node.body.pop(0)
            if not node.body: node.body = [ast.Pass()]
        return node

    def visit_ClassDef(self, node):
        self.generic_visit(node)
        if not self._is_active(node):
            self.modified_count += 1
            node.body = [ast.Pass()]
            node.decorator_list = []
            return node
        
        # 移除类 Docstring
        if (node.body and isinstance(node.body[0], ast.Expr) and 
            isinstance(node.body[0].value, ast.Constant) and 
            isinstance(node.body[0].value.value, str)):
            self.modified_count += 1
            node.body.pop(0)
            if not node.body: node.body = [ast.Pass()]
        return node

    # --- 2. 逻辑剪枝 (Coverage Driven) ---
    def visit_If(self, node):
        self.generic_visit(node)
        # 如果整个 If 块都没执行，直接删除 (返回 None)
        if not self._is_active(node):
            self.modified_count += 1
            return None 
        return node

    def visit_Try(self, node):
        self.generic_visit(node)
        if not self._is_active(node):
            self.modified_count += 1
            return None
        return node

    # --- 3. 导入剪枝 (Static + Coverage) ---
    def visit_Import(self, node):
        new_names = []
        for alias in node.names:
            if alias.name not in self.dead_imports:
                new_names.append(alias)
            else:
                self.modified_count += 1
        
        if not new_names: return None
        node.names = new_names
        return node

    def visit_ImportFrom(self, node):
        # 即使 import *，如果没 Trace 到，也删！
        if not self._is_active(node):
            self.modified_count += 1
            return None

        new_names = []
        for alias in node.names:
            if alias.name == '*': 
                new_names.append(alias)
                continue
            
            name = alias.asname if alias.asname else alias.name
            if name not in self.dead_imports:
                new_names.append(alias)
            else:
                self.modified_count += 1
        
        if not new_names: return None
        node.names = new_names
        return node

    # --- 4. 赋值剪枝 (Dependency Guided DD) ---
    def visit_Assign(self, node):
        # x = ...
        # 如果 Trace 显示未执行 -> 删
        if not self._is_active(node):
            self.modified_count += 1
            return None
        
        # 如果 Trace 显示执行了，但 Static 分析说它后面没被用 -> 删！
        # (这就是 L-TRIM 能删 use_hugepage 的原因，现在我们也能了)
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            if target in self.dead_assignments:
                self.modified_count += 1
                return None # 激进删除
        
        return node

class Surgeon:
    def perform_surgery(self, file_path, active_lines, dead_imports, dead_assignments):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            source = f.read()
        
        # __init__ 豁免逻辑：即使没有任何 Trace，也要跑一次来清理 Docstring
        if not active_lines and not dead_imports and not dead_assignments and "__init__" not in file_path:
            return source

        try:
            tree = ast.parse(source)
            pruner = AstPruner(active_lines, dead_imports, dead_assignments)
            new_tree = pruner.visit(tree)
            
            if pruner.modified_count > 0:
                print(f"🔪 [Surgeon] {os.path.basename(file_path)}: 优化了 {pruner.modified_count} 处 (AST/DD)")
                ast.fix_missing_locations(new_tree)
                # 使用 unparse 生成代码，这会自动去掉所有原始格式和注释，进一步瘦身
                return ast.unparse(new_tree)
            return source
        except Exception as e:
            print(f"⚠️ {os.path.basename(file_path)} AST 失败: {e}")
            return source