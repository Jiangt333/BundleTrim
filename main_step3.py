import os
import json
import sys
import inspect
from agents.dynamic_agent import DynamicAgent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_FILE = os.path.join(BASE_DIR, "app/lambda.py")
ATTACK_PAYLOADS = os.path.join(BASE_DIR, "attack_payloads.json")
OUTPUT_COVERAGE = os.path.join(BASE_DIR, "final_coverage.json")

def test_step3():
    print("=== 第三步：启动观察员 (库内透视模式) ===")
    
    if not os.path.exists(ATTACK_PAYLOADS):
        print("❌ 请先运行 Step 2 生成测试用例")
        return
        
    with open(ATTACK_PAYLOADS, 'r') as f: attacks = json.load(f)

    # 确保 app 目录在 path 中
    app_dir = os.path.join(BASE_DIR, "app")
    if app_dir not in sys.path:
        sys.path.insert(0, app_dir)

    observer = DynamicAgent(TARGET_FILE)
    
    # 1. 运行基准 (Empty)
    observer.run_with_event("lambda.handler", {})
    
    # 2. 运行所有攻击 Payloads
    print(f"🔥 正在执行 {len(attacks)} 组攻击测试...")
    for attack in attacks:
        # print(f"   注入: {attack['condition']}")
        observer.run_with_event("lambda.handler", attack['payload'])

    # 3. 数据序列化准备
    # 将 set 转换为 list
    serializable_file_coverage = {
        k: list(v) for k, v in observer.file_coverage.items()
    }
    
    # 过滤掉 Python 系统库 (只关注 site-packages 和 业务代码)
    # 这能减小 output 大小，且我们通常不裁剪 python 标准库 (os, sys 等)
    filtered_loaded_files = []
    for fpath in observer.loaded_files_snapshot:
        if "site-packages" in fpath or app_dir in fpath:
            filtered_loaded_files.append(fpath)
    
    result = {
        "executed_funcs": list(observer.executed_funcs),
        "file_coverage": serializable_file_coverage,
        "loaded_files": filtered_loaded_files,
        # 记录此时 sys.path，以便 Surgeon 能正确找到库
        "sys_path": sys.path 
    }
    
    with open(OUTPUT_COVERAGE, "w") as f:
        json.dump(result, f, indent=4)
        
    print(f"✅ 覆盖率数据已保存。捕获了 {len(filtered_loaded_files)} 个关键文件。")
    print(f"   (已自动过滤标准库，聚焦第三方库瘦身)")

if __name__ == "__main__":
    test_step3()