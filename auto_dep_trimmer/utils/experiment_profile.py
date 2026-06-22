"""Reproducibility metadata and resource snapshots for trimming experiments."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict


_EXCLUDED_DIRS = {
    ".git", ".pytest_cache", ".ruff_cache", "__pycache__", "log", "test_log",
}
_EXCLUDED_SUFFIXES = (".pyc", ".pyo")


def _read_text(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return None


def _read_key_values(path: str, wanted: set[str] | None = None) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    text = _read_text(path)
    if not text:
        return result
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            fields = line.split(None, 1)
            if len(fields) != 2:
                continue
            key, value = fields
        key = key.strip()
        if wanted is not None and key not in wanted:
            continue
        result[key] = value.strip()
    return result


def compute_source_hash(tool_dir: str) -> Dict[str, Any]:
    """Hash the exact copied tool tree while excluding runtime artifacts."""
    digest = hashlib.sha256()
    files = 0
    total_bytes = 0
    for root, dirs, names in os.walk(tool_dir):
        dirs[:] = sorted(d for d in dirs if d not in _EXCLUDED_DIRS)
        for name in sorted(names):
            if name.endswith(_EXCLUDED_SUFFIXES) or name == ".autotrim_build_metadata.json":
                continue
            path = os.path.join(root, name)
            if not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, tool_dir).replace(os.sep, "/")
            try:
                with open(path, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            digest.update(rel.encode("utf-8", errors="surrogateescape"))
            digest.update(b"\0")
            digest.update(data)
            digest.update(b"\0")
            files += 1
            total_bytes += len(data)
    return {"sha256": digest.hexdigest(), "files": files, "bytes": total_bytes}


def _git_metadata(tool_dir: str) -> Dict[str, Any]:
    metadata_path = os.path.join(tool_dir, ".autotrim_build_metadata.json")
    try:
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
        if isinstance(metadata, dict):
            metadata["source"] = "docker-build-context"
            return metadata
    except (OSError, ValueError, TypeError):
        pass
    try:
        commit = subprocess.check_output(
            ["git", "-C", tool_dir, "rev-parse", "HEAD"], text=True,
            stderr=subprocess.DEVNULL, timeout=5,
        ).strip()
        status = subprocess.check_output(
            ["git", "-C", tool_dir, "status", "--porcelain"], text=True,
            stderr=subprocess.DEVNULL, timeout=5,
        )
        return {
            "commit": commit,
            "dirty": bool(status.strip()),
            "status_porcelain": status.splitlines()[:200],
            "source": "local-git",
        }
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None, "source": "unavailable"}


def _cpu_model() -> str | None:
    info = _read_key_values("/proc/cpuinfo", {"model name", "Hardware", "Processor"})
    for key in ("model name", "Hardware", "Processor"):
        if info.get(key):
            return str(info[key])
    return None


def _cgroup_snapshot() -> Dict[str, Any]:
    paths = {
        "cpu_max": "/sys/fs/cgroup/cpu.max",
        "cpu_stat": "/sys/fs/cgroup/cpu.stat",
        "cpuset_cpus_effective": "/sys/fs/cgroup/cpuset.cpus.effective",
        "memory_current": "/sys/fs/cgroup/memory.current",
        "memory_max": "/sys/fs/cgroup/memory.max",
        "memory_stat": "/sys/fs/cgroup/memory.stat",
        "io_stat": "/sys/fs/cgroup/io.stat",
        "v1_cpu_quota_us": "/sys/fs/cgroup/cpu/cpu.cfs_quota_us",
        "v1_cpu_period_us": "/sys/fs/cgroup/cpu/cpu.cfs_period_us",
        "v1_memory_limit": "/sys/fs/cgroup/memory/memory.limit_in_bytes",
    }
    return {key: value for key, path in paths.items() if (value := _read_text(path)) is not None}


def collect_resource_snapshot(target_dir: str) -> Dict[str, Any]:
    meminfo = _read_key_values(
        "/proc/meminfo",
        {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree", "Cached", "Buffers"},
    )
    usage_self = resource.getrusage(resource.RUSAGE_SELF)
    usage_children = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        affinity = sorted(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        affinity = None
    try:
        disk = shutil.disk_usage(target_dir)
        disk_usage = {"total": disk.total, "used": disk.used, "free": disk.free}
    except OSError:
        disk_usage = {}
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "monotonic_sec": time.monotonic(),
        "loadavg": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
        "meminfo": meminfo,
        "cpu_affinity": affinity,
        "cgroup": _cgroup_snapshot(),
        "disk_usage": disk_usage,
        "process_rusage": {
            "self_user_sec": usage_self.ru_utime,
            "self_system_sec": usage_self.ru_stime,
            "self_maxrss_kb": usage_self.ru_maxrss,
            "children_user_sec": usage_children.ru_utime,
            "children_system_sec": usage_children.ru_stime,
            "children_maxrss_kb": usage_children.ru_maxrss,
        },
    }


def _installed_distributions(target_dir: str) -> list[str]:
    try:
        return sorted(name for name in os.listdir(target_dir) if name.endswith(".dist-info"))
    except OSError:
        return []


class ExperimentRecorder:
    def __init__(self, tool_dir: str, target_dir: str, logger) -> None:
        self.tool_dir = os.path.abspath(tool_dir)
        self.target_dir = os.path.abspath(target_dir)
        self.logger = logger
        self.path = os.path.join(self.target_dir, "experiment_profile.json")
        self._started = time.perf_counter()
        self.profile: Dict[str, Any] = {}

    def start(self) -> None:
        self.profile = {
            "schema_version": 1,
            "status": "running",
            "tool": {
                "directory": self.tool_dir,
                "git": _git_metadata(self.tool_dir),
                "source_tree": compute_source_hash(self.tool_dir),
            },
            "runtime": {
                "python": sys.version,
                "executable": sys.executable,
                "platform": platform.platform(),
                "uname": list(platform.uname()),
                "hostname": platform.node(),
                "pid": os.getpid(),
                "cpu_count": os.cpu_count(),
                "cpu_model": _cpu_model(),
            },
            "target_dir": self.target_dir,
            "start": collect_resource_snapshot(self.target_dir),
        }
        self._write()
        git = self.profile["tool"]["git"]
        source = self.profile["tool"]["source_tree"]
        self.logger.info(
            "[EXPERIMENT] commit=%s dirty=%s source_sha256=%s cpu_affinity=%s loadavg=%s",
            git.get("commit"), git.get("dirty"), source.get("sha256"),
            self.profile["start"].get("cpu_affinity"), self.profile["start"].get("loadavg"),
        )

    def finish(self, status: str, artifacts: Dict[str, Any] | None = None, error: str = "") -> None:
        self.profile["status"] = status
        self.profile["duration_sec"] = time.perf_counter() - self._started
        self.profile["end"] = collect_resource_snapshot(self.target_dir)
        self.profile["installed_distributions"] = _installed_distributions(self.target_dir)
        if artifacts:
            self.profile["oracle"] = artifacts.get(
                "experiment_oracle_stats", artifacts.get("oracle_stats", {})
            )
        if error:
            self.profile["error"] = error
        self._write()
        self.logger.info(
            "[EXPERIMENT] status=%s duration_sec=%.3f oracle=%s profile=%s",
            status, self.profile["duration_sec"], self.profile.get("oracle", {}), self.path,
        )

    def _write(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.profile, f, ensure_ascii=False, indent=2, sort_keys=True)
        except OSError as exc:
            self.logger.warning("[EXPERIMENT] failed to write %s: %s", self.path, exc)
