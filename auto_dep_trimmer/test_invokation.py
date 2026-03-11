import os
import boto3
import json
import time
import re

# 禁用所有代理
os.environ['http_proxy'] = ''
os.environ['https_proxy'] = ''
os.environ['no_proxy'] = '*'

# --- 配置参数 ---
FUNCTION_NAME = 'app3_slim_myagent'  # 请替换为你的 Lambda 函数名称
ITERATIONS = 100
REGION_NAME = 'us-east-1'   # 替换为你函数所在的区域

lambda_client = boto3.client('lambda', region_name=REGION_NAME)

def force_cold_start():
    """通过更新环境变量强制触发下一次调用为冷启动"""
    # 增加一个时间戳参数，强制 Lambda 更新配置
    lambda_client.update_function_configuration(
        FunctionName=FUNCTION_NAME,
        Environment={
            'Variables': {
                'ForceColdStart': str(time.time())
            }
        }
    )
    # 更新配置需要一点时间生效
    time.sleep(2)

def run_benchmark():
    init_times = []
    fun_times = []
    results = []

    print(f"开始测试 {FUNCTION_NAME}，共计 {ITERATIONS} 次冷启动调用...")

    for i in range(1, ITERATIONS + 1):
        print(f"[{i}/{ITERATIONS}] 正在触发冷启动...", end="\r")
        
        # 1. 强制冷启动
        force_cold_start()
        
        # 2. 调用函数
        response = lambda_client.invoke(
            FunctionName=FUNCTION_NAME,
            InvocationType='RequestResponse'
        )
        
        # 3. 解析返回值
        payload = json.loads(response['Payload'].read().decode('utf-8'))
        
        # 4. 从返回的字符串中提取数值 (使用正则)
        # 期望格式: StartType:Cold Start,InitInterval:123.45ms,functionInterval:67.89ms,numpy_version:1.24.3
        try:
            init_val = float(re.search(r'InitInterval:([\d.]+)ms', payload).group(1))
            fun_val = float(re.search(r'functionInterval:([\d.]+)ms', payload).group(1))
            
            init_times.append(init_val)
            fun_times.append(fun_val)
            results.append(payload)
        except Exception as e:
            print(f"\n第 {i} 次解析失败: {payload}, Error: {e}")

    # --- 统计结果 ---
    if init_times:
        avg_init = sum(init_times) / len(init_times)
        avg_fun = sum(fun_times) / len(fun_times)
        avg_total = avg_init + avg_fun

        print("\n" + "="*50)
        print(f"测试完成! 成功调用次数: {len(init_times)}")
        print(f"平均 Init (冷启动耗时): {avg_init:.2f} ms")
        print(f"平均 Function (业务逻辑耗时): {avg_fun:.2f} ms")
        print(f"平均 Total (总时延): {avg_total:.2f} ms")
        print("="*50)

        success_rate = len(init_times) / ITERATIONS * 100
        logname = FUNCTION_NAME + "_results_v2.log"
        with open(logname, 'w') as f:
            # 写入统计结果
            f.write("="*50 + "\n")
            f.write(f"Iterations: {ITERATIONS}, Successful: {len(init_times)}\n\n")
            f.write(f"Cold Start (Avg): {avg_init:.2f} ms\n")
            f.write(f"Execution (Avg): {avg_fun:.2f} ms\n")
            f.write(f"Total (Avg): {avg_total:.2f} ms\n")
            f.write(f"Success Rate: {success_rate:.2f}%\n")
            f.write("="*50 + "\n\n")

            # 写入详细调用记录
            f.write("Comprehensive report:\n")
            f.write("-"*50 + "\n")
            for r in results:
                f.write(r + "\n")
        print(f"详细记录已保存至 {logname}")

if __name__ == "__main__":
    run_benchmark()