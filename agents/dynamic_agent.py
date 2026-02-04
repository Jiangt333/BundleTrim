import sys
import os
import importlib
import json
import inspect

class DynamicAgent:
    def __init__(self, target_file_name):
        # target_file_name: 业务入口文件名 (如 lambda.py)，用于区分业务代码和库代码
        self.target_file_name = os.path.basename(target_file_name)
        
        # 1. 文件级覆盖率: { "/site-packages/numpy/core.py": {1, 2, 5...} }
        self.file_coverage = {} 
        # 2. 已加载文件快照: 记录哪些库文件被 import 了 (用于删僵尸文件)
        self.loaded_files_snapshot = set()
        # 3. 活跃全局符号: 用于解析 import *
        self.active_globals = set() 

    def run_with_event(self, entry_point, event_data):
        module_str, func_str = entry_point.split('.')
        print(f"🏃 [Observer] 注入 Payload...")

        def trace_hook(frame, event, arg):
            if event == 'line':
                code = frame.f_code
                # 获取绝对路径，统一标准
                filename = os.path.abspath(code.co_filename)
                lineno = frame.f_lineno
                
                # SOTA关键：无视是否是业务代码，记录所有库文件的执行行号
                if filename not in self.file_coverage:
                    self.file_coverage[filename] = set()
                self.file_coverage[filename].add(lineno)

            elif event == 'return':
                # SOTA关键：在函数返回时，记录当前作用域内活跃的变量名
                # 这有助于推断 import * 到底引入了哪些符号
                if os.path.basename(frame.f_code.co_filename) == self.target_file_name:
                    self.active_globals.update(frame.f_globals.keys())
            
            return trace_hook

        sys.settrace(trace_hook)
        
        try:
            if module_str not in sys.modules:
                importlib.import_module(module_str)
            mod = sys.modules[module_str]
            handler = getattr(mod, func_str)
            handler(event_data, None) 
        except Exception as e:
            pass # 忽略业务报错，只要覆盖率
        finally:
            sys.settrace(None)
            self._snapshot_loaded_modules()
            
        return self.file_coverage

    def _snapshot_loaded_modules(self):
        """快照当前 sys.modules 中所有有文件的模块"""
        for mod in list(sys.modules.values()):
            if hasattr(mod, '__file__') and mod.__file__:
                abs_path = os.path.abspath(mod.__file__)
                if abs_path.endswith('.pyc'): abs_path = abs_path[:-1]
                self.loaded_files_snapshot.add(abs_path)