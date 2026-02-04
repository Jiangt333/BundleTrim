import json
import os
import ast
from openai import OpenAI  # 确保已安装 pip install openai

# ⚠️ 配置你的 API Key (或从环境变量读取)
# 这里的 base_url 可以换成 DeepSeek, Moonshot, 或本地 vLLM 的地址
API_KEY = os.getenv("LLM_API_KEY", "sk-zTxMai4wBDfLQ4nvKPAs6CsYskYlNPTnJPErvjoWzAjhlAQ3") 
BASE_URL = os.getenv("LLM_BASE_URL", "https://tb.api.mkeai.com/v1")

class TestGenerator:
    def __init__(self, handler_path):
        self.handler_path = handler_path
        # 初始化 LLM 客户端
        self.client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    def _read_code(self):
        with open(self.handler_path, 'r', encoding='utf-8') as f:
            return f.read()

    def _extract_function_signature(self, source_code):
        """
        利用 AST 静态分析，提取入口函数的参数名。
        例如：def handler(event, context) -> ['event', 'context']
        """
        try:
            tree = ast.parse(source_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == 'handler':
                    args = [arg.arg for arg in node.args.args]
                    return args
        except:
            pass
        return ['event', 'context'] # 默认 fallback

    def _prompt_llm(self, source_code, arg_names):
        """
        核心：构造 Prompt，让 LLM 当 QA 工程师
        """
        prompt = f"""
        You are an expert QA Engineer for Serverless Functions.
        
        Target Code (Python):
        ```python
        {source_code}
        ```
        
        Task:
        1. Analyze the `handler` function and its logic branches (if/else).
        2. Infer the expected JSON structure for the input arguments: {arg_names}.
        3. Generate a list of diverse JSON test cases to maximize code coverage.
        4. Include edge cases (empty input, missing fields).
        
        Output Format:
        Return ONLY a raw JSON list of objects. Each object must have this structure:
        {{
            "desc": "Description of what this case tests",
            "event": {{...}},   // The value for the first argument (usually event)
            "context": {{...}}  // The value for the second argument (usually context, can be mocked)
        }}
        
        Do not output markdown code blocks. Just the JSON string.
        """
        
        print("🧠 [Generator] 正在请求 LLM 生成测试用例...")
        try:
            response = self.client.chat.completions.create(
                model="gemini-2.5-flash",  
                messages=[
                    {"role": "system", "content": "You are a precise code analysis assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2 # 低温度保证输出稳定
            )
            content = response.choices[0].message.content
            # 清理可能的 markdown 标记
            content = content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
        except Exception as e:
            print(f"⚠️ LLM 调用失败: {e}")
            # Fallback: 如果没有 API Key 或调用失败，返回保底用例
            return [
                {"desc": "Fallback Basic", "event": {}, "context": {}},
                {"desc": "Fallback None", "event": None, "context": None}
            ]

    def analyze_and_generate(self):
        print(f"🧠 [Generator] 正在读取业务代码: {self.handler_path}...")
        code = self._read_code()
        
        # 1. 静态分析参数
        arg_names = self._extract_function_signature(code)
        
        # 2. 动态生成 (LLM Agent)
        test_cases = self._prompt_llm(code, arg_names)
        
        # 3. 写入文件
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        test_case_dir = os.path.join(project_root, "test_cases")
        
        if os.path.exists(test_case_dir):
            # 清理旧的测试用例
            for f in os.listdir(test_case_dir):
                os.remove(os.path.join(test_case_dir, f))
        else:
            os.makedirs(test_case_dir)

        for i, payload in enumerate(test_cases):
            file_path = os.path.join(test_case_dir, f"case_{i}.json")
            with open(file_path, "w") as f:
                json.dump(payload, f, indent=2)
            print(f"    📝 [Agent] 生成并写入用例: {payload.get('desc', 'No Desc')}")
        
        return len(test_cases)