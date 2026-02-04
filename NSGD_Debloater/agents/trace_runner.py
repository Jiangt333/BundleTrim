import coverage
import os
import sys
import json
import importlib.util

class TraceAgent:
    def __init__(self, lib_root):
        self.lib_root = os.path.abspath(lib_root)

    def run_tests(self, handler_path, test_case_dir):
        print(f"🕵️ [Trace] 启动动态追踪...")
        
        # 1. 临时移除当前工作目录，防止 python 优先加载当前目录的 numpy 源码
        # 2. 将 libs 目录置顶
        if self.lib_root not in sys.path:
            sys.path.insert(0, self.lib_root)
        
        # 切换 CWD 到业务代码目录
        handler_dir = os.path.dirname(os.path.abspath(handler_path))
        old_cwd = os.getcwd()
        os.chdir(handler_dir)

        cov = coverage.Coverage(source=[self.lib_root], branch=False)
        cov.start()

        try:
            # 动态加载 handler
            module_name = os.path.basename(handler_path).replace(".py", "")
            spec = importlib.util.spec_from_file_location(module_name, os.path.basename(handler_path))
            mod = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = mod
            spec.loader.exec_module(mod)

            # 运行所有测试用例
            for f in os.listdir(test_case_dir):
                if f.endswith(".json"):
                    with open(os.path.join(test_case_dir, f)) as jf:
                        case = json.load(jf)
                        try:
                            mod.handler(case.get('event'), case.get('context'))
                        except Exception: 
                            pass
        except Exception as e:
            print(f"⚠️ Trace 运行警告: {e}")
        finally:
            cov.stop()
            os.chdir(old_cwd) # 恢复现场

        data = cov.get_data()
        hit_map = {}
        for filepath in data.measured_files():
            if filepath.startswith(self.lib_root):
                hit_map[filepath] = set(data.lines(filepath))
        
        print(f"🕵️ [Trace] 追踪完成，激活文件数: {len(hit_map)}")
        return hit_map