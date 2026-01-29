import os
import json
import sys
from collections import defaultdict
from pycg.pycg import CallGraphGenerator
from pycg import utils

class FinalDependencyArchitect:
    def __init__(self, root_dir, entry_points):
        self.root_dir = os.path.abspath(root_dir)
        self.entry_points = [os.path.abspath(ep) for ep in entry_points]
        self.cg_data = {}

    def analyze(self):
        print(f"[*] 正在分析项目根目录: {self.root_dir}")
        
        # 核心参数配置：
        # max_iter=-1: 强制 PyCG 追踪所有指针流向，直到识别出 np.zeros_like 的最终去向
        # operation: 必须指定为 callgraph 常量
        operation = utils.constants.CALL_GRAPH_OP 
        
        print("[*] 正在初始化 PyCG 生成器...")
        cg_gen = CallGraphGenerator(
            entry_points=self.entry_points,
            package=self.root_dir,
            max_iter=-1,
            operation=operation
        )
        
        print("[*] 正在执行多轮静态分析（解析 NumPy 及其属性依赖）...")
        cg_gen.analyze()
        
        # 获取生成的调用图原始字典
        raw_cg = cg_gen.output()
        self.cg_data = self._post_process(raw_cg)
        return self.cg_data

    def _post_process(self, raw_data):
        """
        将 PyCG 的原始格式转换为 scannable 的节点和边，
        方便后续 Agent 进行“可达性裁剪”。
        """
        nodes = []
        edges = []
        all_symbols = set(raw_data.keys())
        for targets in raw_data.values():
            all_symbols.update(targets)

        # 这里的 ID 将会呈现如 'numpy.core.numeric.zeros_like'
        for sym in all_symbols:
            nodes.append({"id": sym})

        for source, targets in raw_data.items():
            for target in targets:
                edges.append({
                    "source": source, 
                    "target": target
                })
        
        return {"nodes": nodes, "edges": edges}

    def export(self, filename="pycg_dependency_graph.json"):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.cg_data, f, indent=4)
        print(f"\n[+] 成功！属性级调用图已保存至: {os.path.abspath(filename)}")

if __name__ == "__main__":
    # 路径配置
    ROOT = "/home/jiangt/Agent-FaaS/test/app3"
    # 请根据你实际的文件名确认 (lambda.py)
    ENTRY_FILE = os.path.join(ROOT, "lambda.py")
    
    # 注入 PYTHONPATH，确保 PyCG 能找到包内部的定义
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
        
    if not os.path.exists(ENTRY_FILE):
        print(f"[!] 错误：入口文件 {ENTRY_FILE} 不存在")
    else:
        architect = FinalDependencyArchitect(ROOT, [ENTRY_FILE])
        architect.analyze()
        architect.export()