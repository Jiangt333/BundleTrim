import os
import sys
import shutil
import ast

from agents.static_analyzer import DependencyOracle
from agents.test_generator import TestGenerator
from agents.trace_runner import TraceAgent
from agents.surgeon import Surgeon

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BUSINESS_CODE = os.path.join(PROJECT_ROOT, "business_code/main_handler.py")
LIBS_SOURCE = os.path.join(PROJECT_ROOT, "libs_original")
LIBS_DIR = os.path.join(PROJECT_ROOT, "libs")
TEST_CASE_DIR = os.path.join(PROJECT_ROOT, "test_cases")

def reset_workspace():
    print("\n♻️ [Reset] 重置运行环境...")
    if not os.path.exists(LIBS_SOURCE):
        print(f"❌ 错误: {LIBS_SOURCE} 不存在")
        sys.exit(1)
    if os.path.exists(LIBS_DIR):
        try: shutil.rmtree(LIBS_DIR)
        except: pass
    shutil.copytree(LIBS_SOURCE, LIBS_DIR)

def run_pipeline_once(iteration_id):
    print(f"\n🔄 [Iteration {iteration_id}] --- 启动混合切片引擎 ---")
    
    # 1. 静态依赖分析 (找出没用的 Import 和 赋值)
    print("   [1/3] 静态依赖图构建...")
    oracle = DependencyOracle(LIBS_DIR)
    
    # 2. 动态覆盖率 (找出没跑的代码)
    print("   [2/3] 动态覆盖率追踪...")
    tracer = TraceAgent(LIBS_DIR)
    hit_map = tracer.run_tests(BUSINESS_CODE, TEST_CASE_DIR)
    
    # 3. 混合手术 (AST + Dependency DD)
    print("   [3/3] 执行结构化剪枝...")
    surgeon = Surgeon()
    count_edited = 0
    
    for root, _, files in os.walk(LIBS_DIR):
        for file in files:
            if not file.endswith(".py"): continue
            path = os.path.join(root, file)
            
            # 获取该文件的分析结果
            dead_imports, dead_assigns = oracle.analyze(path)
            active_lines = hit_map.get(path, set())
            
            # 手术
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                old_code = f.read()
            
            new_code = surgeon.perform_surgery(path, active_lines, dead_imports, dead_assigns)
            
            if new_code != old_code:
                with open(path, "w", encoding="utf-8") as f: f.write(new_code)
                count_edited += 1
                
    return count_edited

def cleanup_empty_files():
    print("\n🧹 [Cleanup] 清理空文件...")
    removed = 0
    for root, dirs, files in os.walk(LIBS_DIR, topdown=False):
        for file in files:
            path = os.path.join(root, file)
            # 文件极小且不含init逻辑
            if os.path.getsize(path) < 10 and "__init__" not in file:
                os.remove(path); removed += 1
        for dir in dirs:
            try: os.rmdir(os.path.join(root, dir))
            except: pass
    print(f"   已物理删除 {removed} 个文件。")

def main():
    print("🚀 NSGD v4.0 (Dependency-Guided Slicing - Better than L-TRIM)")
    print("=============================================================")
    
    reset_workspace()
    if LIBS_DIR not in sys.path: sys.path.insert(0, LIBS_DIR)
    
    gen = TestGenerator(BUSINESS_CODE)
    gen.analyze_and_generate()
    
    i = 1
    while i <= 6:
        changes = run_pipeline_once(i)
        if changes == 0:
            print("\n✨ 收敛达成！")
            break
        print(f"📉 第 {i} 轮: {changes} 个文件已瘦身。")
        i += 1
        
    cleanup_empty_files()
    print("\n✅ 任务完成。请检查 libs/ 目录。")

if __name__ == "__main__":
    main()