import json
import os
import sys
from collections import defaultdict, deque

class DependencyGraph:
    def __init__(self, json_data):
        self.nodes = set()
        self.outgoing = defaultdict(set) # 邻接表核心数据
        self._build(json_data)

    def _build(self, data):
        for node in data.get("nodes", []):
            self.nodes.add(node["id"])
            
        for edge in data.get("edges", []):
            src = edge["source"]
            dst = edge["target"]
            self.nodes.add(src)
            self.nodes.add(dst)
            self.outgoing[src].add(dst)

    def get_all_reachable_nodes(self, start_nodes):
        """BFS 计算所有存活节点"""
        reachable = set()
        queue = deque(start_nodes)
        
        while queue:
            current = queue.popleft()
            if current in reachable:
                continue
            reachable.add(current)
            
            # 只有活着的节点才有资格去寻找下一级
            if current in self.outgoing:
                for neighbor in self.outgoing[current]:
                    if neighbor not in reachable:
                        queue.append(neighbor)
        return reachable

    def export_adjacency_json(self, alive_nodes, filename):
        """
        [核心修改]
        导出为邻接表格式 (Adjacency Map)。
        Key = 源节点, Value = 目标节点列表
        """
        adjacency_map = {}
        
        # 排序是为了输出美观，逻辑上不需要
        sorted_alive = sorted(list(alive_nodes))

        for node in sorted_alive:
            # 1. 获取该节点的所有原始依赖
            raw_deps = self.outgoing.get(node, set())
            
            # 2. [关键] 过滤：只保留那些“也活着”的依赖
            # 如果 node 依赖了一个死节点，那个死节点不应该出现在列表里
            valid_deps = [d for d in raw_deps if d in alive_nodes]
            
            # 3. 只有当节点有依赖，或者它是入口点时，才写入字典
            # (通常我们也希望保留叶子节点，指向空列表，方便查询)
            adjacency_map[node] = sorted(valid_deps)

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(adjacency_map, f, indent=4, ensure_ascii=False)
        
        print(f"[+] 瘦身后的邻接表已生成: {os.path.abspath(filename)}")
        return adjacency_map

# --- 主运行逻辑 ---
if __name__ == "__main__":
    INPUT_FILE = "/home/jiangt/Agent-FaaS/test/app3/lambda_dependencies_scoped.json"
    OUTPUT_FILE = "final_adjacency_map.json"
    
    if not os.path.exists(INPUT_FILE):
        print(f"错误：找不到 {INPUT_FILE}")
        sys.exit(1)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        graph_data = json.load(f)

    graph = DependencyGraph(graph_data)

    # 1. 设置真实入口
    entry_points = ["lambda", "lambda.handler"]
    print(f"[*] 分析入口: {entry_points}")

    # 2. 计算存活节点
    alive_nodes = graph.get_all_reachable_nodes(entry_points)
    print(f"[*] 瘦身保留节点数: {len(alive_nodes)}")

    # 3. 导出为邻接表
    graph.export_adjacency_json(alive_nodes, OUTPUT_FILE)