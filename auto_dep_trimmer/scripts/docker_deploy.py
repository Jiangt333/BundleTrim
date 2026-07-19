"""
Docker 镜像方式部署 AWS Lambda（支持 Docker 内瘦身 + 代码回传本地）

用法:
    # 瘦身 + 部署（Docker 内执行瘦身）
    python scripts/docker_deploy.py pandas_20260410_aws

    # 部署 baseline（不瘦身）
    python scripts/docker_deploy.py pandas_20260410_aws --skip-trim
"""

import argparse
import base64
import binascii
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

# 项目根目录（Agent-Slicer/）与当前瘦身工具目录。
# TOOL_DIR must be the directory that contains this script's parent package;
# otherwise variant copies such as auto_dep_trimmer_risk accidentally copy and
# run the original auto_dep_trimmer code inside Docker.
TOOL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(TOOL_DIR)
BENCHMARK_ROOT = os.path.join(REPO_ROOT, "auto_dep_trimmer_benchmark")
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
    "wand": "yum install -y ImageMagick-devel",
}

# 按应用目录名直接映射的 OS 依赖（目录名 → shell 命令）
OS_DEPS_BY_APP = {
    "image-resize": "yum install -y ImageMagick-devel",
    "ffmpeg": "install -m 755 /var/task/ffmpeg/ffmpeg /usr/local/bin/ffmpeg && install -m 755 /var/task/ffmpeg/ffprobe /usr/local/bin/ffprobe",
    "dna-visualization": "yum install -y gcc gcc-c++ zlib-devel libjpeg-turbo-devel freetype-devel lcms2-devel libwebp-devel tcl-devel tk-devel",
    "skimage": "yum install -y gcc gcc-c++ zlib-devel libjpeg-turbo-devel freetype-devel lcms2-devel libwebp-devel openjpeg2-devel libtiff-devel",
    "qiskit-nature": "pip install --only-binary=:all: 'h5py==3.11.0'",
    "tensorflow": "pip install --only-binary=:all: 'numpy==1.26.4' 'h5py==3.11.0' 'optree==0.11.0'",
}


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _docker_cmd(args):
    """返回 docker 命令列表，如果需要则加 sudo 前缀"""
    if _sudo_docker:
        preserve = "AWS_ACCESS_KEY_ID,AWS_SECRET_ACCESS_KEY,AWS_SESSION_TOKEN,AWS_DEFAULT_REGION,AWS_REGION"
        return ["sudo", f"--preserve-env={preserve}"] + args
    return args


_sudo_docker = False

AWS_ENV_KEYS = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_DEFAULT_REGION",
    "AWS_REGION",
)
REQUIRED_S3_AWS_ENV_KEYS = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")
REAL_S3_APPS = {"image-resize", "epub-pdf"}


def load_optional_env_files() -> None:
    """Load local env files without printing secret values."""
    loaded = []
    for name in (".env", "auto_trimmer.env"):
        path = os.path.join(TOOL_DIR, name)
        if not os.path.isfile(path):
            continue
        count = 0
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
                    count += 1
        loaded.append((path, count))
    for path, count in loaded:
        print(f"[INFO] 已加载环境变量文件: {path} (新增 {count} 项，值不打印)")


def aws_env_from_host() -> dict[str, str]:
    """Collect AWS env vars to pass through; never print the values."""
    return {key: os.environ[key] for key in AWS_ENV_KEYS if os.environ.get(key)}


def populate_aws_env_from_default_credentials(region: str) -> bool:
    """Populate missing AWS env vars from the real boto3/AWS CLI credential chain."""
    if all(os.environ.get(key) for key in REQUIRED_S3_AWS_ENV_KEYS):
        return True
    try:
        session = boto3.Session(region_name=region)
        creds = session.get_credentials()
        if creds is None:
            return False
        frozen = creds.get_frozen_credentials()
    except Exception:
        return False
    if not frozen.access_key or not frozen.secret_key:
        return False
    os.environ.setdefault("AWS_ACCESS_KEY_ID", frozen.access_key)
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", frozen.secret_key)
    if frozen.token:
        os.environ.setdefault("AWS_SESSION_TOKEN", frozen.token)
    print("[INFO] 已从 AWS 默认凭证链解析真实凭证并放入当前进程环境（值不打印）")
    return True


def lambda_aws_env_for_app(app_basename: str) -> dict[str, str]:
    # Do not set AWS_* keys in Lambda configuration: they are reserved there.
    # Lambda injects execution-role credentials at runtime; Docker oracle receives
    # host credentials through a temporary env-file.
    return {}


def docker_env_for_trim(trim_flags: str) -> dict[str, str]:
    env = {
        "PYTHONHASHSEED": "0",
        "TRIM_FLAGS": trim_flags,
    }
    for key in AWS_ENV_KEYS:
        value = os.environ.get(key)
        if value:
            env[key] = value
    for key, value in os.environ.items():
        if key.startswith("AUTO_TRIMMER_") and value:
            env[key] = value
    return env


