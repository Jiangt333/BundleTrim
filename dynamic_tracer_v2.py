import sys
import os
import json
import importlib

class FineGrainedTracer:
    def __init__(self, target_file_name):
        # 只追踪目标文件（业务代码），忽略库文件的内部细节
        self.target_file = os.path.basename(target_file_name)
        self.executed_funcs = set() # 格式: func_name (简名)
        self.executed_lines = set() # 格式: lineno

    def trace_calls(self, frame, event, arg):
        # 1. 获取当前执行的文件信息
        code = frame.f_code
        filename = os.path.basename(code.co_filename)
        
        # 只关心我们的业务代码 lambda.py
        if filename != self.target_file:
            return self.trace_calls

        # --- 记录行级覆盖 (Line Coverage) ---
        if event == 'line':
            self.executed_lines.add(frame.f_lineno)
            return self.trace_calls

        # --- 记录函数调用 (Function Call) ---
        if event == 'call':
            func_name = code.co_name
            self.executed_funcs.add(func_name)
            return self.trace_calls

        return self.trace_calls

def run_trace(entry_point, project_root, target_file):
    # 1. 路径设置
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # 解析入口: lambda.handler -> 模块名 lambda, 函数名 handler
    module_str, func_str = entry_point.split('.')
    
    print(f"[*] 准备动态追踪: {module_str}.{func_str}")
    
    # 初始化追踪器
    tracer = FineGrainedTracer(target_file)
    
    # 2. 启动追踪 (sys.settrace 是 Python 提供的标准 hook)
    sys.settrace(tracer.trace_calls)
    
    try:
        # 动态加载模块
        # 注意：import 这一步本身就会触发很多顶层代码的执行，这都会被 Tracer 记录下来！
        mod = importlib.import_module(module_str)
        handler = getattr(mod, func_str)
        
        # 【关键】这里模拟真实的 Event
        # 为了获得最大的代码覆盖率，你应该尽可能提供真实的、覆盖不同分支的 Event
        # 这里演示用空 Event
        fake_event = {} 
        fake_context = {} 
        
        print("[*] 正在执行业务逻辑...")
        handler(fake_event, fake_context)
        print("[+] 函数执行成功")
        
    except Exception as e:
        print(f"[!] 执行报错: {e}")
        # 即使报错，已执行的代码路径也是有价值的
    finally:
        # 关闭追踪
        sys.settrace(None)
        
    return tracer

if __name__ == "__main__":
    # 配置
    PROJECT_ROOT = "/home/jiangt/Agent-FaaS/test/app3" 
    TARGET_FILE = "lambda.py" # 只要文件名
    ENTRY_POINT = "lambda.handler"
    OUTPUT_FILE = "dynamic_trace_result.json"
    
    # 运行
    tracer = run_trace(ENTRY_POINT, PROJECT_ROOT, TARGET_FILE)
    
    # 格式化输出
    result = {
        "meta": {
            "entry_point": ENTRY_POINT
        },
        "executed_funcs": list(tracer.executed_funcs),
        "executed_lines": list(sorted(tracer.executed_lines))
    }
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=4, ensure_ascii=False)
        
    print(f"[+] 动态追踪完成: {OUTPUT_FILE}")
    print(f"    - 捕获函数: {result['executed_funcs']}")
    print(f"    - 捕获行数: {len(result['executed_lines'])} 行")