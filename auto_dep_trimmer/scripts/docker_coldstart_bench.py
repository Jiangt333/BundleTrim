"""
Docker 镜像方式部署的 Lambda 函数冷启动测量

用法:
    # 通过应用名 + --latest（自动查找最新部署的函数）
    python scripts/docker_coldstart_bench.py pandas_20260410_aws --latest

    # 直接指定函数名
    python scripts/docker_coldstart_bench.py pandas-20260410-aws-trimmed-20260527-153000

    # 指定迭代次数
    python scripts/docker_coldstart_bench.py pandas_20260410_aws --latest -n 50

    # 温启动测量
    python scripts/docker_coldstart_bench.py pandas_20260410_aws --latest --warm
"""

import argparse
import base64
import csv
import json
import os
import re
import sys
import time
import math

import boto3

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCHMARK_ROOT = os.path.join(REPO_ROOT, "auto_dep_trimmer_benchmark")
DEFAULT_REGION = "us-east-1"
DEFAULT_LOG_DIR = os.path.join(REPO_ROOT, "auto_dep_trimmer", "test_log")
HTTP_REPLAY_FIXTURES = {
    "lxml": ["/var/task/http_replay/fixtures/lxml_github_spyrospav.json"],
    "skimage-hopper": ["/var/task/http_replay/fixtures/skimage_hopper_png.json"],
    "skimage-all": [
        "/var/task/http_replay/fixtures/skimage_hopper_png.json",
        "/var/task/http_replay/fixtures/skimage_chelsea_png.json",
    ],
    "image-resize-s3": ["/var/task/http_replay/fixtures/image_resize_s3_happyFace.json"],
}

RAW_CSV_FIELDS = [
    "iteration",
    "init_ms",
    "duration_ms",
    "billed_duration_ms",
    "e2e_ms",
    "memory_mb",
    "app_init_ms",
    "app_handler_ms",
    "app_import_ms",
    "http_replay_hits",
    "is_cold_start",
    "function_name",
    "source_log",
]


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def resolve_function_name(app_or_fn: str, suffix: str, latest: bool = False,
                          region: str = DEFAULT_REGION) -> str:
    """将应用名或函数名解析为 Lambda 函数名

    规则:
    - 如果包含 '-'，视为直接的函数名
    - 否则视为应用名，转换下划线为连字符并添加后缀
    - 如果 latest=True，查询 AWS Lambda 找到最新的时间戳函数
    """
    if "-" in app_or_fn:
        return app_or_fn

    base = app_or_fn.replace('_', '-')
    if suffix:
        prefix = f"{base}-{suffix}-"
    else:
        prefix = f"{base}-"

    if latest:
        client = boto3.client("lambda", region_name=region)
        matching = []
        paginator = client.get_paginator("list_functions")
        for page in paginator.paginate():
            for func in page["Functions"]:
                fn = func["FunctionName"]
                if fn.startswith(prefix):
                    matching.append(fn)
        if not matching:
            print(f"[ERROR] 未找到匹配函数，前缀: {prefix}")
            sys.exit(1)
        matching.sort(reverse=True)
        latest_fn = matching[0]
        print(f"[INFO] 找到最新函数: {latest_fn} (共 {len(matching)} 个)")
        return latest_fn

    if suffix:
        return f"{base}-{suffix}"
    return base


def resolve_app_dir_for_payload(app_or_fn: str):
    """尝试从函数名或应用名定位 benchmark 目录中的 data.json。"""
    candidates = []

    for marker in ("-no-libfilter-fix-", "-no-libfilter-", "-trimmed-", "-baseline-"):
        if marker in app_or_fn:
            candidates.append(app_or_fn.split(marker, 1)[0])

    for suffix in ("-no-libfilter-fix", "-no-libfilter", "-trimmed", "-baseline"):
        if app_or_fn.endswith(suffix):
            candidates.append(app_or_fn[:-len(suffix)])

    candidates.append(app_or_fn)

    seen = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        for dirname in (candidate, candidate.replace("-", "_")):
            app_dir = os.path.join(BENCHMARK_ROOT, dirname)
            if os.path.isfile(os.path.join(app_dir, "data.json")):
                return app_dir

    return None


def load_test_event(app_or_fn: str) -> dict:
    """加载测试 payload，优先从 data.json，否则用空 dict"""
    app_dir = resolve_app_dir_for_payload(app_or_fn)
    if app_dir:
        data_path = os.path.join(app_dir, "data.json")
        with open(data_path) as f:
            raw = json.load(f)
        if isinstance(raw, dict) and "tests" in raw:
            first = raw["tests"][0]
            event = first.get("event", first)
            print(f"[INFO] 已加载测试事件: {data_path}")
            return event
    print("[WARN] 未找到 data.json，使用空 payload")
    return {}


