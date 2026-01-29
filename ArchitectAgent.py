import ast
import os
import json
import networkx as nx
from networkx.readwrite import json_graph

class ArchitectAgent:
    def __init__(self, project_root):
        # 确保路径是绝对路径
        self.root = os.path.abspath(project_root)
        self.graph = nx.DiGraph()

    def _get_mod_from_path(self, target_path):
        """将物理路径转化为模块标识符"""
        # 显式使用 os.path.relpath 确保调用路径正确
        try:
            rel = os.path.pathsep.join(os.path.split(os.path.relpath(target_path, self.root)))
            # 处理 Windows 和 Linux 的路径分隔符差异
            rel = os.path.relpath(target_path, self.root)
            if rel == ".": return "root"
            # 移除 .py 后缀并将路径分隔符替换为点
            mod_name = rel.replace(os.sep, '.').replace('.py', '').strip('.')
            return mod_name
        except Exception as e:
            return target_path

    def build_total_graph(self):
        print(f"[*] 正在扫描工程全量目录: {self.root}")
        
        all_files = []
        for root, _, files in os.walk(self.root):
            for file in files:
                if file.endswith('.py'):
                    all_files.append(os.path.join(root, file))

        for file_path in all_files:
            current_mod = self._get_mod_from_path(file_path)
            # 添加节点：记录物理路径，方便后续 Transformer Agent 定位文件
            self.graph.add_node(current_mod, path=file_path)
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    node_tree = ast.parse(f.read())
                
                for node in ast.walk(node_tree):
                    target = None
                    if isinstance(node, ast.ImportFrom) and node.module:
                        target = node.module
                    elif isinstance(node, ast.Import):
                        for n in node.names:
                            target = n.name
                    
                    if target:
                        # 建立依赖边
                        self.graph.add_edge(current_mod, target, label='dependency')
            except Exception as e:
                # 打印错误方便调试，比如语法错误等
                print(f"[!] 解析失败 {file_path}: {e}")

    def export(self):
        # 转换格式为前端或 Agent 可读的 JSON
        data = json_graph.node_link_data(self.graph)
        output_path = os.path.join(self.root, "full_project_graph.json")
        with open(output_path, "w") as f:
            json.dump(data, f, indent=4)
        print(f"[+] 导出成功！节点数: {self.graph.number_of_nodes()}")
        print(f"[+] 文件位置: {output_path}")

if __name__ == "__main__":
    # 使用绝对路径确保不会出错
    # 你可以修改这里的路径为你的测试目录
    project_dir = "/home/jiangt/Agent-FaaS/test/app3"
    
    if not os.path.exists(project_dir):
        print(f"错误：目录 {project_dir} 不存在")
    else:
        agent = ArchitectAgent(project_dir)
        agent.build_total_graph()
        agent.export()