"""
强制冷启动并调用 Lambda 函数，通过解析 CloudWatch Logs 获取 Init Duration 和 Duration
使用方法：
    python force_cold_start_and_invoke.py <函数名> <测试用例路径.json>
例如：
    python force_cold_start_and_invoke.py pandas-k20 /home/jiangt/lambda-trim-artifact/lambda-trim/serverless-bench/examples/pandas/data.json
"""

import boto3
import json
import time
import os
import sys
import numpy as np
import base64
import re

# --- 基础配置 ---
REGION = "us-east-1"
LOG_DIR = "/home/jiangt/Agent-Slicer/auto_dep_trimmer/test_log"

client = boto3.client('lambda', region_name=REGION)

def load_test_event(file_path):
    """加载测试 JSON 文件"""
    if not os.path.exists(file_path):
        print(f"❌ 错误: 找不到文件 {file_path}")
        sys.exit(1)
    with open(file_path, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)
    if isinstance(raw_data, dict) and "tests" in raw_data:
        first_test = raw_data["tests"][0]
        return first_test.get("event", first_test)
    return raw_data

def parse_log_result(log_result_base64):
    """从 LogResult 中解析 Init Duration 和 Duration（单位：毫秒）"""
    try:
        log_str = base64.b64decode(log_result_base64).decode('utf-8')
    except Exception:
        return None, None

    # 查找 REPORT 行，例如：
    # REPORT RequestId: xxx Duration: 84.99 ms Billed Duration: 787 ms Init Duration: 701.89 ms ...
    report_match = re.search(r'REPORT.*?Duration:\s+([\d.]+)\s+ms.*?(?:Init Duration:\s+([\d.]+)\s+ms)?', log_str, re.DOTALL)
    if report_match:
        duration = float(report_match.group(1))
        init_duration = float(report_match.group(2)) if report_match.group(2) else None
        return init_duration, duration
    return None, None

def run_experiment(function_name, test_file_path, iterations=100):
    # 确保日志目录存在
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
        print(f"📁 已创建日志目录: {LOG_DIR}")

    start_time_raw = time.localtime()
    timestamp = time.strftime("%Y%m%d_%H%M%S", start_time_raw)
    log_filename = os.path.join(LOG_DIR, f"{function_name}_{timestamp}.log")

    test_event = load_test_event(test_file_path)

    cold_init_times = []
    cold_duration_times = []  # Duration 是 handler 执行时间
    cold_e2e_times = []       # 端到端总时间（包含网络往返）

    print(f"🧪 启动实验: {function_name} | 样本数: {iterations}")
    print(f"📝 日志将保存至: {log_filename}")

    temp_records = []

    for i in range(1, iterations + 1):
        print(f"🔄 正在进行第 {i}/{iterations} 次冷启动测试...", end="\r")
        try:
            # 强制更新配置触发冷启动
            client.update_function_configuration(
                FunctionName=function_name,
                Environment={'Variables': {'COLD_TOKEN': str(time.time_ns())}}
            )
            # 等待配置更新完成
            waiter = client.get_waiter('function_updated_v2')
            waiter.wait(FunctionName=function_name)

            # 调用函数，并请求返回日志
            e2e_start = time.time()
            response = client.invoke(
                FunctionName=function_name,
                InvocationType='RequestResponse',
                LogType='Tail',                     # 关键：要求返回日志
                Payload=json.dumps(test_event)
            )
            e2e_end = time.time()
            e2e_latency = (e2e_end - e2e_start) * 1000  # 转换为毫秒

            # 解析日志获取 Init Duration 和 Duration
            log_result = response.get('LogResult')
            if not log_result:
                raise ValueError("响应中没有 LogResult，请确认 LogType='Tail' 已设置")

            init_duration_ms, duration_ms = parse_log_result(log_result)

            if init_duration_ms is None:
                # 如果没有 Init Duration，说明本次不是冷启动（理论上不应该，因为更新了配置）
                print(f"\n⚠️ 第 {i} 次迭代未检测到 Init Duration，可能配置更新未生效")
                init_duration_ms = 0.0

            if duration_ms is None:
                duration_ms = 0.0

            cold_init_times.append(init_duration_ms)
            cold_duration_times.append(duration_ms)
            cold_e2e_times.append(e2e_latency)

            temp_records.append(
                f"Iter {i:03d}: Init={init_duration_ms:8.2f}ms | Duration={duration_ms:8.2f}ms | E2E={e2e_latency:8.2f}ms"
            )

        except Exception as e:
            print(f"\n⚠️ 第 {i} 次迭代出错: {str(e)}")
            temp_records.append(f"Iter {i:03d}: ERROR - {str(e)}")

    # 计算统计量
    avg_init = np.mean(cold_init_times) if cold_init_times else 0
    avg_duration = np.mean(cold_duration_times) if cold_duration_times else 0
    avg_e2e = np.mean(cold_e2e_times) if cold_e2e_times else 0
    std_init = np.std(cold_init_times) if cold_init_times else 0
    std_duration = np.std(cold_duration_times) if cold_duration_times else 0

    # 写入日志文件
    with open(log_filename, "w", encoding="utf-8") as log:
        log.write("="*30 + " EXPERIMENT METADATA " + "="*30 + "\n")
        log.write(f"Test Function:   {function_name}\n")
        log.write(f"Test Case Path:  {os.path.abspath(test_file_path)}\n")
        log.write(f"Start Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S', start_time_raw)}\n")
        log.write(f"Iterations:      {iterations}\n\n")

        log.write("="*30 + " STATISTICAL SUMMARY " + "="*30 + "\n")
        log.write(f"Average Init Duration:     {avg_init:.3f} ms  (std: {std_init:.3f})\n")
        log.write(f"Average Handler Duration:  {avg_duration:.3f} ms  (std: {std_duration:.3f})\n")
        log.write(f"Average End-to-End Latency: {avg_e2e:.3f} ms\n")
        log.write("="*80 + "\n\n")

        log.write("="*30 + " DETAILED INVOCATION LOG " + "="*30 + "\n")
        for record in temp_records:
            log.write(record + "\n")

    print(f"\n\n✅ 实验完成！")
    print(f"📊 平均 Init Duration: {avg_init:.3f} ms (冷启动初始化时间)")
    print(f"📊 平均 Handler Duration: {avg_duration:.3f} ms")
    print(f"📊 平均 End-to-End 延迟: {avg_e2e:.3f} ms")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("\n使用方法:")
        print(f"  python {sys.argv[0]} <Lambda函数名> <测试用例路径.json>")
        sys.exit(1)

    func_name = sys.argv[1]
    case_path = sys.argv[2]

    run_experiment(func_name, case_path, iterations=100)