def http_replay_env_for_profile(profile: str | None) -> dict[str, str]:
    if not profile:
        return {}
    if profile not in HTTP_REPLAY_FIXTURES:
        raise ValueError(f"unsupported HTTP replay profile: {profile}")
    fixture_paths = HTTP_REPLAY_FIXTURES[profile]
    return {
        "PYTHONPATH": "/var/task/site-packages:/var/task",
        "AUTO_TRIMMER_HTTP_REPLAY": "1",
        "AUTO_TRIMMER_HTTP_REPLAY_STRICT": "1",
        "AUTO_TRIMMER_HTTP_REPLAY_PROFILE": profile,
        "AUTO_TRIMMER_HTTP_REPLAY_FIXTURE": fixture_paths[0],
        "AUTO_TRIMMER_HTTP_REPLAY_FIXTURES": os.pathsep.join(fixture_paths),
    }


def configure_http_replay_env(client, function_name: str, profile: str | None) -> None:
    replay_env = http_replay_env_for_profile(profile)
    if not replay_env:
        return
    current = client.get_function_configuration(FunctionName=function_name)
    env = dict((current.get("Environment") or {}).get("Variables") or {})
    changed = False
    for key, value in replay_env.items():
        if env.get(key) != value:
            env[key] = value
            changed = True
    if not changed:
        print(f"[INFO] HTTP replay 环境变量已存在: {profile}")
        return
    print(f"[INFO] 配置 HTTP replay 环境变量: {profile}")
    client.update_function_configuration(FunctionName=function_name, Environment={"Variables": env})
    waiter = client.get_waiter("function_updated_v2")
    waiter.wait(FunctionName=function_name)


def parse_log_result(log_result_b64: str) -> dict:
    """从 LogResult 中解析各项指标（逐字段独立匹配，不依赖字段顺序）"""
    try:
        log_str = base64.b64decode(log_result_b64).decode("utf-8")
    except Exception:
        return {}

    metrics = {}

    # 在 REPORT 行中逐字段匹配（AWS 字段顺序不固定）
    m_dur = re.search(r'(?<!Billed )(?<!Init )Duration:\s+([\d.]+)\s+ms', log_str)
    if m_dur:
        metrics["duration_ms"] = float(m_dur.group(1))

    m_billed = re.search(r'Billed Duration:\s+([\d.]+)\s+ms', log_str)
    if m_billed:
        metrics["billed_duration_ms"] = float(m_billed.group(1))

    m_init = re.search(r'Init Duration:\s+([\d.]+)\s+ms', log_str)
    if m_init:
        metrics["init_duration_ms"] = float(m_init.group(1))
        metrics["is_cold_start"] = True
    else:
        metrics["is_cold_start"] = False

    m_mem = re.search(r'Max Memory Used:\s+([\d.]+)\s+MB', log_str)
    if m_mem:
        metrics["max_memory_mb"] = float(m_mem.group(1))

    return metrics


# ---------------------------------------------------------------------------
# 冷启动测量
# ---------------------------------------------------------------------------

def force_cold_start(client, function_name: str, iteration: int) -> None:
    """通过更新配置强制冷启动"""
    current = client.get_function_configuration(FunctionName=function_name)
    env = dict((current.get("Environment") or {}).get("Variables") or {})
    env["COLD_TOKEN"] = str(time.time_ns())
    client.update_function_configuration(
        FunctionName=function_name,
        Environment={"Variables": env},
    )
    waiter = client.get_waiter("function_updated_v2")
    waiter.wait(FunctionName=function_name)


def invoke_and_collect(client, function_name: str, payload: dict) -> dict | None:
    """调用函数并收集指标"""
    e2e_start = time.time()
    try:
        response = client.invoke(
            FunctionName=function_name,
            InvocationType="RequestResponse",
            LogType="Tail",
            Payload=json.dumps(payload),
        )
    except Exception as e:
        print(f"\n[WARN] 调用失败: {e}")
        return None
    e2e_latency_ms = (time.time() - e2e_start) * 1000

    # 解析日志
    log_result = response.get("LogResult")
    metrics = {}
    if log_result:
        metrics = parse_log_result(log_result)
        try:
            log_str = base64.b64decode(log_result).decode("utf-8")
            metrics["http_replay_hits"] = log_str.count("[AUTO_TRIM][HTTP_REPLAY_HIT]")
        except Exception:
            metrics["http_replay_hits"] = None

    # 解析返回 payload
    try:
        resp_payload = json.load(response["Payload"])
    except Exception:
        resp_payload = None

    if response.get("FunctionError"):
        print(f"\n[WARN] 函数执行报错: {response.get('FunctionError')}")
        if resp_payload is not None:
            print(f"[WARN] 返回 payload: {json.dumps(resp_payload, ensure_ascii=False)}")
        return None

    if isinstance(resp_payload, dict):
        if "metrics" in resp_payload:
            app_m = resp_payload["metrics"]
            metrics["app_init_ms"] = app_m.get("InitInterval_ms")
            metrics["app_handler_ms"] = app_m.get("FunctionInterval_ms")
        if "import_time" in resp_payload:
            metrics["app_import_time_s"] = resp_payload["import_time"]

    metrics["e2e_latency_ms"] = e2e_latency_ms
    return metrics


