import ast
import os
import json
from collections import defaultdict

class ScopeAwareScanner(ast.NodeVisitor):
    def __init__(self, file_path):
        self.file_path = file_path
        self.import_map = {}
        # [新增] 记录文件内部定义的函数名
        self.internal_functions = set()
        self.scope_dependencies = defaultdict(set)
        self.current_scope = "global"
        self.nodes = []
        self.edges = []

    def run(self, output_filename="lambda_dependencies_scoped.json"):
        if not os.path.exists(self.file_path):
            print(f"[!] 错误：找不到文件 {self.file_path}")
            return

        with open(self.file_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)
        
        # --- 阶段 1: 预扫描内部函数定义 ---
        # 这一步是为了让后续扫描知道 'handler' 是一个有效的内部依赖，而不是普通变量
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                self.internal_functions.add(node.name)

        # --- 阶段 2: 深度依赖扫描 ---
        self.visit(tree)
        
        self._build_graph()
        return self.export(output_filename)

    # --- AST 访问者方法 ---

    def visit_Import(self, node):
        for alias in node.names:
            self.import_map[alias.asname or alias.name] = alias.name
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            full = f"{module}.{alias.name}"
            self.import_map[alias.asname or alias.name] = full
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        previous_scope = self.current_scope
        self.current_scope = node.name
        self.generic_visit(node)
        self.current_scope = previous_scope

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name):
            obj_name = node.value.id
            attr_name = node.attr
            dep = None
            
            if obj_name in self.import_map:
                dep = f"{self.import_map[obj_name]}.{attr_name}"
            elif obj_name == 'logger': # 特殊处理全局对象
                 dep = f"{obj_name}.{attr_name}"
            
            if dep:
                self.scope_dependencies[self.current_scope].add(dep)
        
        self.generic_visit(node)

    def visit_Call(self, node):
        # 处理函数调用 func()
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            dep = None
            
            # 情况 1: 调用了外部导入的库
            if func_name in self.import_map:
                dep = self.import_map[func_name]
            
            # [新增] 情况 2: 调用了内部定义的函数 (例如 test1 调用 handler)
            elif func_name in self.internal_functions:
                # 标记依赖为内部函数，格式统一加前缀以示区分
                dep = f"lambda.{func_name}"

            if dep:
                # 避免自引用（递归调用不画边）
                current_full_scope = f"lambda.{self.current_scope}"
                if dep != current_full_scope:
                    self.scope_dependencies[self.current_scope].add(dep)
        
        self.generic_visit(node)

    # [新增] 处理直接变量引用 (例如 result = handler)
    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            name = node.id
            dep = None
            # 如果引用的是内部函数名
            if name in self.internal_functions:
                 dep = f"lambda.{name}"
            
            if dep:
                current_full_scope = f"lambda.{self.current_scope}"
                if dep != current_full_scope:
                    self.scope_dependencies[self.current_scope].add(dep)
        # 注意：这里不调用 generic_visit，避免 Name 节点在 visit_Call 中被重复处理

    # --- 图构建与导出 ---

    def _build_graph(self):
        for scope, deps in self.scope_dependencies.items():
            source_id = f"lambda.{scope}" if scope != "global" else "lambda"
            
            if not any(n['id'] == source_id for n in self.nodes):
                self.nodes.append({"id": source_id})

            for dep in sorted(list(deps)):
                if not any(n['id'] == dep for n in self.nodes):
                    self.nodes.append({"id": dep})
                
                self.edges.append({
                    "source": source_id,
                    "target": dep
                })

    def export(self, filename):
        output_data = {
            "import_map": self.import_map,  # [新增] 导出别名映射表，方便调试
            "nodes": self.nodes,
            "edges": self.edges
        }
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=4, ensure_ascii=False)
        
        print(f"[+] 依赖分析完成！结果已保存至: {os.path.abspath(filename)}")
        print(f"[+] 捕获到的导入映射: {json.dumps(self.import_map, indent=2)}") # 在控制台也打印出来
        return output_data

if __name__ == "__main__":
    TARGET_FILE = "/home/jiangt/Agent-FaaS/test/app3/lambda.py"
    OUTPUT_FILE = "lambda_dependencies_scoped.json"
    
    scanner = ScopeAwareScanner(TARGET_FILE)
    scanner.run(OUTPUT_FILE)