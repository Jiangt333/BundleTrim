import json
import re
from openai import OpenAI

class HackerAgent:
    def __init__(self, api_key, base_url="https://api.deepseek.com"):
        """
        初始化黑客智能体
        :param api_key: LLM 的 API Key
        :param base_url: LLM 的 API 地址 (默认 DeepSeek，也可以是 OpenAI)
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        # 如果用 DeepSeek，模型名通常是 deepseek-chat 或 deepseek-coder
        # 如果用 OpenAI，则是 gpt-4-turbo 或 gpt-3.5-turbo
        self.model_name = "deepseek-chat" 

    def generate_payload(self, source_code, target_condition):
        """
        核心任务：生成能攻破 target_condition 的 JSON Payload
        """
        print(f"🤖 [Hacker] 正在尝试攻破条件: {target_condition} ...")
        
        prompt = f"""
        你是一个 Python 代码安全专家和测试工程师。
        
        【任务】
        分析给定的 Python 代码，生成一个 JSON 格式的 AWS Lambda Event 对象。
        使得代码执行时，能够满足（True）以下 If 分支条件。
        
        【源代码】
        ```python
        {source_code}
        ```
        
        【目标分支条件】
        {target_condition}
        
        【输出要求】
        1. 仅返回一个合法的 JSON 字符串。
        2. 不要包含 markdown 格式（如 ```json）。
        3. 不要包含任何解释性文字。
        4. 必须确保 JSON 字段类型与代码逻辑一致（例如代码用了 event.get('type')，JSON里就必须有 "type"）。
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一个只输出 JSON 的代码测试助手。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 # 低温保证生成确定性的测试数据
            )
            
            content = response.choices[0].message.content.strip()
            
            # --- 数据清洗逻辑 ---
            # LLM 有时忍不住会加 Markdown，我们需要把 ```json ... ``` 剥离掉
            if "```" in content:
                match = re.search(r'```(?:json)?\s*(.*?)\s*```', content, re.DOTALL)
                if match:
                    content = match.group(1)
                else:
                    content = content.replace("```json", "").replace("```", "")
            
            # 尝试解析 JSON
            payload = json.loads(content)
            print(f"   ⚡ 生成 Payload: {json.dumps(payload, ensure_ascii=False)}")
            return payload

        except json.JSONDecodeError:
            print(f"   ❌ 生成了无效的 JSON: {content[:50]}...")
            return None
        except Exception as e:
            print(f"   ❌ LLM 调用失败: {e}")
            return None