def run_benchmark(client, function_name: str, payload: dict,
                  iterations: int, warm: bool) -> list[dict]:
    """执行测量，直到收集到 N 个有效样本。"""
    results = []
    attempts = 0

    while len(results) < iterations:
        attempts += 1
        print(
            f"\r[INFO] 第 {len(results) + 1}/{iterations} 个有效样本 "
            f"(attempt {attempts}) {'温' if warm else '冷'}启动测试...",
            end="",
            flush=True,
        )

        if warm:
            time.sleep(5)
        else:
            try:
                force_cold_start(client, function_name, attempts)
            except Exception as e:
                print(f"\n[WARN] 强制冷启动失败: {e}")
                continue

        metrics = invoke_and_collect(client, function_name, payload)
        if metrics is None:
            continue

        # 验证冷/温状态
        if not warm and not metrics.get("is_cold_start", False):
            print(f"\n[WARN] attempt {attempts} 未检测到冷启动，丢弃")
            continue

        results.append(metrics)

    print()  # 换行
    return results


# ---------------------------------------------------------------------------
# 统计和输出
# ---------------------------------------------------------------------------

def compute_stats(values: list[float]) -> dict:
    """计算统计量"""
    if not values:
        return {}
    arr = sorted(float(v) for v in values)
    count = len(arr)

    def percentile(p: float) -> float:
        if count == 1:
            return arr[0]
        rank = (count - 1) * p / 100.0
        lo = math.floor(rank)
        hi = math.ceil(rank)
        if lo == hi:
            return arr[int(rank)]
        return arr[lo] * (hi - rank) + arr[hi] * (rank - lo)

    mean = sum(arr) / count
    variance = sum((x - mean) ** 2 for x in arr) / count
    return {
        "mean": mean,
        "std": math.sqrt(variance),
        "median": percentile(50),
        "p50": percentile(50),
        "p90": percentile(90),
        "p95": percentile(95),
        "p99": percentile(99),
        "min": arr[0],
        "max": arr[-1],
        "count": count,
    }


