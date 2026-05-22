"""
Docker 镜像方式部署 AWS Lambda（支持 Docker 内瘦身 + 代码回传本地）

用法:
    # 瘦身 + 部署（Docker 内执行瘦身）
    python scripts/docker_deploy.py pandas_20260410_aws

    # 部署 baseline（不瘦身）
    python scripts/docker_deploy.py pandas_20260410_aws --skip-trim

    # LLM 辅助瘦身 + 部署
    python scripts/docker_deploy.py pandas_20260410_aws --with-llm
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

# 项目根目录（Agent-Slicer/）
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCHMARK_ROOT = os.path.join(REPO_ROOT, "auto_dep_trimmer_benchmark")
TOOL_DIR = os.path.join(REPO_ROOT, "auto_dep_trimmer")
DOCKER_DIR = os.path.join(TOOL_DIR, "docker")

DEFAULT_REGION = "us-east-1"
DEFAULT_ROLE = "arn:aws:iam::504710517055:role/service-role/myLambdaFunction-role-1gsy8x5b"
DEFAULT_MEMORY = 3008
DEFAULT_TIMEOUT = 120
DEFAULT_EPHEMERAL = 5120

# 系统 OS 依赖映射（按 requirements.txt 中的包名匹配）
OS_DEPS_MAP = {
    "python-snappy": "yum install -y snappy-devel gcc",
    "lightgbm": "yum install -y gcc gcc-c++ libgomp",
    "image-resize": "yum install -y ImageMagick-devel",
}


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _docker_cmd(args):
    """返回 docker 命令列表，如果需要则加 sudo 前缀"""
    if _sudo_docker:
        return ["sudo"] + args
    return args


_sudo_docker = False


def resolve_app_dir(app_name: str) -> str:
    """将应用名解析为基准目录的绝对路径"""
    # 如果已经是绝对路径且存在
    if os.path.isabs(app_name) and os.path.isdir(app_name):
        app_dir = app_name
    else:
        app_dir = os.path.join(BENCHMARK_ROOT, app_name)

    if not os.path.isdir(app_dir):
        print(f"[ERROR] 目录不存在: {app_dir}")
        sys.exit(1)
    if not os.path.isfile(os.path.join(app_dir, "lambda.py")):
        print(f"[ERROR] 目录中缺少 lambda.py: {app_dir}")
        sys.exit(1)
    if not os.path.isfile(os.path.join(app_dir, "data.json")):
        print(f"[ERROR] 目录中缺少 data.json: {app_dir}")
        sys.exit(1)

    print(f"[INFO] 应用目录: {app_dir}")
    return app_dir


def get_aws_id(region: str) -> str:
    """调用 aws sts get-caller-identity 获取 AWS 账号 ID"""
    try:
        output = subprocess.check_output(
            ["aws", "sts", "get-caller-identity", "--output", "json",
             "--region", region],
            stderr=subprocess.DEVNULL,
        ).decode()
        aws_id = json.loads(output)["Account"]
        print(f"[INFO] AWS Account ID: {aws_id}")
        return aws_id
    except Exception:
        print("[ERROR] 无法获取 AWS 账号 ID，请检查 aws configure")
        sys.exit(1)


def ecr_login(aws_id: str, region: str) -> None:
    """Docker login 到 ECR"""
    ecr_uri = f"{aws_id}.dkr.ecr.{region}.amazonaws.com"
    print(f"[INFO] Docker login ECR: {ecr_uri}")
    sudo = "sudo " if _sudo_docker else ""
    subprocess.run(
        f"aws ecr get-login-password --region {region} | "
        f"{sudo}docker login --username AWS --password-stdin {ecr_uri}",
        shell=True, check=True,
    )


def ensure_ecr_repo(repo_name: str, region: str) -> None:
    """确保 ECR 仓库存在（已存在则忽略）"""
    print(f"[INFO] 确保 ECR 仓库存在: {repo_name}")
    subprocess.run(
        ["aws", "ecr", "create-repository",
         "--repository-name", repo_name,
         "--region", region,
         "--image-scanning-configuration", "scanOnPush=true",
         "--image-tag-mutability", "MUTABLE"],
        capture_output=True,  # 已存在时不报错
    )


def detect_os_deps(app_dir: str) -> str:
    """读取 requirements.txt，匹配已知的系统依赖需求"""
    req_path = os.path.join(app_dir, "requirements.txt")
    if not os.path.isfile(req_path):
        return "true"

    deps = []
    with open(req_path) as f:
        for line in f:
            pkg = re.split(r"[=<>!~\[]", line.strip())[0].strip().lower()
            if pkg in OS_DEPS_MAP:
                deps.append(OS_DEPS_MAP[pkg])

    if deps:
        combined = " && ".join(deps)
        print(f"[INFO] 检测到系统依赖: {combined}")
        return combined
    return "true"


def app_name_to_function_name(app_name: str, suffix: str) -> str:
    """将应用名转为 Lambda 函数名（下划线→连字符 + 后缀）"""
    base = app_name.replace('_', '-')
    if suffix:
        return f"{base}-{suffix}"
    return base


def load_first_test_event(app_dir: str) -> dict:
    """从 data.json 加载第一个测试事件"""
    data_path = os.path.join(app_dir, "data.json")
    with open(data_path) as f:
        raw = json.load(f)
    if isinstance(raw, dict) and "tests" in raw:
        first = raw["tests"][0]
        return first.get("event", first)
    return raw


def parse_log_result(log_result_b64: str) -> dict:
    """从 LogResult 中解析各项指标（逐字段独立匹配，不依赖字段顺序）"""
    try:
        log_str = base64.b64decode(log_result_b64).decode("utf-8")
    except Exception:
        return {}

    metrics = {}

    m_dur = re.search(r'(?<!Billed )(?<!Init )Duration:\s+([\d.]+)\s+ms', log_str)
    if m_dur:
        metrics["duration_ms"] = float(m_dur.group(1))

    m_billed = re.search(r'Billed Duration:\s+([\d.]+)\s+ms', log_str)
    if m_billed:
        metrics["billed_duration_ms"] = float(m_billed.group(1))

    m_init = re.search(r'Init Duration:\s+([\d.]+)\s+ms', log_str)
    if m_init:
        metrics["init_duration_ms"] = float(m_init.group(1))

    m_mem = re.search(r'Max Memory Used:\s+([\d.]+)\s+MB', log_str)
    if m_mem:
        metrics["max_memory_mb"] = float(m_mem.group(1))

    return metrics


# ---------------------------------------------------------------------------
# Docker build & push
# ---------------------------------------------------------------------------

def prepare_build_context(app_dir: str, include_tool: bool) -> str:
    """准备 Docker build context目录，返回 context 根路径"""
    ctx_dir = tempfile.mkdtemp(prefix="agent_slicer_build_")
    print(f"[INFO] 准备 build context: {ctx_dir}")

    # 复制应用代码
    app_dst = os.path.join(ctx_dir, "app")
    print(f"[INFO] 复制应用代码到 {app_dst} ...")
    shutil.copytree(app_dir, app_dst, symlinks=False)

    # 复制瘦身工具（仅 trimmed 模式需要）
    if include_tool:
        tool_dst = os.path.join(ctx_dir, "auto_dep_trimmer")
        print(f"[INFO] 复制瘦身工具到 {tool_dst} ...")
        shutil.copytree(TOOL_DIR, tool_dst, symlinks=False,
                        ignore=shutil.ignore_patterns(
                            "__pycache__", "*.pyc", ".env",
                            "log", "test_log", "tests",
                            "benchmark", "*.egg-info",
                        ))

    return ctx_dir


def build_docker_image(ctx_dir: str, image_tag: str, dockerfile: str,
                       extra_run: str, trim_flags: str = "") -> None:
    """构建 Docker 镜像"""
    cmd = _docker_cmd([
        "docker", "build",
        "-f", dockerfile,
        "-t", image_tag,
        "--build-arg", f"APPDIR=app",
        "--build-arg", f"EXTRA_RUN={extra_run}",
    ])
    if trim_flags:
        cmd += ["--build-arg", f"TRIM_FLAGS={trim_flags}"]
    cmd.append(ctx_dir)

    print(f"[INFO] 构建镜像: {image_tag}")
    print(f"[INFO] Dockerfile: {dockerfile}")
    if trim_flags:
        print(f"[INFO] 瘦身参数: {trim_flags}")

    subprocess.run(cmd, check=True)
    print(f"[INFO] 镜像构建完成: {image_tag}")


def push_to_ecr(image_tag: str, ecr_uri: str) -> None:
    """Tag + push 镜像到 ECR"""
    print(f"[INFO] Tag: {image_tag} -> {ecr_uri}")
    subprocess.run(_docker_cmd(["docker", "tag", image_tag, ecr_uri]), check=True)

    print(f"[INFO] Push: {ecr_uri}")
    subprocess.run(_docker_cmd(["docker", "push", ecr_uri]), check=True)
    print(f"[INFO] Push 完成")


# ---------------------------------------------------------------------------
# 代码回传本地
# ---------------------------------------------------------------------------

def copy_code_from_image(image_tag: str, output_dir: str) -> None:
    """从 Docker 镜像中提取瘦身后的代码到本地目录"""
    print(f"[INFO] 从镜像 {image_tag} 提取代码到本地: {output_dir}")

    # 创建临时容器
    container_id = subprocess.check_output(
        _docker_cmd(["docker", "create", image_tag]), text=True
    ).strip()

    try:
        os.makedirs(output_dir, exist_ok=True)
        subprocess.run(
            _docker_cmd(["docker", "cp", f"{container_id}:/var/task/.", output_dir]),
            check=True,
        )
        print(f"[INFO] 代码已提取到: {output_dir}")
    finally:
        subprocess.run(_docker_cmd(["docker", "rm", container_id]), capture_output=True)


# ---------------------------------------------------------------------------
# Lambda 创建/更新
# ---------------------------------------------------------------------------

import boto3


def create_or_update_lambda(client, function_name: str, ecr_uri: str,
                            role: str, timeout: int, memory: int,
                            ephemeral: int) -> None:
    """创建或更新 Lambda 函数（Docker 镜像方式）"""
    try:
        client.get_function(FunctionName=function_name)
        print(f"[INFO] 函数已存在，更新代码: {function_name}")
        client.update_function_code(
            FunctionName=function_name,
            ImageUri=ecr_uri,
        )
        waiter = client.get_waiter("function_updated_v2")
        waiter.wait(FunctionName=function_name)
        print(f"[INFO] 函数更新完成")
    except client.exceptions.ResourceNotFoundException:
        print(f"[INFO] 函数不存在，创建: {function_name}")
        client.create_function(
            FunctionName=function_name,
            PackageType="Image",
            Code={"ImageUri": ecr_uri},
            Role=role,
            Timeout=timeout,
            MemorySize=memory,
            EphemeralStorage={"Size": ephemeral},
            Architectures=["x86_64"],
        )
        # 等待函数就绪
        print("[INFO] 等待函数就绪...")
        waiter = client.get_waiter("function_active_v2")
        waiter.wait(FunctionName=function_name)
        print(f"[INFO] 函数创建完成")


def invoke_once(client, function_name: str, payload: dict) -> dict:
    """调用函数一次，验证部署并返回指标"""
    print(f"[INFO] 验证调用: {function_name}")
    try:
        response = client.invoke(
            FunctionName=function_name,
            InvocationType="RequestResponse",
            LogType="Tail",
            Payload=json.dumps(payload),
        )
        metrics = parse_log_result(response.get("LogResult", ""))

        # 解析返回 payload
        response_payload = json.load(response["Payload"])
        if "metrics" in response_payload:
            app_metrics = response_payload["metrics"]
            metrics["app_init_ms"] = app_metrics.get("InitInterval_ms")
            metrics["app_handler_ms"] = app_metrics.get("FunctionInterval_ms")

        print(f"[INFO] 验证调用结果:")
        print(f"  Init Duration:     {metrics.get('init_duration_ms', 'N/A')} ms")
        print(f"  Handler Duration:  {metrics.get('duration_ms', 'N/A')} ms")
        print(f"  Max Memory Used:   {metrics.get('max_memory_mb', 'N/A')} MB")
        if "app_init_ms" in metrics:
            print(f"  App Import Time:   {metrics['app_init_ms']:.2f} ms")
        return metrics
    except Exception as e:
        print(f"[WARN] 验证调用失败: {e}")
        return {}


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Docker 镜像方式部署 AWS Lambda（支持 Docker 内瘦身 + 代码回传本地）"
    )
    parser.add_argument("app_name", help="应用名（如 pandas_20260410_aws）或绝对路径")
    parser.add_argument("--skip-trim", action="store_true",
                        help="跳过瘦身，部署原始版（baseline）")
    parser.add_argument("--with-llm", action="store_true",
                        help="LLM 辅助瘦身")
    parser.add_argument("--with-llm-contract", action="store_true",
                        help="两阶段契约流瘦身")
    parser.add_argument("--region", default=DEFAULT_REGION,
                        help=f"AWS 区域 (default: {DEFAULT_REGION})")
    parser.add_argument("--role", default=DEFAULT_ROLE,
                        help="IAM Role ARN")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY,
                        help=f"Lambda 内存 MB (default: {DEFAULT_MEMORY})")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help=f"Lambda 超时秒 (default: {DEFAULT_TIMEOUT})")
    parser.add_argument("--ephemeral", type=int, default=DEFAULT_EPHEMERAL,
                        help=f"临时存储 MB (default: {DEFAULT_EPHEMERAL})")
    parser.add_argument("--suffix", default=None,
                        help="函数名后缀 (default: 自动根据 --skip-trim 选择)")
    parser.add_argument("--output-dir", default=None,
                        help="瘦身后代码本地输出目录 (default: <benchmark>/<app>_trimmed 或 <app>_baseline)")
    parser.add_argument("--keep-buildctx", action="store_true",
                        help="保留 Docker build context 目录")
    parser.add_argument("--sudo", action="store_true",
                        help="Docker 命令前加 sudo")

    args = parser.parse_args()

    global _sudo_docker
    _sudo_docker = args.sudo

    # 确定后缀和 Dockerfile
    if args.skip_trim:
        suffix = args.suffix  # None = 无后缀
        dockerfile = os.path.join(DOCKER_DIR, "Dockerfile.baseline")
        trim_flags = ""
        include_tool = False
    else:
        suffix = args.suffix or "trimmed"  # trim 模式默认后缀为 "trimmed"
        dockerfile = os.path.join(DOCKER_DIR, "Dockerfile.trimmed")
        # 组装瘦身参数
        flags = []
        if args.with_llm:
            flags.append("--with-llm")
        if args.with_llm_contract:
            flags.append("--with-llm-contract")
        trim_flags = " ".join(flags)
        include_tool = True

    # 1. 解析应用目录
    app_dir = resolve_app_dir(args.app_name)
    app_basename = os.path.basename(app_dir.rstrip("/"))

    # 2. 确定 Lambda 函数名和镜像标签
    function_name = app_name_to_function_name(app_basename, suffix)
    image_tag = f"{app_basename.lower()}:{suffix.lower()}" if suffix else f"{app_basename.lower()}:latest"
    print(f"[INFO] 函数名: {function_name}")
    print(f"[INFO] 镜像标签: {image_tag}")

    # 3. 确定 local output 目录
    if args.output_dir:
        output_dir = args.output_dir
    else:
        output_dir = os.path.join(os.path.dirname(app_dir), f"{app_basename}_{suffix}" if suffix else app_basename)

    # 4. 准备 Docker build context
    ctx_dir = prepare_build_context(app_dir, include_tool)

    try:
        # 5. 检测系统依赖
        extra_run = detect_os_deps(app_dir)

        # 6. 构建 Docker 镜像（瘦身在 Docker 内执行）
        build_docker_image(ctx_dir, image_tag, dockerfile, extra_run, trim_flags)

        # 7. 代码回传本地（从镜像中提取瘦身后的代码）
        copy_code_from_image(image_tag, output_dir)

        # 8. 获取 AWS 账号 ID 并推送 ECR
        aws_id = get_aws_id(args.region)
        ecr_repo = function_name.lower()
        ecr_uri = f"{aws_id}.dkr.ecr.{args.region}.amazonaws.com/{ecr_repo}:latest"

        ecr_login(aws_id, args.region)
        ensure_ecr_repo(ecr_repo, args.region)
        push_to_ecr(image_tag, ecr_uri)

        # 9. 创建/更新 Lambda 函数
        client = boto3.client("lambda", region_name=args.region)
        create_or_update_lambda(client, function_name, ecr_uri,
                                args.role, args.timeout, args.memory, args.ephemeral)

        # 10. 验证调用
        test_event = load_first_test_event(app_dir)
        invoke_once(client, function_name, test_event)

        print("\n" + "=" * 60)
        print(f" 部署完成!")
        print(f" 函数名:  {function_name}")
        print(f" 镜像:    {ecr_uri}")
        print(f" 本地代码: {output_dir}")
        print("=" * 60)

    finally:
        if not args.keep_buildctx:
            print(f"[INFO] 清理 build context: {ctx_dir}")
            shutil.rmtree(ctx_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
