import sys
import os
import json
import importlib
import inspect

# 模拟 AWS Lambda 的 context 对象
class MockContext:
    def __init__(self):
        self.function_name = "test_function"
        self.memory_limit_in_mb = 128

def trace_execution(static_map_file, lambda_file_dir):
    # 1. 读取静态分析结果
    with open(static_map_file, 'r') as f:
        static_data = json.load(f)
    
    # 2. 找到入口函数
    target_entry = "lambda.handler" 
    if target_entry not in static_data:
        print(f"错误：静态图中未找到入口 {target_entry}")
        return

    module_name, func_name = target_entry.split('.')
    
    # 3. 设置路径，确保能 import 到 lambda.py
    if lambda_file_dir not in sys.path:
        sys.path.insert(0, lambda_file_dir)

    print(f"[*] 准备动态追踪: {module_name}.{func_name} ...")

    # 4. [核心] 在导入前记录已有的 modules
    initial_modules = set(sys.modules.keys())

    # 5. 动态导入并执行
    try:
        # 相当于在代码里写 import lambda。此时 Python 会把 lambda.py 里的顶层代码全部跑一遍（import 语句、全局变量）。
        mod = importlib.import_module(module_name)
        handler = getattr(mod, func_name)
        
        # 执行函数 (模拟一次冷启动+调用)
        # 注意：这里需要根据业务传入 dummy event
        handler({}, MockContext()) 
        
    except Exception as e:
        print(f"[!] 执行出错 (但这可能不影响依赖捕获): {e}")

    # 6. [核心] 计算新增的 modules
    final_modules = set(sys.modules.keys())
    loaded_modules = final_modules - initial_modules
    
    # 7. 将 module 转换为物理文件路径
    touched_files = set()
    for m_name in final_modules: # 注意：我们要看最终状态下所有的包
        # 过滤掉 Python 系统库，只看 workspace 和 site-packages
        module = sys.modules[m_name]
        if not hasattr(module, '__file__') or module.__file__ is None:
            continue
            
        file_path = os.path.abspath(module.__file__)
        
        # 简单过滤：只保留当前目录下的文件（业务代码 + venv/site-packages）
        # 如果你的 numpy 在 venv 里，这里需要调整过滤逻辑，或者不过滤
        if lambda_file_dir in file_path or "site-packages" in file_path:
            touched_files.add(file_path)

    return touched_files

def export_file_list(files, output_file):
    with open(output_file, 'w') as f:
        for path in sorted(list(files)):
            f.write(f"{path}\n")
    print(f"[+] 动态追踪完成！共捕获 {len(files)} 个必要文件。")
    print(f"[+] 结果保存至: {output_file}")

if __name__ == "__main__":
    # 配置
    STATIC_JSON = "final_adjacency_map.json"
    PROJECT_ROOT = "/home/jiangt/Agent-FaaS/test/app3"
    OUTPUT_LIST = "dynamic_file_list.txt"
    
    touched = trace_execution(STATIC_JSON, PROJECT_ROOT)
    if touched:
        export_file_list(touched, OUTPUT_LIST)