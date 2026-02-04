import os
import json
from agents.static_agent import StaticAgent

# --- 核心修改：锁定项目根目录 ---
# 获取当前脚本 main_step1.py 所在的绝对路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 强制指定文件路径
TARGET_FILE = os.path.join(BASE_DIR, "app/lambda.py")
PROJECT_ROOT = os.path.join(BASE_DIR, "app")
OUTPUT_JSON = os.path.join(BASE_DIR, "knowledge_base.json") # <--- 关键修改

def test_step1():
    print("=== 第一步：启动侦察兵 (Static Agent) ===")
    
    if not os.path.exists(TARGET_FILE):
        print(f"❌ 错误: 找不到文件 {TARGET_FILE}")
        return

    agent = StaticAgent(TARGET_FILE, PROJECT_ROOT)
    
    # 构建图谱
    graph = agent.build_graph()
    print(f"✅ 依赖图构建完成!")
    
    # 提取分支
    branches = agent.extract_branches()
    print(f"✅ 分支提取完成! 共发现 {len(branches)} 个关卡")

    # --- 关键修改：写入到绝对路径 ---
    with open(OUTPUT_JSON, "w", encoding='utf-8') as f:
        json.dump({
            "graph": graph,
            "branches": branches
        }, f, indent=4, ensure_ascii=False)
        
    print(f"\n[+] 侦察结果已保存至: {OUTPUT_JSON}")

if __name__ == "__main__":
    test_step1()