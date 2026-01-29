import ast
import os
import json
from collections import defaultdict

class GlobalGraphArchitect:
    def __init__(self, root_dir):
        # 确保是绝对路径
        self.root_dir = os.path.abspath(root_dir)
        # 节点池: { "FQN": {node_info} }
        self.nodes = {}
        # 边集: set( (source_fqn, target_fqn) )
        self.edges = set()
        # 导入追踪器: { "module": { "local_name": "full_origin_fqn" } }
        self.import_resolver = defaultdict(dict)

    def _get_mod_name(self, path):
        rel = os.path.relpath(path, self.root_dir)
        if rel == ".": return "root"
        return rel.replace(os.sep, '.').replace('.py', '').strip('.')

    def run(self):
        print(f"[*] 第一阶段：正在扫描所有物理定义...")
        self._phase_1_scan_definitions()
        
        print(f"[*] 第二阶段：正在构建跨文件依赖映射...")
        self._phase_2_build_relations()
        
        return self.export_json()

    def _phase_1_scan_definitions(self):
        """扫描所有函数、类和全局变量，创建唯一节点"""
        for root, _, files in os.walk(self.root_dir):
            for file in files:
                if not file.endswith('.py'): continue
                full_path = os.path.join(root, file)
                mod = self._get_mod_name(full_path)
                
                try:
                    with open(full_path, 'rb') as f:
                        tree = ast.parse(f.read())
                    
                    for node in ast.iter_child_nodes(tree):
                        # 捕获 函数 和 类
                        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                            fqn = f"{mod}.{node.name}"
                            self.nodes[fqn] = {
                                "id": fqn,
                                "type": type(node).__name__,
                                "file": full_path,
                                "range": [node.lineno, node.end_lineno]
                            }
                        # 捕获 全局变量赋值 (例如 __all__ = [])
                        elif isinstance(node, ast.Assign):
                            for target in node.targets:
                                if isinstance(target, ast.Name):
                                    fqn = f"{mod}.{target.id}"
                                    self.nodes[fqn] = {
                                        "id": fqn,
                                        "type": "Variable",
                                        "file": full_path,
                                        "range": [node.lineno, node.end_lineno]
                                    }
                except Exception as e:
                    print(f"[!] 无法解析文件 {full_path}: {e}")

    def _phase_2_build_relations(self):
        """建立符号间的联系 (导入 -> 赋值 -> 引用)"""
        for root, _, files in os.walk(self.root_dir):
            for file in files:
                if not file.endswith('.py'): continue
                full_path = os.path.join(root, file)
                mod = self._get_mod_name(full_path)
                
                try:
                    with open(full_path, 'rb') as f:
                        tree = ast.parse(f.read())
                    
                    # 1. 记录本文件所有的 import 映射
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ImportFrom):
                            base_mod = node.module if node.module else ""
                            for alias in node.names:
                                local_name = alias.asname or alias.name
                                # 尝试拼接 FQN
                                origin_fqn = f"{base_mod}.{alias.name}" if base_mod else alias.name
                                self.import_resolver[mod][local_name] = origin_fqn

                    # 2. 建立逻辑连接 (特别是针对类似 __all__ 的普遍化联系)
                    for node in ast.walk(tree):
                        if isinstance(node, (ast.Assign, ast.AugAssign)):
                            # 确定当前的“源”符号 (如 __all__)
                            targets = node.targets if hasattr(node, 'targets') else [node.target]
                            for t in targets:
                                if isinstance(t, ast.Name):
                                    source_fqn = f"{mod}.{t.id}"
                                    # 查找右侧提到的所有“目标”
                                    for val in ast.walk(node.value):
                                        potential_ref = None
                                        if isinstance(val, ast.Constant) and isinstance(val.value, str):
                                            potential_ref = val.value
                                        elif isinstance(val, ast.Name):
                                            potential_ref = val.id
                                        
                                        if potential_ref:
                                            # 关键缝合：通过 import 映射找到真实的 FQN
                                            target_fqn = self.import_resolver[mod].get(potential_ref, f"{mod}.{potential_ref}")
                                            # 如果目标在节点池中，连一条边
                                            if target_fqn in self.nodes and source_fqn != target_fqn:
                                                self.edges.add((source_fqn, target_fqn))
                except: pass

    def export_json(self):
        output = {
            "nodes": list(self.nodes.values()),
            "edges": [{"source": e[0], "target": e[1]} for e in self.edges]
        }
        filename = "project_dependency_graph.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=4, ensure_ascii=False)
        print(f"\n[+] 成功！")
        print(f"[+] 节点总数: {len(output['nodes'])}")
        print(f"[+] 依赖关系总数: {len(output['edges'])}")
        print(f"[+] 结果已导出至: {os.path.abspath(filename)}")
        return output

# --- 直接运行部分 ---
if __name__ == "__main__":
    # 请在这里修改为你 app3 的真实绝对路径
    TARGET_DIR = "/home/jiangt/Agent-FaaS/test/app3"
    
    if not os.path.exists(TARGET_DIR):
        print(f"错误：找不到目录 {TARGET_DIR}")
    else:
        architect = GlobalGraphArchitect(TARGET_DIR)
        architect.run()