def _fmt_metric(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return f"{float(value):.3f}"
    return str(value)


def raw_csv_row(result: dict, iteration: int, function_name: str, source_log: str) -> dict[str, str]:
    app_import_ms = None
    if result.get("app_import_time_s") is not None:
        app_import_ms = float(result["app_import_time_s"]) * 1000
    return {
        "iteration": str(iteration),
        "init_ms": _fmt_metric(result.get("init_duration_ms")),
        "duration_ms": _fmt_metric(result.get("duration_ms")),
        "billed_duration_ms": _fmt_metric(result.get("billed_duration_ms")),
        "e2e_ms": _fmt_metric(result.get("e2e_latency_ms")),
        "memory_mb": _fmt_metric(result.get("max_memory_mb")),
        "app_init_ms": _fmt_metric(result.get("app_init_ms")),
        "app_handler_ms": _fmt_metric(result.get("app_handler_ms")),
        "app_import_ms": _fmt_metric(app_import_ms),
        "http_replay_hits": _fmt_metric(result.get("http_replay_hits")),
        "is_cold_start": _fmt_metric(result.get("is_cold_start")),
        "function_name": function_name,
        "source_log": source_log,
    }


def write_raw_csv(results: list[dict], function_name: str, log_path: str) -> str:
    csv_path = os.path.splitext(log_path)[0] + ".csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=RAW_CSV_FIELDS)
        writer.writeheader()
        for idx, result in enumerate(results, 1):
            writer.writerow(raw_csv_row(result, idx, function_name, log_path))
    return csv_path


def save_results(results: list[dict], function_name: str, output_dir: str,
                 warm: bool, iterations: int) -> str:
    """将结果写入日志文件"""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(output_dir, f"{function_name}_{timestamp}.log")

    with open(log_path, "w", encoding="utf-8") as f:
        f.write("=" * 30 + " EXPERIMENT METADATA " + "=" * 30 + "\n")
        f.write(f"Function Name:   {function_name}\n")
        f.write(f"Mode:            {'Warm' if warm else 'Cold'} Start\n")
        f.write(f"Start Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Requested:       {iterations}\n")
        f.write(f"Valid Samples:   {len(results)}\n\n")

        # 提取各项指标列表
        init_durations = [r["init_duration_ms"] for r in results if r.get("init_duration_ms") is not None]
        durations = [r["duration_ms"] for r in results if "duration_ms" in r]
        billed_durations = [r["billed_duration_ms"] for r in results if r.get("billed_duration_ms") is not None]
        e2e_latencies = [r["e2e_latency_ms"] for r in results if "e2e_latency_ms" in r]
        mem_used = [r["max_memory_mb"] for r in results if "max_memory_mb" in r]
        app_init = [r["app_init_ms"] for r in results if r.get("app_init_ms") is not None]
        app_handler = [r["app_handler_ms"] for r in results if r.get("app_handler_ms") is not None]
        app_import = [r["app_import_time_s"] * 1000 for r in results if r.get("app_import_time_s") is not None]
        replay_hits = [r["http_replay_hits"] for r in results if r.get("http_replay_hits") is not None]

        f.write("=" * 30 + " STATISTICAL SUMMARY " + "=" * 30 + "\n")

        def write_stats(label: str, values: list[float]):
            if not values:
                return
            stats = compute_stats(values)
            f.write(f"\n{label}:\n")
            f.write(f"  Mean:   {stats['mean']:.3f}\n")
            f.write(f"  Std:    {stats['std']:.3f}\n")
            f.write(f"  P50:    {stats['p50']:.3f}\n")
            f.write(f"  Median: {stats['median']:.3f}\n")
            f.write(f"  P90:    {stats['p90']:.3f}\n")
            f.write(f"  P95:    {stats['p95']:.3f}\n")
            f.write(f"  P99:    {stats['p99']:.3f}\n")
            f.write(f"  Min:    {stats['min']:.3f}\n")
            f.write(f"  Max:    {stats['max']:.3f}\n")

        write_stats("Init Duration (ms) [AWS measured]", init_durations)
        write_stats("Handler Duration (ms) [AWS measured]", durations)
        write_stats("Billed Duration (ms) [AWS measured]", billed_durations)
        write_stats("E2E Latency (ms) [client measured]", e2e_latencies)
        write_stats("Max Memory Used (MB)", mem_used)
        write_stats("App Init Time (ms) [app self-reported]", app_init)
        write_stats("App Handler Time (ms) [app self-reported]", app_handler)
        write_stats("App Import Time (ms) [app self-reported]", app_import)
        if replay_hits:
            f.write("\nHTTP Replay Hits:\n")
            f.write(f"  Total:  {sum(replay_hits):.0f}\n")
            f.write(f"  Mean:   {sum(replay_hits) / len(replay_hits):.3f}\n")

        f.write("\n" + "=" * 30 + " DETAILED INVOCATION LOG " + "=" * 30 + "\n")
        for idx, r in enumerate(results, 1):
            init = r.get("init_duration_ms")
            dur = r.get("duration_ms")
            billed = r.get("billed_duration_ms")
            e2e = r.get("e2e_latency_ms")
            mem = r.get("max_memory_mb")
            app_i = r.get("app_init_ms")
            app_h = r.get("app_handler_ms")
            app_import = r.get("app_import_time_s")
            is_cold = r.get("is_cold_start")
            parts = [
                f"Iter {idx:03d}:",
                f"Init={init:8.2f}ms" if init is not None else "Init=     N/A  ",
                f"Duration={dur:8.2f}ms" if dur is not None else "Duration=     N/A  ",
                f"Billed={billed:8.2f}ms" if billed is not None else "Billed=     N/A  ",
                f"E2E={e2e:8.2f}ms" if e2e is not None else "E2E=     N/A  ",
                f"Mem={mem:.0f}MB" if mem is not None else "Mem=N/A",
                f"Cold={is_cold}" if is_cold is not None else "Cold=N/A",
            ]
            if r.get("http_replay_hits") is not None:
                parts.append(f"ReplayHits={r['http_replay_hits']}")
            if app_i is not None:
                parts.append(f"AppInit={app_i:.2f}ms")
            if app_h is not None:
                parts.append(f"AppHandler={app_h:.2f}ms")
            if app_import is not None:
                parts.append(f"AppImport={app_import * 1000:.2f}ms")
            f.write(" | ".join(parts) + "\n")

    csv_path = write_raw_csv(results, function_name, log_path)
    print(f"[INFO] Raw CSV saved: {csv_path}")
    return log_path


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Docker Lambda 冷启动/温启动测量"
    )
    parser.add_argument("app_or_fn",
                        help="应用名（如 pandas_20260410_aws）或 Lambda 函数名")
    parser.add_argument("-n", "--iterations", type=int, default=100,
                        help="迭代次数 (default: 100)")
    parser.add_argument("--warm", action="store_true",
                        help="温启动模式")
    parser.add_argument("--region", default=DEFAULT_REGION,
                        help=f"AWS 区域 (default: {DEFAULT_REGION})")
    parser.add_argument("--suffix", default="-trimmed",
                        help="函数名后缀，仅当 app_or_fn 为应用名时使用 (default: -trimmed)")
    parser.add_argument("--latest", action="store_true",
                        help="自动查找最新部署的时间戳函数（需要 AWS 凭证）")
    parser.add_argument("--data", default=None,
                        help="手动指定 data.json 路径（用于无法自动匹配的函数名）")
    parser.add_argument("--output-dir", default=DEFAULT_LOG_DIR,
                        help=f"结果输出目录 (default: {DEFAULT_LOG_DIR})")
    parser.add_argument("--http-replay-profile", choices=sorted(HTTP_REPLAY_FIXTURES), default=None,
                        help="为冷启动测量启用指定 HTTP replay profile")

    args = parser.parse_args()

    # 解析函数名
    function_name = resolve_function_name(
        args.app_or_fn, args.suffix.lstrip("-"),
        latest=args.latest, region=args.region,
    )
    print(f"[INFO] 函数名: {function_name}")

    # 加载测试 payload
    if args.data:
        with open(args.data) as f:
            raw = json.load(f)
        if isinstance(raw, dict) and "tests" in raw:
            payload = raw["tests"][0].get("event", raw["tests"][0])
        else:
            payload = raw
        print(f"[INFO] 已加载测试事件: {args.data}")
    else:
        payload = load_test_event(args.app_or_fn)

    # 创建 Lambda client
    client = boto3.client("lambda", region_name=args.region)
    configure_http_replay_env(client, function_name, args.http_replay_profile)

    # 执行测量
    print(f"[INFO] 开始测量: {args.iterations} 次{'温' if args.warm else '冷'}启动")
    results = run_benchmark(client, function_name, payload,
                            args.iterations, args.warm)

    if not results:
        print("[ERROR] 没有有效的测量结果")
        sys.exit(1)

    # 保存结果
    log_path = save_results(results, function_name, args.output_dir,
                            args.warm, args.iterations)

    # 打印摘要
    init_durations = [r["init_duration_ms"] for r in results if r.get("init_duration_ms") is not None]
    durations = [r["duration_ms"] for r in results if "duration_ms" in r]
    billed_durations = [r["billed_duration_ms"] for r in results if r.get("billed_duration_ms") is not None]
    e2e_latencies = [r["e2e_latency_ms"] for r in results if "e2e_latency_ms" in r]
    app_init = [r["app_init_ms"] for r in results if r.get("app_init_ms") is not None]
    app_handler = [r["app_handler_ms"] for r in results if r.get("app_handler_ms") is not None]
    app_import = [r["app_import_time_s"] * 1000 for r in results if r.get("app_import_time_s") is not None]
    replay_hits = [r["http_replay_hits"] for r in results if r.get("http_replay_hits") is not None]

    print(f"\n{'=' * 60}")
    print(f" 测量完成! 有效样本: {len(results)}")
    if init_durations:
        s = compute_stats(init_durations)
        print(f" Init Duration:  mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if durations:
        s = compute_stats(durations)
        print(f" Handler Duration: mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if billed_durations:
        s = compute_stats(billed_durations)
        print(f" Billed Duration:  mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if e2e_latencies:
        s = compute_stats(e2e_latencies)
        print(f" E2E Latency:    mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if app_init:
        s = compute_stats(app_init)
        print(f" App Init:       mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if app_handler:
        s = compute_stats(app_handler)
        print(f" App Handler:    mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if app_import:
        s = compute_stats(app_import)
        print(f" App Import:     mean={s['mean']:.2f}ms  p50={s['p50']:.2f}ms  p90={s['p90']:.2f}ms  p95={s['p95']:.2f}ms  std={s['std']:.2f}ms")
    if replay_hits:
        print(f" HTTP Replay:    total_hits={sum(replay_hits):.0f}  mean_hits={sum(replay_hits) / len(replay_hits):.2f}")
    print(f" 结果保存: {log_path}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
