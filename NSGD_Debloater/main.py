import os
import sys
import shutil

from agents.static_analyzer import DependencyOracle
from agents.test_generator import TestGenerator
from agents.trace_runner import TraceAgent
from agents.surgeon import Surgeon

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BUSINESS_CODE = os.path.join(PROJECT_ROOT, "business_code/main_handler.py")
LIBS_SOURCE = os.path.join(PROJECT_ROOT, "libs_original")
LIBS_DIR = os.path.join(PROJECT_ROOT, "libs")
TEST_CASE_DIR = os.path.join(PROJECT_ROOT, "test_cases")
LOG_FILE = os.path.join(PROJECT_ROOT, "nsgd_execution_log.txt")

class Tee(object):
    def __init__(self, name, mode):
        self.file = open(name, mode, encoding='utf-8')
        self.stdout = sys.stdout
        sys.stdout = self
    def __del__(self):
        sys.stdout = self.stdout
        self.file.close()
    def write(self, data):
        self.file.write(data)
        self.stdout.write(data)
    def flush(self):
        self.file.flush()
        self.stdout.flush()

def reset_workspace():
    print("\n♻️ [Reset] 重置环境...")
    if not os.path.exists(LIBS_SOURCE):
        print(f"❌ 请先创建 {LIBS_SOURCE}")
        sys.exit(1)
    if os.path.exists(LIBS_DIR):
        try: shutil.rmtree(LIBS_DIR)
        except: pass
    shutil.copytree(LIBS_SOURCE, LIBS_DIR)

def run_pipeline_once(iteration_id):
    print(f"\n🔄 [Iteration {iteration_id}] --- 启动分析 ---")
    
    oracle = DependencyOracle(LIBS_DIR)
    dead_symbols_map = oracle.build_kill_list() # 注意：这里返回的是 dead_symbols
    
    tracer = TraceAgent(LIBS_DIR)
    hit_map = tracer.run_tests(BUSINESS_CODE, TEST_CASE_DIR)
    
    surgeon = Surgeon(hit_map, dead_symbols_map)
    count_edited = 0
    
    for root, _, files in os.walk(LIBS_DIR):
        for file in files:
            if not file.endswith(".py"): continue
            path = os.path.join(root, file)
            
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                old = f.read()
            new = surgeon.perform_surgery(path)
            
            if new != old:
                with open(path, "w", encoding="utf-8") as f: f.write(new)
                count_edited += 1
                
    return count_edited

def cleanup_empty_files():
    print("\n🧹 [Cleanup] ...")
    removed = 0
    for root, dirs, files in os.walk(LIBS_DIR, topdown=False):
        for file in files:
            path = os.path.join(root, file)
            if os.path.getsize(path) < 10 and "__init__" not in file:
                os.remove(path); removed += 1
        for dir in dirs:
            try: os.rmdir(os.path.join(root, dir))
            except: pass
    print(f"   Deleted {removed} files.")

def main():
    print("🚀 NSGD v2.3 (Syntax Fix + Assign Pruning)")
    reset_workspace()
    if LIBS_DIR not in sys.path: sys.path.insert(0, LIBS_DIR)
    
    gen = TestGenerator(BUSINESS_CODE)
    gen.analyze_and_generate()
    
    i = 1
    while i <= 6:
        changes = run_pipeline_once(i)
        if changes == 0: break
        print(f"📉 Round {i}: {changes} files changed.")
        i += 1
    cleanup_empty_files()
    print(f"\n✅ Done. Log: {LOG_FILE}")

if __name__ == "__main__":
    sys.stdout = Tee(LOG_FILE, "w")
    try: main()
    except KeyboardInterrupt: sys.exit(0)