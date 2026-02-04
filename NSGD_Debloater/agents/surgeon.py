import libcst as cst
import os
from libcst.metadata import PositionProvider

class StatementLevelPruner(cst.CSTTransformer):
    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self, active_lines, useless_imports):
        self.active_lines = active_lines
        self.useless_imports = useless_imports
        self.modified_count = 0

    def _is_active(self, node):
        """检查节点是否被 Trace 覆盖"""
        pos = self.get_metadata(PositionProvider, node)
        if not pos: return True
        start, end = pos.start.line, pos.end.line
        return not set(range(start, end + 1)).isdisjoint(self.active_lines)

    def _create_tombstone(self, msg):
        """创建墓碑: pass # [NSGD] ... (修复了空格问题)"""
        return cst.SimpleStatementLine(
            body=[cst.Pass()],
            trailing_whitespace=cst.TrailingWhitespace(
                whitespace=cst.SimpleWhitespace("  "), # 关键修复：增加空格
                comment=cst.Comment(f"# [NSGD] {msg}")
            )
        )

    # --- 1. Import 处理 (修复嵌套崩溃 Bug) ---
    def leave_ImportFrom(self, original_node, updated_node):
        # 1. 处理 'from x import *'
        if isinstance(original_node.names, cst.ImportStar):
            # 如果没被 Trace 到，标记删除
            if not self._is_active(original_node):
                self.modified_count += 1
                return cst.RemoveFromParent() # 关键：只返回删除信号
            return updated_node

        # 2. 处理普通 import
        new_names = []
        for alias in original_node.names:
            name = alias.asname.name.value if alias.asname else alias.name.value
            if name in self.useless_imports:
                self.modified_count += 1
                continue 
            new_names.append(alias)
        
        if not new_names:
            # 全部别名都无用 -> 删除整行
            return cst.RemoveFromParent() # 关键：只返回删除信号
        
        if len(new_names) != len(original_node.names):
            return updated_node.with_changes(names=new_names)
        return updated_node

    # --- 2. 语句行处理 (新增：负责生成墓碑) ---
    def leave_SimpleStatementLine(self, original_node, updated_node):
        # A. 检查是否变成了空行 (因为子节点 ImportFrom 被删光了)
        if len(updated_node.body) == 0:
            return self._create_tombstone("闲置引用被裁剪")

        # B. 文档字符串清理 (L-TRIM 策略)
        if len(original_node.body) == 1 and isinstance(original_node.body[0], cst.Expr):
            expr = original_node.body[0]
            if isinstance(expr.value, (cst.SimpleString, cst.ConcatenatedString)):
                self.modified_count += 1
                # 直接删除 Docstring，不留墓碑，保持清爽
                return cst.RemoveFromParent()
        
        return updated_node

    # --- 3. 顶层逻辑剪枝 (If/Try) ---
    def leave_If(self, original_node, updated_node):
        if not self._is_active(original_node):
            self.modified_count += 1
            return self._create_tombstone("未执行If逻辑")
        return updated_node

    def leave_Try(self, original_node, updated_node):
        if not self._is_active(original_node):
            self.modified_count += 1
            return self._create_tombstone("未执行Try块")
        return updated_node

    # --- 4. 函数与类 (Stubbing) ---
    def leave_FunctionDef(self, original_node, updated_node):
        if self._is_active(original_node.body):
            return updated_node
        self.modified_count += 1
        
        # 替换为 def func(): pass
        stub_body = cst.IndentedBlock(
            body=[cst.SimpleStatementLine(
                body=[cst.Pass()],
                trailing_whitespace=cst.TrailingWhitespace(
                    whitespace=cst.SimpleWhitespace("  "),
                    comment=cst.Comment(f"# [NSGD] 函数体被裁剪")
                )
            )]
        )
        return updated_node.with_changes(body=stub_body)

    def leave_ClassDef(self, original_node, updated_node):
        if self._is_active(original_node.body):
            return updated_node
        self.modified_count += 1
        
        stub_body = cst.IndentedBlock(
            body=[cst.SimpleStatementLine(
                body=[cst.Pass()],
                trailing_whitespace=cst.TrailingWhitespace(
                    whitespace=cst.SimpleWhitespace("  "),
                    comment=cst.Comment(f"# [NSGD] 类体被裁剪")
                )
            )]
        )
        return updated_node.with_changes(body=stub_body)

class Surgeon:
    def __init__(self, hit_map, dead_imports_map):
        self.hit_map = hit_map
        self.dead_imports_map = dead_imports_map

    def perform_surgery(self, file_path):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            source = f.read()
            
        abs_path = os.path.abspath(file_path)
        active_lines = self.hit_map.get(abs_path, set())
        useless_imports = self.dead_imports_map.get(abs_path, set())

        # 即使无Trace数据，也要尝试清理Docstring，所以对 __init__ 豁免跳过
        if not active_lines and not useless_imports and "__init__" not in file_path:
             return source

        try:
            module = cst.parse_module(source)
            wrapper = cst.metadata.MetadataWrapper(module)
            pruner = StatementLevelPruner(active_lines, useless_imports)
            modified_module = wrapper.visit(pruner)
            
            if pruner.modified_count > 0:
                print(f"🔪 [Surgeon] {abs_path}\n    └── 裁剪了 {pruner.modified_count} 处")
                return modified_module.code
            return source
        except Exception as e:
            # 打印错误但不中断，方便调试
            print(f"⚠️ {os.path.basename(file_path)} 解析失败: {e}")
            return source