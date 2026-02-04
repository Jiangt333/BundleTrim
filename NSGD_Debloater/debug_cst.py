import libcst as cst
try:
    # 尝试解析并生成代码，这将触发环境中的潜在冲突
    node = cst.parse_statement("pass")
    code = cst.Module(body=[node]).code
    print("✅ LibCST 正常")
except TypeError as e:
    print(f"❌ LibCST 环境已损坏: {e}")