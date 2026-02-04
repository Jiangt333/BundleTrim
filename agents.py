# import os
# from crewai import Agent, Task, Crew
# from tools import read_code, write_code, test_run

# os.environ["http_proxy"] = "http://127.0.0.1:7890"
# os.environ["https_proxy"] = "http://127.0.0.1:7890"
# os.environ["OPENAI_API_KEY"] = "your-api-key-here"

# # 1. 定义智能体：语义重构专家
# architect_agent = Agent(
#     role='Serverless 代码瘦身专家',
#     goal='通过语义分析，将重型库调用替换为等效的原生 Python 实现，彻底移除不必要的依赖。',
#     backstory="""你是一名顶级的 Python 性能优化工程师。你的专长是识别代码中‘大材小用’的场景。
#     例如，如果用户只用了 numpy.mean 或 numpy.sum，你会将其重写为原生代码并删除 import numpy。
#     你非常严谨，重写后的逻辑必须与原逻辑 100% 等效。""",
#     tools=[read_code, write_code, test_run],
#     verbose=True,
#     allow_delegation=False
# )

# # 2. 定义瘦身任务
# distillation_task = Task(
#     description="""
#     1. 首先读取 app.py 的内容。
#     2. 分析代码中对第三方库（如 numpy, pandas 等）的使用情况。
#     3. 如果发现只用到了非常简单的函数（如数学运算、统计、基础处理），请用原生 Python 逻辑重写这部分。
#     4. 移除对应的 import 语句。
#     5. 将优化后的完整代码写回 app.py。使用格式：文件名|||完整内容
#     """,
#     expected_output="优化后的 app.py 源代码，不含 numpy 依赖且逻辑等效。",
#     agent=architect_agent
# )

# # 3. 组建团队并启动
# crew = Crew(
#     agents=[architect_agent],
#     tasks=[distillation_task]
# )

# print("### 开始瘦身任务 ###")
# result = crew.kickoff()
# print("### 任务完成 ###")