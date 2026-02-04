import sys
import os
import json
import importlib

# 模拟 AWS Lambda Context
class MockContext:
    def __init__(self):
        self.function_name = "test_function"
        self.memory_limit_in_mb = 128

def trace_execution(entry_point, target_dir):
    # 1. 路径设置：确保优先加载 target_dir 下的包
    if target_dir not in sys.path:
        sys.path.insert(0, target_dir)
    
    print(f"[*] 追踪目标目录: {target_dir}")
    
    module_name, func_name = entry_point.split('.')
    print(f"[*] 准备加载模块: {module_name}")

    # 2. 记录初始模块
    initial_modules = set(sys.modules.keys())

    try:
        # 3. 动态加载并执行
        mod = importlib.import_module(module_name)
        handler = getattr(mod, func_name)
        
        print("[*] 执行 Handler...")
        # 传入空字典作为 event，如果有特定依赖路径，需传入真实 event json
        handler({}, MockContext())
        
    except Exception as e:
        print(f"[!] 执行期间报错: {e}")
        # 即使报错，已加载的模块依然有效，继续分析

    # 4. 分析加载的文件
    final_modules = set(sys.modules.keys())
    touched_files = set()
    
    for m_name in final_modules:
        module = sys.modules.get(m_name)
        # 只关心有文件路径的模块
        if hasattr(module, '__file__') and module.__file__:
            file_path = os.path.abspath(module.__file__)
            
            # 过滤：只保留目标目录下的文件
            if target_dir in file_path:
                touched_files.add(file_path)

    return touched_files

def export_list(files, output_file):
    with open(output_file, 'w') as f:
        for path in sorted(list(files)):
            f.write(f"{path}\n")
    print(f"[+] 白名单已生成，共 {len(files)} 个文件: {output_file}")

if __name__ == "__main__":
    # 配置区
    TARGET_DIR = "/home/jiangt/Agent-FaaS/test/app3"  
    ENTRY_POINT = "lambda.handler"
    OUTPUT_FILE = "dynamic_file_list.txt"

    if not os.path.exists(TARGET_DIR):
        print(f"错误: 目录不存在 {TARGET_DIR}")
        sys.exit(1)

    touched = trace_execution(ENTRY_POINT, TARGET_DIR)
    if touched:
        export_list(touched, OUTPUT_FILE)
    else:
        print("[!] 未捕获到任何依赖文件，请检查代码是否执行。")