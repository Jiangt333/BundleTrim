import os
import json
from agents.hacker_agent import HackerAgent

# --- 核心修改：锁定项目根目录 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TARGET_FILE = os.path.join(BASE_DIR, "app/lambda.py")
KNOWLEDGE_BASE = os.path.join(BASE_DIR, "knowledge_base.json") # <--- 确保读这里
OUTPUT_FILE = os.path.join(BASE_DIR, "attack_payloads.json")

# 【请填入你的 API KEY】
MY_API_KEY = "sk-zTxMai4wBDfLQ4nvKPAs6CsYskYlNPTnJPErvjoWzAjhlAQ3" 
MY_BASE_URL = "https://tb.api.mkeai.com/v1" 

def test_step2():
    print("=== 第二步：启动黑客 (Hacker Agent) ===")
    
    # 检查 Key
    if "sk-" not in MY_API_KEY:
        print("❌ 错误：请在 main_step2.py 中填入正确的 API Key！")
        return

    # 1. 检查知识库文件是否存在
    if not os.path.exists(KNOWLEDGE_BASE):
        print(f"❌ 错误：找不到文件 {KNOWLEDGE_BASE}")
        print("   -> 请重新运行 main_step1.py")
        return
        
    with open(KNOWLEDGE_BASE, 'r') as f:
        kb = json.load(f)
    
    branches = kb.get('branches', [])
    if not branches:
        print("⚠️ 没有发现分支，无事可做。")
        return

    # 2. 读取源码
    with open(TARGET_FILE, 'r') as f:
        source_code = f.read()

    # 3. 初始化黑客
    hacker = HackerAgent(api_key=MY_API_KEY, base_url=MY_BASE_URL)
    
    generated_payloads = []

    print(f"🎯 准备攻破 {len(branches)} 个关卡...\n")
    
    for branch in branches:
        lineno = branch['lineno']
        condition = branch['condition_text']
        
        # 跳过系统分支
        if "__name__" in condition:
            continue
            
        print(f"👉 目标 [Line {lineno}]: {condition}")
        
        payload = hacker.generate_payload(source_code, condition)
        
        if payload:
            generated_payloads.append({
                "target_line": lineno,
                "condition": condition,
                "payload": payload
            })
    
    # 4. 保存结果 (绝对路径)
    with open(OUTPUT_FILE, "w", encoding='utf-8') as f:
        json.dump(generated_payloads, f, indent=4, ensure_ascii=False)
    
    print(f"\n✅ 攻击完成！已保存至 {OUTPUT_FILE}")

if __name__ == "__main__":
    test_step2()