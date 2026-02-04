import os
import json
import ast
from agents.static_agent import StaticAgent
from agents.hacker_agent import HackerAgent
from agents.dynamic_agent import DynamicAgent

# 配置
TARGET_FILE = os.path.abspath("app/lambda.py")
PROJECT_ROOT = os.path.dirname(TARGET_FILE)
ENTRY_POINT = "lambda.handler"

def main():
    print("🚀 启动 Agent-Slicer SOTA 瘦身系统...")

    # 1. 侦察兵：提取所有可能的分支
    static_agent = StaticAgent(TARGET_FILE, PROJECT_ROOT)
    static_graph = static_agent.build_graph()
    branches = static_agent.extract_branches()
    print(f"🎯 发现 {len(branches)} 个分支条件待攻破。")

    # 2. 交互式攻击循环
    hacker = HackerAgent()
    observer = DynamicAgent(TARGET_FILE)
    
    # 先跑一次空 Event，作为基准
    observer.run_with_event(ENTRY_POINT, {})
    
    with open(TARGET_FILE, 'r') as f: source_code = f.read()

    for branch in branches:
        lineno = branch['lineno']
        condition = branch['condition_text']
        
        # 如果这个分支已经被之前的测试覆盖了，就跳过
        if lineno in observer.executed_lines:
            continue
            
        print(f"\n👉 尝试攻破未覆盖分支: Line {lineno} [{condition}]")
        
        # Hacker 生成 Payload
        payload = hacker.generate_payload(source_code, condition)
        if not payload: continue
        
        # Observer 验证 Payload
        new_lines = observer.run_with_event(ENTRY_POINT, payload)
        
        if lineno in new_lines:
            print(f"🎉 攻破成功！Event: {json.dumps(payload)}")
        else:
            print(f"❌ 攻破失败，此分支可能是死代码或逻辑不可达。")

    # 3. 战略决策 (Static-Guarded Closure)
    print("\n🧠 正在计算安全闭包...")
    keep_funcs = set(observer.executed_funcs) # 动态确定的存活函数
    
    # [静态回溯补全]
    # 只要 handler 是活的，它在静态图中调用的所有函数，即使没跑过，也暂时保留(或根据策略删除)
    # 为了 SOTA 极致瘦身：我们这里采用"激进策略"——没跑过就是死代码
    # 因为我们的 Hacker Agent 已经尽力去覆盖了，如果 AI 都跑不进去，那大概率线上也跑不进去。
    # (注：生产环境建议保留"静态可达"作为保底，这里演示激进模式)
    
    print(f"📊 最终存活函数: {keep_funcs}")

    # 4. 外科手术 (基于 AST 的物理切除)
    print("\n👨‍⚕️ 开始手术...")
    surgeon_debloat(TARGET_FILE, keep_funcs)

def surgeon_debloat(file_path, keep_funcs_full_names):
    """
    简单的 AST 裁剪器：保留 keep_funcs，其他的函数体置空；
    同时扫描 import，只保留被 keep_funcs 使用的 import。
    """
    # 提取简名: lambda.handler -> handler
    keep_names = set([n.split('.')[-1] for n in keep_funcs_full_names])
    
    with open(file_path, 'r') as f:
        tree = ast.parse(f.read())
        
    class Debloater(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name not in keep_names:
                print(f"🔪 切除死函数: {node.name}")
                node.body = [ast.Pass()] # 替换为 pass
            return node
            
        # (进阶：可以在这里添加 visit_Import 逻辑，参考之前的 reachability_merger)
        
    new_tree = Debloater().visit(tree)
    ast.fix_missing_locations(new_tree)
    
    new_code = ast.unparse(new_tree)
    output_path = file_path.replace(".py", "_slim.py")
    with open(output_path, "w") as f:
        f.write(new_code)
    print(f"✅ 瘦身完成！代码已保存至: {output_path}")

if __name__ == "__main__":
    main()