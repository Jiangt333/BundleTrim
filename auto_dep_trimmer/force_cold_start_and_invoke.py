"""
python force_cold_start_and_invoke.py data.json

# 运行指定的测试文件
python /home/jiangt/Agent-Slicer/auto_dep_trimmer/force_cold_start_and_invoke.py <函数名> <测试用例路径>
例如: 
python /home/jiangt/Agent-Slicer/auto_dep_trimmer/force_cold_start_and_invoke.py compression-ltrim /home/jiangt/Agent-Slicer/auto_dep_trimmer_benchmark/test_case/compression_test1.json

"""

import boto3
import json
import time
import os
import sys
import numpy as np

# --- 基础配置 ---
REGION = "us-east-1" 
# 指定日志存放的绝对目录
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

def run_experiment(function_name, test_file_path, iterations=100):
    # 0. 确保日志目录存在，不存在则创建
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
        print(f"📁 已创建日志目录: {LOG_DIR}")

    # 1. 生成动态 Log 文件名：函数名_时间戳.log
    start_time_raw = time.localtime()
    timestamp = time.strftime("%Y%m%d_%H%M%S", start_time_raw)
    # 将文件名与指定目录拼接
    log_filename = os.path.join(LOG_DIR, f"{function_name}_{timestamp}.log")
    
    # 加载测试 Payload
    test_event = load_test_event(test_file_path)
    
    cold_init_times = []
    cold_total_times = []
    
    print(f"🧪 启动实验: {function_name} | 样本数: {iterations}")
    print(f"📝 日志将保存至: {log_filename}")

    # 执行实验，收集数据
    temp_records = []
    for i in range(1, iterations + 1):
        # 使用 end="\r" 让进度在同一行更新，避免刷屏
        print(f"🔄 正在进行第 {i}/{iterations} 次冷启动测试...", end="\r")
        try:
            # 强制更新配置触发冷启动
            client.update_function_configuration(
                FunctionName=function_name,
                Environment={'Variables': {'COLD_TOKEN': str(time.time_ns())}}
            )
            
            # 等待 AWS 配置更新生效
            waiter = client.get_waiter('function_updated_v2')
            waiter.wait(FunctionName=function_name)

            # 触发函数调用
            response = client.invoke(
                FunctionName=function_name,
                InvocationType='RequestResponse',
                Payload=json.dumps(test_event)
            )
            
            res = json.loads(response['Payload'].read().decode())
            
            # 提取性能指标
            m = res.get("metrics", {})
            init_t = m.get("InitInterval_ms", 0)
            total_t = m.get("TotalInterval_ms", 0)
            
            cold_init_times.append(init_t)
            cold_total_times.append(total_t)
            temp_records.append(f"Iter {i:03d}: Init={init_t:8.2f}ms | Total={total_t:8.2f}ms")
            
        except Exception as e:
            print(f"\n⚠️ 第 {i} 次迭代出错: {str(e)}")
            temp_records.append(f"Iter {i:03d}: ERROR - {str(e)}")

    # 计算均值和标准差
    avg_init = np.mean(cold_init_times) if cold_init_times else 0
    avg_total = np.mean(cold_total_times) if cold_total_times else 0
    std_init = np.std(cold_init_times) if cold_init_times else 0

    # --- 统一写入日志 ---
    with open(log_filename, "w", encoding="utf-8") as log:
        # 1. 元数据部分
        log.write("="*25 + " EXPERIMENT METADATA " + "="*25 + "\n")
        log.write(f"Test Function:   {function_name}\n")
        log.write(f"Test Case Path:  {os.path.abspath(test_file_path)}\n")
        log.write(f"Start Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S', start_time_raw)}\n")
        log.write(f"Iterations:      {iterations}\n\n")

        # 2. 统计摘要部分
        log.write("="*25 + " STATISTICAL SUMMARY " + "="*25 + "\n")
        log.write(f"Average Init Time:    {avg_init:.3f} ms\n")
        log.write(f"Init Std Dev (Jitter): {std_init:.3f} ms\n")
        log.write(f"Average Total Time:   {avg_total:.3f} ms\n")
        log.write("="*70 + "\n\n")

        # 3. 详细调用日志
        log.write("="*25 + " DETAILED INVOCATION LOG " + "="*25 + "\n")
        for record in temp_records:
            log.write(record + "\n")

    print(f"\n\n✅ 实验完成！")
    print(f"📊 平均 Init 耗时: {avg_init:.3f} ms")
    print(f"📊 平均 Total 耗时: {avg_total:.3f} ms")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("\n使用方法:")
        print(f"  python {sys.argv[0]} <Lambda函数名> <测试用例路径.json>")
        sys.exit(1)

    func_name = sys.argv[1]
    case_path = sys.argv[2]

    run_experiment(func_name, case_path, iterations=100)