import ast
import os
import json

class GlobalArchitect:
    def __init__(self, root_dir):
        self.root_dir = os.path.abspath(root_dir)
        self.atlas = {}

    def _get_mod_name(self, file_path):
        rel = os.path.relpath(file_path, self.root_dir)
        if rel == ".": return "root"
        return rel.replace(os.sep, '.').replace('.py', '').strip('.')

    def analyze_project(self):
        print(f"[*] 正在构建全量工程地图: {self.root_dir}")
        for root, _, files in os.walk(self.root_dir):
            for file in files:
                if file.endswith('.py'):
                    full_path = os.path.join(root, file)
                    mod_name = self._get_mod_name(full_path)
                    self.atlas[mod_name] = {
                        "path": full_path,
                        "structure": self._analyze_file_content(full_path)
                    }
        return self.atlas

    def _analyze_file_content(self, path):
        """深度解析文件内部属性及其依赖"""
        file_struct = {}
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                tree = ast.parse(f.read())

            for node in ast.iter_child_nodes(tree):
                # 捕获 函数、类
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    name = node.name
                    file_struct[name] = {
                        "type": type(node).__name__,
                        "range": [node.lineno, node.end_lineno],
                        "refs": self._get_refs(node)
                    }
                # 捕获 全局赋值 (如 BASE_VALUE = 100)
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            file_struct[target.id] = {
                                "type": "GlobalAssign",
                                "range": [node.lineno, node.end_lineno],
                                "refs": self._get_refs(node.value)
                            }
        except Exception as e:
            print(f"[!] 跳过文件 {path}: {e}")
        return file_struct

    def _get_refs(self, root_node):
        """提取代码块中引用的所有符号"""
        refs = set()
        for child in ast.walk(root_node):
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                refs.add(child.id)
            elif isinstance(child, ast.Attribute) and isinstance(child.value, ast.Name):
                # 捕获 np.array 中的 np
                refs.add(child.value.id)
        return list(refs)

    def export(self, filename="global_project_atlas.json"):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.atlas, f, indent=4, ensure_ascii=False)
        print(f"[+] 导出成功！地图包含 {len(self.atlas)} 个模块。")
        

if __name__ == "__main__":
    # 指向你的工程根目录 (包含 lambda_function.py 和 numpy 文件夹)
    my_project = "/home/jiangt/Agent-FaaS/test/app3"
    architect = GlobalArchitect(my_project)
    architect.analyze_project()
    architect.export()