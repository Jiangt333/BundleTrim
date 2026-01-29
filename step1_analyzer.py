import os
import sys
import subprocess
import json
import networkx as nx

class IDS_Architect:
    def __init__(self, target_lib):
        self.lib_path = os.path.abspath(target_lib)
        self.perf_graph = nx.DiGraph()

    def get_performance_trace(self, handler_code):
        """
        利用环境变量捕捉冷启动耗时
        """
        env = os.environ.copy()
        env["PYTHONPROFILEIMPORTTIME"] = "1"
        # 确保加载本地 vendor 库
        sys.path.insert(0, os.path.dirname(self.lib_path))
        
        # 模拟冷启动运行
        cmd = [sys.executable, "-c", handler_code]
        process = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, env=env)
        _, stderr = process.communicate()
        
        return stderr

    def parse_and_rank(self, stderr_log):
        """
        解析日志，自动找出耗时严重的 Top-K 模块（无需用户手动指定）
        """
        imports = []
        for line in stderr_log.splitlines():
            if "import time:" in line:
                # 提取模块名和累积耗时 (cumulative time)
                parts = line.split('|')
                if len(parts) >= 3:
                    try:
                        cum_time = int(parts[1].strip())
                        mod_name = parts[2].strip()
                        imports.append({"module": mod_name, "time": cum_time})
                    except: continue
        
        # 按耗时降序排列，自动产生瘦身候选池
        return sorted(imports, key=lambda x: x['time'], reverse=True)

# --- 模拟运行 ---
if __name__ == "__main__":
    # 模拟用户的 Serverless 函数内容
    user_function = "import numpy as np; print(np.array([1, 2]))"
    
    architect = IDS_Architect("./vendor_numpy")
    log_data = architect.get_performance_trace(user_function)
    candidates = architect.parse_and_rank(log_data)
    
    print("--- Strategy Agent: 自动识别的高价值优化目标 ---")
    for item in candidates[:5]: # Agent 自动分析前几个
        print(f"模块: {item['module']:<20} | 耗时权重: {item['time']} μs")