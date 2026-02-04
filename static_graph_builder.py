import ast
import json
import os
import sys
from pycg.pycg import CallGraphGenerator
from pycg import formats

class DependencyScanner(ast.NodeVisitor):
    """
    自定义 AST 扫描器，用于提取函数与 Import 符号之间的直接依赖关系。
    目标：建立 { "function_name": ["numpy", "json.dumps"] } 的映射。
    """
    def __init__(self):
        self.func_import_map = {}  # 格式: func_name -> set(used_names)
        self.current_scope = "global"
        self.imports = {}          # 记录所有 import 语句的位置信息，方便后续删除
        self.scope_stack = []

    def visit_Import(self, node):
        for alias in node.names:
            self.imports[alias.name] = {"lineno": node.lineno, "type": "import"}
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            full_name = f"{module}.{alias.name}"
            self.imports[full_name] = {"lineno": node.lineno, "type": "import_from"}
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        # 进入新函数作用域
        self.scope_stack.append(self.current_scope)
        self.current_scope = node.name
        self.func_import_map[self.current_scope] = set()
        
        self.generic_visit(node)
        
        # 退出作用域
        self.current_scope = self.scope_stack.pop()

    def visit_Name(self, node):
        # 记录变量读取 (Load)，这是判断是否使用 Import 的依据
        if isinstance(node.ctx, ast.Load):
            if self.current_scope != "global":
                self.func_import_map[self.current_scope].add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        # 处理 obj.attr 的情况，例如 numpy.array
        # 我们尝试提取最左侧的名字（root name）
        root = self._get_root_name(node)
        if root and self.current_scope != "global":
            self.func_import_map[self.current_scope].add(root)
        self.generic_visit(node)

    def _get_root_name(self, node):
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return self._get_root_name(node.value)
        return None

def build_static_graph(entry_file, project_root):
    # 1. 使用 PyCG 生成全量调用图 (Call Graph)
    # 这能帮我们解决 "handler 调用了 helper，helper 又调用了 numpy" 这种传递依赖
    print(f"[*] 正在使用 PyCG 分析调用关系: {entry_file} ...")
    cg_gen = CallGraphGenerator([entry_file], project_root, -1, "call-graph")
    cg_gen.analyze()
    call_graph = formats.Simple(cg_gen).generate()

    # 2. 使用自定义 AST Scanner 提取符号依赖
    # 这能帮我们解决 "handler 到底用了哪个 import" 的问题
    print(f"[*] 正在扫描符号依赖...")
    scanner = DependencyScanner()
    
    with open(entry_file, "r", encoding="utf-8") as f:
        source = f.read()
    
    tree = ast.parse(source)
    scanner.visit(tree)

    # 3. 数据融合与清洗
    # 将 set 转换为 list 以便 JSON 序列化
    symbol_deps = {k: list(v) for k, v in scanner.func_import_map.items()}
    
    final_graph = {
        "meta": {
            "entry_file": entry_file,
            "project_root": project_root
        },
        "imports_info": scanner.imports,   # 所有的 Import 语句位置
        "call_graph": call_graph,          # 函数间的调用关系 (PyCG)
        "symbol_deps": symbol_deps         # 函数内的符号使用 (AST)
    }

    return final_graph

if __name__ == "__main__":
    # 配置你的路径
    # 注意：为了让 PyCG 正常工作，最好指向包含所有依赖的 dist 目录，或者你的 venv 环境
    # 这里我们演示针对 lambda.py 的分析
    TARGET_FILE = "/home/jiangt/Agent-FaaS/test/app3/lambda.py"
    PROJECT_ROOT = "/home/jiangt/Agent-FaaS/test/app3"
    OUTPUT_FILE = "static_dep_graph.json"

    if not os.path.exists(TARGET_FILE):
        print(f"错误: 找不到文件 {TARGET_FILE}")
        sys.exit(1)

    graph_data = build_static_graph(TARGET_FILE, PROJECT_ROOT)
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(graph_data, f, indent=4, ensure_ascii=False)
    
    print(f"[+] 静态图谱构建完成！已保存至: {OUTPUT_FILE}")