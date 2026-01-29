import subprocess
from langchain.tools import tool

# 定义函数式工具，这样兼容性最强
@tool("read_code")
def read_code(file_path: str):
    """读取目标代码文件内容"""
    with open(file_path, 'r') as f:
        return f.read()

@tool("write_code")
def write_code(data: str):
    """将生成的优化代码写入文件。输入格式必须为: 文件名|||代码内容"""
    if "|||" not in data:
        return "错误：输入格式不对，请使用 '文件名|||内容'"
    file_path, content = data.split("|||", 1)
    with open(file_path.strip(), 'w') as f:
        f.write(content.strip())
    return f"文件 {file_path} 已更新成功。"

@tool("test_run")
def test_run(file_path: str):
    """运行代码并返回结果或报错信息"""
    try:
        result = subprocess.run(['python3', file_path], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return f"运行成功，输出为: {result.stdout}"
        else:
            return f"运行失败，报错信息: {result.stderr}"
    except Exception as e:
        return f"执行出错: {str(e)}"