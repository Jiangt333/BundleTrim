import ast
import json
import os
import sys
from pycg.pycg import CallGraphGenerator
from pycg import formats

class StaticAgent:
    def __init__(self, target_file, project_root):
        """
        初始化静态侦察兵
        :param target_file: 目标分析文件 (绝对路径)
        :param project_root: 项目根目录 (绝对路径)
        """
        self.target_file = target_file
        self.project_root = project_root
        
        # 读取源代码备用
        with open(self.target_file, 'r', encoding='utf-8') as f:
            self.source_code = f.read()

    def build_graph(self):
        """
        任务1: 构建全量静态依赖图 (Call Graph + Symbols)
        """
        print(f"🕵️‍♂️ [Static] 正在构建依赖图谱...")
        
        # 1. 使用 PyCG 生成调用图
        cg_gen = CallGraphGenerator([self.target_file], self.project_root, -1, "call-graph")
        cg_gen.analyze()
        call_graph = formats.Simple(cg_gen).generate()
        
        # 2. 使用 AST 提取 Import 和 符号使用情况 (复用之前的逻辑)
        scanner = DependencyScanner()
        scanner.visit(ast.parse(self.source_code))
        
        symbol_deps = {k: list(v) for k, v in scanner.func_import_map.items()}
        
        return {
            "call_graph": call_graph,
            "symbol_deps": symbol_deps,
            "imports_info": scanner.imports
        }

    def extract_branches(self):
        """
        任务2 (SOTA核心): 提取所有 If 分支条件，作为 Hacker Agent 的靶子
        """
        print(f"🕵️‍♂️ [Static] 正在扫描分支关卡...")
        extractor = BranchExtractor(self.source_code)
        extractor.visit(ast.parse(self.source_code))
        return extractor.branches

# --- 辅助类: 依赖扫描器 (复用之前的逻辑) ---
class DependencyScanner(ast.NodeVisitor):
    def __init__(self):
        self.func_import_map = {}
        self.current_scope = "global"
        self.imports = {}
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
        self.scope_stack.append(self.current_scope)
        self.current_scope = node.name
        self.func_import_map[self.current_scope] = set()
        self.generic_visit(node)
        self.current_scope = self.scope_stack.pop()

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and self.current_scope != "global":
            self.func_import_map[self.current_scope].add(node.id)
        self.generic_visit(node)
        
    def visit_Attribute(self, node):
        root = self._get_root_name(node)
        if root and self.current_scope != "global":
            self.func_import_map[self.current_scope].add(root)
        self.generic_visit(node)

    def _get_root_name(self, node):
        if isinstance(node, ast.Name): return node.id
        elif isinstance(node, ast.Attribute): return self._get_root_name(node.value)
        return None

# --- 辅助类: 分支提取器 (新功能) ---
class BranchExtractor(ast.NodeVisitor):
    def __init__(self, source):
        self.source_lines = source.splitlines()
        self.branches = []

    def visit_If(self, node):
        # 提取 If 语句的条件部分源代码
        # node.test 是 if (test): 中的 test 节点
        # 我们尝试获取它的行号和源码片段
        start_line = node.lineno
        end_line = node.end_lineno
        
        # 简单的源码提取：提取该行去除缩进后的内容
        # 注意：这只是一个近似值，更精确的提取需要 ast.get_source_segment (Python 3.8+)
        condition_text = self.source_lines[start_line - 1].strip()
        
        # 清理掉 "if " 前缀和结尾的 ":"
        if condition_text.startswith("if "):
            condition_text = condition_text[3:]
        if condition_text.endswith(":"):
            condition_text = condition_text[:-1]
            
        self.branches.append({
            "lineno": start_line,
            "condition_text": condition_text.strip(),
            "raw_ast": ast.dump(node.test) # 保留 AST 结构供调试
        })
        
        self.generic_visit(node)