def write_docker_env_file(env: dict[str, str], directory: str) -> str:
    fd, path = tempfile.mkstemp(prefix="autotrim_env_", suffix=".env", dir=directory, text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for key in sorted(env):
            value = env[key]
            if "\n" in value or "\r" in value:
                continue
            f.write(f"{key}={value}\n")
    os.chmod(path, 0o600)
    return path


def final_image_env_cleanup_keys() -> list[str]:
    keys = set(AWS_ENV_KEYS)
    keys.add("TRIM_FLAGS")
    for key in os.environ:
        if key.startswith("AUTO_TRIMMER_"):
            keys.add(key)
    return sorted(keys)


def require_real_s3_env(app_basename: str, region: str | None = None) -> None:
    if app_basename not in REAL_S3_APPS:
        return
    populate_aws_env_from_default_credentials(region or os.environ.get("AWS_DEFAULT_REGION") or DEFAULT_REGION)
    missing = [key for key in REQUIRED_S3_AWS_ENV_KEYS if not os.environ.get(key)]
    if missing:
        print("[ERROR] 当前用例需要真实 S3 访问，已禁止使用占位 S3 凭证。")
        print(f"[ERROR] 缺少 AWS 环境变量: {', '.join(missing)}")
        print(f"[ERROR] 请在 shell 环境或 {os.path.join(TOOL_DIR, '.env')} 中设置真实凭证；临时凭证还需要 AWS_SESSION_TOKEN。")
        sys.exit(1)
    print(f"[INFO] {app_basename} 将使用真实 AWS/S3 环境变量（只透传，不打印、不写入镜像）")


def _image_resize_seed_jpeg() -> bytes:
    # 1x1 JPEG, small but valid enough for Wand/ImageMagick to read and resize.
    return binascii.unhexlify(
        "ffd8ffe000104a46494600010101006000600000ffdb0043000302020302020303030304030304050805050404050a070706080c0a0c0c0b0a0b0b0d0e12100d0e110e0b0b1016101113141515150c0f171816141812141514ffdb00430103040405040509050509140d0b0d141414141414141414141414141414141414141414141414141414141414141414141414141414141414141414141414141414141414ffc00011080001000103012200021101031101ffc4001400010000000000000000000000000000000000000008ffc4001410010000000000000000000000000000000000000000ffda000c03010002110311003f00b2c001ffd9"
    )


def prepare_real_s3_inputs_for_app(app_basename: str, app_dir: str, region: str) -> None:
    if app_basename != "image-resize":
        return
    data_path = os.path.join(app_dir, "data.json")
    try:
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        print(f"[WARN] image-resize S3 输入准备跳过：无法读取 data.json: {exc}")
        return

    keys: set[str] = set()
    tests = data.get("tests") if isinstance(data, dict) else None
    if isinstance(tests, list):
        for item in tests:
            event = item.get("event", item) if isinstance(item, dict) else None
            if isinstance(event, dict):
                key = event.get("key_path", "happyFace.jpg")
                if isinstance(key, str) and key:
                    keys.add(key)
    elif isinstance(data, dict):
        key = data.get("key_path", "happyFace.jpg")
        if isinstance(key, str) and key:
            keys.add(key)
    if not keys:
        keys.add("happyFace.jpg")

    bucket = "serverless-torch-xl"
    client = boto3.client("s3", region_name=region)
    body = _image_resize_seed_jpeg()
    for key in sorted(keys):
        try:
            client.head_object(Bucket=bucket, Key=key)
            print(f"[INFO] image-resize 真实 S3 输入已存在: s3://{bucket}/{key}")
            continue
        except Exception as exc:
            code = str(getattr(exc, "response", {}).get("Error", {}).get("Code", ""))
            if code not in {"404", "NoSuchKey", "NotFound"}:
                print(f"[ERROR] 检查 image-resize S3 输入失败: s3://{bucket}/{key}: {exc}")
                raise
        client.put_object(Bucket=bucket, Key=key, Body=body, ContentType="image/jpeg")
        print(f"[INFO] image-resize 已准备真实 S3 输入: s3://{bucket}/{key}")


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
    """读取 requirements.txt 和应用目录名，匹配已知的系统依赖需求"""
    app_basename = os.path.basename(app_dir.rstrip("/"))
    deps = []

    # 1) 按应用目录名直接匹配
    if app_basename in OS_DEPS_BY_APP:
        deps.append(OS_DEPS_BY_APP[app_basename])

    # 2) 按 requirements.txt 中的包名匹配
    req_path = os.path.join(app_dir, "requirements.txt")
    if os.path.isfile(req_path):
        with open(req_path) as f:
            for line in f:
                pkg = re.split(r"[=<>!~\[]", line.strip())[0].strip().lower()
                if pkg in OS_DEPS_MAP:
                    cmd = OS_DEPS_MAP[pkg]
                    if cmd not in deps:
                        deps.append(cmd)

    if deps:
        combined = " && ".join(deps)
        print(f"[INFO] 检测到系统依赖: {combined}")
        return combined
    return "true"


def app_name_to_function_name(app_name: str, suffix: str, timestamp: str = "") -> str:
    """将应用名转为 Lambda 函数名（下划线→连字符 + 后缀 + 时间戳）"""
    base = app_name.replace('_', '-')
    parts = [base]
    if suffix:
        parts.append(suffix)
    if timestamp:
        parts.append(timestamp)
    return "-".join(parts)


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
    """准备 Docker build context目录，返回 context 根路径

    pip install 在 Docker 内执行，因此只复制应用源文件（lambda.py, data.json,
    requirements.txt, install.py 等），不复制已安装的 Python 包和瘦身中间产物。
    """
    ctx_dir = tempfile.mkdtemp(prefix="agent_slicer_build_")
    print(f"[INFO] 准备 build context: {ctx_dir}")

    # 需要保留的文件模式（应用源文件 + install 脚本 + 少量数据文件）
    # 其余都是 pip 安装的包或瘦身中间产物，Docker 内会重新安装
    _keep_patterns = {
        "lambda.py", "lambda_function.py",
        "data.json", "requirements.txt", "settings.ini",
        "install.py",
        "model.joblib",                 # scikit 模型文件
        "model.txt",                    # lightgbm 模型文件
        "pima-indians-diabetes.csv",    # lightgbm 数据
        "watermark.png",                # ffmpeg 资源
        "hi_chitanda_eru.mp4",          # ffmpeg 资源
        "gene1.txt",                    # dna-visualization 输入
        "gene2.txt",                    # dna-visualization 输入
    }

    # 需要保留的目录（非 pip 包）
    _keep_dir_prefixes = set()
    app_base = os.path.basename(app_dir.rstrip(os.sep))
    if app_base == "ffmpeg":
        # Python dependencies are installed into Docker site-packages now, so
        # the L-TRIM bundled ffmpeg/ binary directory no longer conflicts with
        # a /var/task/ffmpeg Python package.
        _keep_dir_prefixes.add("ffmpeg")
    if app_base == "textblob":
        _keep_dir_prefixes.add("nltk_data")
    if app_base == "spacy":
        _keep_patterns.update({
            "en_core_web_sm-3.7.1-py3-none-any.whl",
            "en_core_web_sm.whl",
            "en_core_web_sm",
            "en_core_web_sm-3.7.1.dist-info",
        })

    app_dst = os.path.join(ctx_dir, "app")
    os.makedirs(app_dst, exist_ok=True)

    # 只复制已知的应用源文件
    for fname in sorted(os.listdir(app_dir)):
        src = os.path.join(app_dir, fname)
        dst = os.path.join(app_dst, fname)
        if fname in _keep_patterns:
            if os.path.isfile(src):
                shutil.copy2(src, dst)
                print(f"  [COPY] {fname}")
            elif os.path.isdir(src):
                shutil.copytree(src, dst, symlinks=False)
                print(f"  [COPY] {fname}/")
        elif os.path.isdir(src) and fname in _keep_dir_prefixes:
            shutil.copytree(src, dst, symlinks=False)
            print(f"  [COPY] {fname}/")
        elif os.path.isdir(src) and not fname.startswith(".") and not fname.endswith(".dist-info") \
                and not fname.endswith(".egg-info") and fname != "__pycache__" \
                and not fname.endswith(".libs") and not fname.endswith(".origbak"):
            # 可能是应用自己的数据目录（非 pip 包）。默认跳过，避免把已安装的
            # pip 包复制进 context；显式需要保留的目录放入 _keep_dir_prefixes。
            pass

    if app_base == "spacy":
        copied_model = _copy_local_spacy_model_into_context(app_dst, app_dir)
        if copied_model:
            print(f"  [COPY] {os.path.basename(copied_model)}")

    print(f"[INFO] 应用源文件已复制到 {app_dst}")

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


def _candidate_local_spacy_model_paths(app_dir: str) -> list[str]:
    direct_candidates = [
        os.path.join(app_dir, "en_core_web_sm-3.7.1-py3-none-any.whl"),
        os.path.join(app_dir, "en_core_web_sm.whl"),
    ]
    candidates = [p for p in direct_candidates if os.path.isfile(p)]

    search_roots = [
        os.path.join(os.path.expanduser("~"), ".cache", "pip"),
        BENCHMARK_ROOT,
    ]
    seen = set(candidates)
    for root in search_roots:
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fname in filenames:
                if fname == "en_core_web_sm-3.7.1-py3-none-any.whl":
                    candidate = os.path.join(dirpath, fname)
                    if candidate not in seen:
                        candidates.append(candidate)
                        seen.add(candidate)
    return candidates


def _copy_local_spacy_model_into_context(app_dst: str, app_dir: str) -> str | None:
    for src in _candidate_local_spacy_model_paths(app_dir):
        dst = os.path.join(app_dst, "en_core_web_sm-3.7.1-py3-none-any.whl")
        shutil.copy2(src, dst)
        return dst
    return None


def build_docker_image(ctx_dir: str, image_tag: str, dockerfile: str,
                       extra_run: str, trim_flags: str = "",
                       app_name: str = "", no_cache: bool = False,
                       build_log_path: str | None = None) -> None:
    """构建 Docker 镜像"""
    cmd = _docker_cmd([
        "docker", "build",
        "-f", dockerfile,
        "-t", image_tag,
        "--build-arg", f"APPDIR=app",
        "--build-arg", f"APPNAME={app_name}",
        "--build-arg", f"EXTRA_RUN={extra_run}",
    ])
    if no_cache:
        cmd.append("--no-cache")
    if trim_flags:
        cmd += ["--build-arg", f"TRIM_FLAGS={trim_flags}"]
    cmd.append(ctx_dir)

    print(f"[INFO] 构建镜像: {image_tag}")
    print(f"[INFO] Dockerfile: {dockerfile}")
    if trim_flags:
        print(f"[INFO] 瘦身参数: {trim_flags}")

    if build_log_path:
        os.makedirs(os.path.dirname(build_log_path), exist_ok=True)
        print(f"[INFO] Docker build 日志: {build_log_path}")
        with open(build_log_path, "w", encoding="utf-8", errors="replace") as logf:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                print(line, end="")
                logf.write(line)
            ret = proc.wait()
        if ret != 0:
            raise subprocess.CalledProcessError(ret, cmd)
    else:
        subprocess.run(cmd, check=True)
    print(f"[INFO] 镜像构建完成: {image_tag}")


def push_to_ecr(image_tag: str, ecr_uri: str, max_attempts: int = 3) -> None:
    """Tag + push 镜像到 ECR（带重试，ECR manifest push 偶发 EOF）"""
    print(f"[INFO] Tag: {image_tag} -> {ecr_uri}")
    subprocess.run(_docker_cmd(["docker", "tag", image_tag, ecr_uri]), check=True)

    print(f"[INFO] Push: {ecr_uri}")
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            subprocess.run(_docker_cmd(["docker", "push", ecr_uri]), check=True)
            print(f"[INFO] Push 完成")
            return
        except subprocess.CalledProcessError as e:
            last_err = e
            if attempt >= max_attempts:
                break
            wait = 5 * attempt
            print(f"[WARN] Push 失败（第 {attempt}/{max_attempts} 次），{wait}s 后重试: {e}")
            time.sleep(wait)
    raise last_err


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


def image_tag_variant(image_tag: str, suffix: str) -> str:
    """Return a sibling image tag, e.g. repo:ts -> repo-suffix:ts."""
    if ":" in image_tag:
        repo, tag = image_tag.rsplit(":", 1)
        return f"{repo}-{suffix}:{tag}"
    return f"{image_tag}-{suffix}"


def prepare_final_build_context(trimmed_task_dir: str) -> str:
    """Build context for the final Lambda image from trimmed app code plus copied site-packages roots."""
    ctx_dir = tempfile.mkdtemp(prefix="agent_slicer_final_")
    app_dst = os.path.join(ctx_dir, "app")
    shutil.copytree(trimmed_task_dir, app_dst, symlinks=False)
    print(f"[INFO] 最终镜像 build context: {ctx_dir}")
    return ctx_dir


def run_trim_container(runner_image_tag: str, output_dir: str, app_basename: str,
                       deploy_ts: str, trim_flags: str = "") -> tuple[int, str, str]:
    """Run trimming in a normal container and keep it for docker commit/copy."""
    log_dir = os.path.join(os.path.dirname(output_dir), "trim_log")
    live_log_dir = os.path.join(log_dir, f"live_{app_basename}_{deploy_ts}")
    os.makedirs(live_log_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    safe_app = re.sub(r"[^A-Za-z0-9_.-]", "_", app_basename)
    container_name = f"autotrim_{safe_app}_{deploy_ts}".replace(":", "_")
    subprocess.run(_docker_cmd(["docker", "rm", "-f", container_name]),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    trim_script = """
set -o pipefail
mkdir -p /host_logs /opt/auto_dep_trimmer/log
cd /opt/auto_dep_trimmer
echo "[AUTO_TRIMMER] live logs: /host_logs"
(
    while [ ! -f "${LAMBDA_TASK_ROOT}/auto_trimmer_steps.log" ]; do sleep 1; done
    tail -n +1 -F "${LAMBDA_TASK_ROOT}/auto_trimmer_steps.log" > /host_logs/auto_trimmer_steps.live.log
) &
steps_tail_pid=$!
set +e
wall_start_ns=$(date +%s%N)
cat > /tmp/run_autotrim_with_timing.py <<'PY'
import os
import resource
import shlex
import subprocess
import sys
import time

cmd = ["python", "-u", "main.py", "--target-dir", os.environ["LAMBDA_TASK_ROOT"]]
cmd.extend(shlex.split(os.environ.get("TRIM_FLAGS", "")))

start = time.monotonic()
proc = subprocess.run(cmd)
elapsed = time.monotonic() - start
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
cpu_total = usage.ru_utime + usage.ru_stime

with open("/host_logs/autotrim_time.txt", "w", encoding="utf-8") as f:
    f.write(f"user_seconds={usage.ru_utime:.6f}\\n")
    f.write(f"system_seconds={usage.ru_stime:.6f}\\n")
    f.write(f"elapsed_seconds={elapsed:.6f}\\n")
    f.write(f"cpu_percent={(cpu_total / elapsed * 100) if elapsed > 0 else 0:.1f}%\\n")
    f.write(f"exit_status={proc.returncode}\\n")

sys.exit(proc.returncode)
PY
PYTHONHASHSEED=0 python -u /tmp/run_autotrim_with_timing.py 2>&1 | tee /host_logs/autotrim_console.log
status=${PIPESTATUS[0]}
wall_end_ns=$(date +%s%N)
wall_seconds=$(awk -v start="${wall_start_ns}" -v end="${wall_end_ns}" 'BEGIN { printf "%.3f", (end - start) / 1000000000 }')
user_seconds=$(awk -F= '$1 == "user_seconds" {print $2}' /host_logs/autotrim_time.txt 2>/dev/null | tail -1)
system_seconds=$(awk -F= '$1 == "system_seconds" {print $2}' /host_logs/autotrim_time.txt 2>/dev/null | tail -1)
cpu_percent=$(awk -F= '$1 == "cpu_percent" {print $2}' /host_logs/autotrim_time.txt 2>/dev/null | tail -1)
elapsed_seconds=$(awk -F= '$1 == "elapsed_seconds" {print $2}' /host_logs/autotrim_time.txt 2>/dev/null | tail -1)
if [ -z "${elapsed_seconds}" ]; then
    elapsed_seconds="${wall_seconds}"
fi
if [ -n "${user_seconds}" ] && [ -n "${system_seconds}" ]; then
    cpu_seconds=$(awk -v user="${user_seconds}" -v sys="${system_seconds}" 'BEGIN { printf "%.3f", user + sys }')
else
    cpu_seconds="N/A"
fi
{
    echo ""
    echo "==== AutoTrimmer Runtime Summary ===="
    echo "Container wall time (seconds): ${wall_seconds}"
    echo "CPU user time (seconds): ${user_seconds:-N/A}"
    echo "CPU system time (seconds): ${system_seconds:-N/A}"
    echo "CPU total time (seconds): ${cpu_seconds}"
    echo "Measured elapsed time (seconds): ${elapsed_seconds:-N/A}"
    echo "CPU percent: ${cpu_percent:-N/A}"
    echo "Timing detail: /host_logs/autotrim_time.txt"
    echo "====================================="
} | tee -a /host_logs/autotrim_console.log
if [ -f "${LAMBDA_TASK_ROOT}/auto_trimmer_steps.log" ]; then
    {
        echo ""
        echo "==== AutoTrimmer Runtime Summary ===="
        echo "Container wall time (seconds): ${wall_seconds}"
        echo "CPU user time (seconds): ${user_seconds:-N/A}"
        echo "CPU system time (seconds): ${system_seconds:-N/A}"
        echo "CPU total time (seconds): ${cpu_seconds}"
        echo "Measured elapsed time (seconds): ${elapsed_seconds:-N/A}"
        echo "CPU percent: ${cpu_percent:-N/A}"
        echo "Timing detail: /host_logs/autotrim_time.txt"
        echo "====================================="
    } >> "${LAMBDA_TASK_ROOT}/auto_trimmer_steps.log"
fi
set -e
kill "${steps_tail_pid}" 2>/dev/null || true
wait "${steps_tail_pid}" 2>/dev/null || true
echo "${status}" > "${LAMBDA_TASK_ROOT}/autotrim_exit_code"
echo "${status}" > /host_logs/autotrim_exit_code
cp /host_logs/autotrim_time.txt "${LAMBDA_TASK_ROOT}/autotrim_time.txt" 2>/dev/null || true
cp "${LAMBDA_TASK_ROOT}/auto_trimmer_steps.log" /host_logs/auto_trimmer_steps.log 2>/dev/null || true
if [ "${status}" -eq 0 ]; then
    if [ -f "${LAMBDA_TASK_ROOT}/lambda_function.py" ]; then
        cp "${LAMBDA_TASK_ROOT}/lambda_function.py" "${LAMBDA_TASK_ROOT}/lambda.py"
        rm -f "${LAMBDA_TASK_ROOT}/lambda_function.py"
    fi
    python - <<'PY'
import json, os
root = os.environ.get("LAMBDA_TASK_ROOT", "/var/task")
data_path = os.path.join(root, "data.json")
try:
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
except Exception:
    data = {}
for case in data.get("tests", []) if isinstance(data, dict) else []:
    event = case.get("event", {}) if isinstance(case, dict) else {}
    if not isinstance(event, dict):
        continue
    local_path = event.get("local_path", "")
    if local_path not in ("", ".", "./"):
        continue
    for key, value in event.items():
        if key.endswith("_name") and isinstance(value, str) and value:
            path = os.path.abspath(os.path.join(root, value))
            if os.path.dirname(path) == root and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
PY
    rm -rf "${LAMBDA_TASK_ROOT}"/*.origbak            "${LAMBDA_TASK_ROOT}"/*/*.origbak            "${LAMBDA_TASK_ROOT}"/*/*/*.origbak            "${LAMBDA_TASK_ROOT}"/.autotrim_*            "${LAMBDA_TASK_ROOT}"/lambda_autotrim_entry.py            "${LAMBDA_TASK_ROOT}"/reachable_library_context.json            /opt/auto_dep_trimmer
else
    echo "[AUTO_TRIMMER] trim failed with exit code ${status}; logs were copied to /host_logs."
fi
exit "${status}"
""".strip()

    require_real_s3_env(app_basename)
    env_file = write_docker_env_file(docker_env_for_trim(trim_flags), live_log_dir)
    cmd = _docker_cmd([
        "docker", "run",
        "--name", container_name,
        "--entrypoint", "/bin/bash",
        "--env-file", env_file,
        "-v", f"{live_log_dir}:/host_logs",
        runner_image_tag,
        "-lc", trim_script,
    ])

    print(f"[INFO] Docker run 瘦身: {runner_image_tag}")
    print(f"[INFO] 实时瘦身日志目录: {live_log_dir}")
    try:
        ret = subprocess.run(cmd, check=False).returncode
    finally:
        try:
            os.remove(env_file)
        except OSError:
            pass

    return ret, live_log_dir, container_name


def commit_trimmed_container(container_name: str, image_tag: str) -> None:
    """Commit the already-trimmed container as the final deployable image."""
    print(f"[INFO] Commit 瘦身后容器为最终镜像: {container_name} -> {image_tag}")
    changes = [
        "--change", 'ENTRYPOINT ["/lambda-entrypoint.sh"]',
        "--change", 'CMD ["lambda.handler"]',
    ]
    for key in final_image_env_cleanup_keys():
        changes.extend(["--change", f"ENV {key}="])
    subprocess.run(
        _docker_cmd([
            "docker", "commit",
            *changes,
            container_name,
            image_tag,
        ]),
        check=True,
    )
    print(f"[INFO] 最终镜像已生成: {image_tag}")


def copy_code_from_container(container_name: str, output_dir: str) -> None:
    """Copy /var/task and trimmed site-packages from a kept trimmed container.

    The trimmed Python libraries live under /var/lang/lib/python3.X/site-packages/
    (per autotrim_library_manifest.json), NOT under /var/task/. Copying only
    /var/task would miss every trimmed dependency — see recovery case for
    ffmpeg-trimmed-20260704-154527.
    """
    print(f"[INFO] 从瘦身容器 {container_name} 回传 /var/task 到本地: {output_dir}")
    os.makedirs(output_dir, exist_ok=True)
    subprocess.run(
        _docker_cmd(["docker", "cp", f"{container_name}:/var/task/.", output_dir]),
        check=True,
    )

    # Reuse the manifest (already copied into output_dir from /var/task) to
    # discover trimmed library paths inside the container's site-packages roots.
    manifest_path = os.path.join(output_dir, "autotrim_library_manifest.json")
    if not os.path.isfile(manifest_path):
        print(f"[WARN] 未找到 autotrim_library_manifest.json，跳过 site-packages 回传")
        print(f"[INFO] 代码已提取到: {output_dir}")
        return

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as e:
        print(f"[WARN] 读取 manifest 失败 ({e})，跳过 site-packages 回传")
        print(f"[INFO] 代码已提取到: {output_dir}")
        return

    # copy_paths is the complete list (libraries + dist-info); fall back to
    # library_paths ∪ dist_info_paths for older manifests.
    copy_paths = manifest.get("copy_paths") or (
        list(manifest.get("library_paths", []))
        + list(manifest.get("dist_info_paths", []))
    )
    site_roots = [r.rstrip("/") for r in manifest.get("site_roots", []) if r]
    if not copy_paths:
        print(f"[INFO] manifest 无库路径，跳过 site-packages 回传")
        print(f"[INFO] 代码已提取到: {output_dir}")
        return

    site_packages_dst = os.path.join(output_dir, "site-packages")
    os.makedirs(site_packages_dst, exist_ok=True)
    copied, missing = 0, 0
    for lib_path in copy_paths:
        lib_path = (lib_path or "").rstrip("/")
        if not lib_path:
            continue
        # Map absolute container path → relative path under site-packages/.
        rel = os.path.basename(lib_path)
        for root in site_roots:
            if lib_path.startswith(root + "/"):
                rel = os.path.relpath(lib_path, root)
                break
        dst = os.path.join(site_packages_dst, rel)
        os.makedirs(os.path.dirname(dst) or site_packages_dst, exist_ok=True)
        try:
            subprocess.run(
                _docker_cmd(["docker", "cp", f"{container_name}:{lib_path}", dst]),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            copied += 1
            print(f"  [COPY] site-packages/{rel}")
        except subprocess.CalledProcessError as e:
            missing += 1
            print(f"  [WARN] 复制失败 {lib_path}: {e.stderr.strip() if e.stderr else e}")

    print(f"[INFO] site-packages 回传完成: 成功 {copied} 个, 失败 {missing} 个")
    print(f"[INFO] 代码已提取到: {output_dir}")


def read_trim_exit_code_from_image(image_tag: str) -> int | None:
    """读取 Dockerfile.trimmed 写入的瘦身退出码；无标记时返回 None。"""
    container_id = subprocess.check_output(
        _docker_cmd(["docker", "create", image_tag]), text=True
    ).strip()
    try:
        with tempfile.TemporaryDirectory(prefix="autotrim_status_") as td:
            dst = os.path.join(td, "autotrim_exit_code")
            ret = subprocess.run(
                _docker_cmd(["docker", "cp", f"{container_id}:/var/task/autotrim_exit_code", dst]),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            if ret.returncode != 0 or not os.path.isfile(dst):
                return None
            raw = open(dst, "r", encoding="utf-8", errors="replace").read().strip()
            try:
                return int(raw)
            except ValueError:
                return None
    finally:
        subprocess.run(_docker_cmd(["docker", "rm", container_id]), capture_output=True)


def fix_output_ownership(output_dir: str) -> None:
    """修复 docker cp 提取文件的所有权。"""
    uid = os.getuid()
    gid = os.getgid()
    cmd = ["chown", "-R", f"{uid}:{gid}", output_dir]
    if _sudo_docker:
        cmd.insert(0, "sudo")
    ret = subprocess.run(cmd, check=False)
    if ret.returncode == 0:
        print(f"[INFO] 文件所有权已修复: {output_dir} (uid={uid}, gid={gid})")
    else:
        print(f"[WARN] 文件所有权修复失败: {output_dir} (cmd={' '.join(cmd)})")


def save_trim_logs(output_dir: str, app_basename: str, deploy_ts: str) -> None:
    """从提取的代码中找到瘦身日志并保存到专用目录"""
    log_dir = os.path.join(os.path.dirname(output_dir), "trim_log")
    os.makedirs(log_dir, exist_ok=True)

    saved = []
    for fname in sorted(os.listdir(output_dir)):
        src = os.path.join(output_dir, fname)
        if not os.path.isfile(src):
            continue
        if fname.startswith("trim_") and fname.endswith(".log"):
            dst = os.path.join(log_dir, f"{app_basename}_{deploy_ts}_{fname}")
            shutil.copy2(src, dst)
            saved.append(dst)
        elif fname == "auto_trimmer_steps.log":
            dst = os.path.join(log_dir, f"{app_basename}_{deploy_ts}_steps.log")
            shutil.copy2(src, dst)
            saved.append(dst)
        elif fname == "autotrim_time.txt":
            dst = os.path.join(log_dir, f"{app_basename}_{deploy_ts}_autotrim_time.txt")
            shutil.copy2(src, dst)
            saved.append(dst)

    if saved:
        print(f"[INFO] 瘦身日志已保存:")
        for p in saved:
            print(f"  {p}")
    else:
        print("[WARN] 未找到瘦身日志文件")


# ---------------------------------------------------------------------------
# Lambda 创建/更新
# ---------------------------------------------------------------------------

import boto3


def create_or_update_lambda(client, function_name: str, ecr_uri: str,
                            role: str, timeout: int, memory: int,
                            ephemeral: int,
                            environment_variables: dict[str, str] | None = None) -> None:
    """创建或更新 Lambda 函数（Docker 镜像方式）"""
    env_config = ({"Variables": environment_variables} if environment_variables else None)
    try:
        client.get_function(FunctionName=function_name)
        print(f"[INFO] 函数已存在，更新代码: {function_name}")
        client.update_function_code(
            FunctionName=function_name,
            ImageUri=ecr_uri,
        )
        waiter = client.get_waiter("function_updated_v2")
        waiter.wait(FunctionName=function_name)
        if env_config is not None:
            print(f"[INFO] 更新 Lambda 环境变量: {', '.join(environment_variables.keys())} (值不打印)")
            client.update_function_configuration(
                FunctionName=function_name,
                Environment=env_config,
            )
            waiter.wait(FunctionName=function_name)
        print(f"[INFO] 函数更新完成")
    except client.exceptions.ResourceNotFoundException:
        print(f"[INFO] 函数不存在，创建: {function_name}")
        create_kwargs = dict(
            FunctionName=function_name,
            PackageType="Image",
            Code={"ImageUri": ecr_uri},
            Role=role,
            Timeout=timeout,
            MemorySize=memory,
            EphemeralStorage={"Size": ephemeral},
            Architectures=["x86_64"],
        )
        if env_config is not None:
            print(f"[INFO] 创建 Lambda 时设置环境变量: {', '.join(environment_variables.keys())} (值不打印)")
            create_kwargs["Environment"] = env_config
        client.create_function(**create_kwargs)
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


def run_coldstart_benchmark(
    function_name: str,
    app_dir: str,
    region: str,
    iterations: int = 100,
    data_path: str | None = None,
    output_dir: str | None = None,
) -> str:
    """部署后自动执行冷启动 benchmark，返回结果输出目录。"""
    bench_script = os.path.join(TOOL_DIR, "scripts", "docker_coldstart_bench.py")
    if not os.path.isfile(bench_script):
        raise FileNotFoundError(f"冷启动 benchmark 脚本不存在: {bench_script}")

    if data_path is None:
        data_path = os.path.join(app_dir, "data.json")
    if not os.path.isfile(data_path):
        raise FileNotFoundError(f"冷启动测试用例不存在: {data_path}")

    if output_dir is None:
        output_dir = app_dir

    cmd = [
        sys.executable,
        bench_script,
        function_name,
        "-n",
        str(iterations),
        "--region",
        region,
        "--data",
        data_path,
        "--output-dir",
        output_dir,
    ]

    print("[INFO] 开始部署后冷启动 benchmark:")
    print("       " + " ".join(cmd))
    subprocess.run(cmd, check=True)
    return output_dir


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
    parser.add_argument("--skip-local-copy", action="store_true",
                        help="跳过将瘦身后代码从镜像回传到本地（节省磁盘空间）")
    parser.add_argument("--sudo", action="store_true",
                        help="Docker 命令前加 sudo")
    parser.add_argument("--no-cache", action="store_true",
                        help="docker build --no-cache，忽略所有层缓存")
    parser.add_argument("--skip-coldstart-bench", action="store_true",
                        help="部署后跳过冷启动 benchmark")
    parser.add_argument("--coldstart-iterations", type=int, default=100,
                        help="部署后冷启动 benchmark 次数 (default: 100)")
    parser.add_argument("--coldstart-data", default=None,
                        help="部署后冷启动 benchmark 使用的 data.json 路径 (default: 应用目录/data.json)")
    parser.add_argument("--coldstart-output-dir", default=None,
                        help="部署后冷启动 benchmark 结果输出目录 (default: 本次部署输出目录)")

    args = parser.parse_args()

    load_optional_env_files()
    os.environ.setdefault("AWS_DEFAULT_REGION", args.region)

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
        trim_flags = ""
        include_tool = True

    # 1. 解析应用目录
    app_dir = resolve_app_dir(args.app_name)
    app_basename = os.path.basename(app_dir.rstrip("/"))
    require_real_s3_env(app_basename, args.region)
    prepare_real_s3_inputs_for_app(app_basename, app_dir, args.region)

    # 2. 确定 Lambda 函数名和镜像标签（含部署时间戳）
    deploy_ts = time.strftime("%Y%m%d-%H%M%S")
    function_name = app_name_to_function_name(app_basename, suffix, deploy_ts)
    ecr_repo_base = app_name_to_function_name(app_basename, suffix)
    image_tag = f"{ecr_repo_base.lower()}:{deploy_ts}"
    print(f"[INFO] 函数名: {function_name}")
    print(f"[INFO] 镜像标签: {image_tag}")

    # 3. 确定 local output 目录（与 AWS 函数名同格式：app-suffix-timestamp）
    if args.output_dir:
        output_dir = args.output_dir
    else:
        dir_name = app_name_to_function_name(app_basename, suffix, deploy_ts)
        output_dir = os.path.join(os.path.dirname(app_dir), dir_name)

    # 4. 准备 Docker build context
    ctx_dir = prepare_build_context(app_dir, include_tool)
    build_log_path = None
    if not args.skip_trim:
        build_log_dir = os.path.join(os.path.dirname(output_dir), "trim_log")
        build_log_path = os.path.join(build_log_dir, f"{app_basename}_{deploy_ts}_docker_build.log")

    final_ctx_dir = None
    trim_container_name = None
    live_log_dir = None
    try:
        # 5. 检测系统依赖
        extra_run = detect_os_deps(app_dir)

        if args.skip_trim:
            # 6. baseline 仍然直接构建最终镜像。
            build_docker_image(ctx_dir, image_tag, dockerfile, extra_run, trim_flags,
                               app_name=app_basename, no_cache=args.no_cache,
                               build_log_path=build_log_path)
        else:
            # 6. trim 模式：只构建一个镜像；容器内瘦身后 commit 回同一个 image_tag。
            try:
                build_docker_image(ctx_dir, image_tag, dockerfile, extra_run, trim_flags,
                                   app_name=app_basename, no_cache=args.no_cache,
                                   build_log_path=build_log_path)
            except subprocess.CalledProcessError:
                print("\n" + "=" * 60)
                print("[ERROR] Docker 镜像构建失败，跳过部署。")
                if build_log_path:
                    print(f"[ERROR] Docker build 日志已保存: {build_log_path}")
                print("=" * 60)
                raise

            trim_exit_code, live_log_dir, trim_container_name = run_trim_container(
                image_tag, output_dir, app_basename, deploy_ts, trim_flags
            )
            fix_output_ownership(live_log_dir)

            if trim_exit_code != 0:
                print("\n" + "=" * 60)
                print(f"[ERROR] Docker run 瘦身失败 (exit={trim_exit_code})，已回传日志到本地。")
                if build_log_path:
                    print(f"[ERROR] Docker build 日志: {build_log_path}")
                print(f"[ERROR] 实时瘦身日志目录: {live_log_dir}")
                print("[ERROR] 已跳过 ECR push 和 Lambda 部署。")
                print("=" * 60)
                raise SystemExit(trim_exit_code)

            commit_trimmed_container(trim_container_name, image_tag)

        # 7. baseline 可直接回传镜像内容；trim 模式延后到部署和冷启动 benchmark 后回传。
        if args.skip_trim:
            if not args.skip_local_copy:
                copy_code_from_image(image_tag, output_dir)
                fix_output_ownership(output_dir)
            else:
                print("[INFO] 跳过本地代码回传 (--skip-local-copy)")

        # 9. 获取 AWS 账号 ID 并推送 ECR
        aws_id = get_aws_id(args.region)
        ecr_repo = ecr_repo_base.lower()
        ecr_tagged_uri = f"{aws_id}.dkr.ecr.{args.region}.amazonaws.com/{ecr_repo}:{deploy_ts}"
        ecr_latest_uri = f"{aws_id}.dkr.ecr.{args.region}.amazonaws.com/{ecr_repo}:latest"

        ecr_login(aws_id, args.region)
        ensure_ecr_repo(ecr_repo, args.region)
        push_to_ecr(image_tag, ecr_tagged_uri)
        push_to_ecr(image_tag, ecr_latest_uri)

        # 10. 创建/更新 Lambda 函数
        client = boto3.client("lambda", region_name=args.region)
        create_or_update_lambda(client, function_name, ecr_tagged_uri,
                                args.role, args.timeout, args.memory, args.ephemeral,
                                lambda_aws_env_for_app(app_basename))

        # 11. 验证调用
        test_event = load_first_test_event(app_dir)
        invoke_once(client, function_name, test_event)

        # 12. 部署后自动执行冷启动 benchmark
        coldstart_log_dir = None
        if args.skip_coldstart_bench:
            print("[INFO] 跳过部署后冷启动 benchmark (--skip-coldstart-bench)")
        else:
            coldstart_log_dir = run_coldstart_benchmark(
                function_name=function_name,
                app_dir=app_dir,
                region=args.region,
                iterations=args.coldstart_iterations,
                data_path=args.coldstart_data,
                output_dir=args.coldstart_output_dir or output_dir,
            )

        if (not args.skip_trim) and (not args.skip_local_copy) and trim_container_name:
            copy_code_from_container(trim_container_name, output_dir)
            fix_output_ownership(output_dir)
            save_trim_logs(output_dir, app_basename, deploy_ts)
        elif (not args.skip_trim) and args.skip_local_copy:
            print("[INFO] 跳过本地代码回传 (--skip-local-copy)")

        print("\n" + "=" * 60)
        print(f" 部署完成!")
        print(f" 函数名:  {function_name}")
        print(f" 镜像:    {ecr_tagged_uri}")
        print(f" 本地代码: {output_dir}")
        if coldstart_log_dir:
            print(f" 冷启动日志: {coldstart_log_dir}")
        print("=" * 60)

    finally:
        if not args.keep_buildctx:
            print(f"[INFO] 清理 build context: {ctx_dir}")
            shutil.rmtree(ctx_dir, ignore_errors=True)
            if final_ctx_dir:
                print(f"[INFO] 清理 final build context: {final_ctx_dir}")
                shutil.rmtree(final_ctx_dir, ignore_errors=True)
            if trim_container_name:
                print(f"[INFO] 清理瘦身容器: {trim_container_name}")
                subprocess.run(_docker_cmd(["docker", "rm", trim_container_name]), capture_output=True)


if __name__ == "__main__":
    main()
