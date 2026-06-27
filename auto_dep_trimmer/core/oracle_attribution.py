from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Callable, Optional


@dataclass(frozen=True)
class OracleFrame:
    file: str
    line: int
    func: str
    source_line: str
    module: Optional[str]
    in_library: bool
    is_target: bool
    index: int


@dataclass(frozen=True)
class OracleFailureHint:
    kind: str
    exception_type: str
    missing_name: Optional[str]
    provider_module: Optional[str]
    nearest_frame: Optional[OracleFrame]
    consumer_frame: Optional[OracleFrame]
    confidence: str
    raw_message: str


_FRAME_RE = re.compile(r'^\s*File "([^"]+)", line (\d+), in ([^\n]+)\s*$')
_EXCEPTION_RE = re.compile(
    r"^\s*(?P<etype>[A-Za-z_][A-Za-z0-9_\.]*(?:Error|Exception|Warning)):\s*(?P<msg>.*)$"
)


def _is_noise_file(path: str) -> bool:
    return (
        not path
        or path.startswith("<frozen ")
        or path.startswith("<")
        or "importlib._bootstrap" in path
        or path.endswith("runpy.py")
    )


def _is_in_roots(path: str, roots: list[str]) -> bool:
    if not path or _is_noise_file(path):
        return False
    apath = os.path.abspath(path)
    for root in roots:
        root_abs = os.path.abspath(root)
        if apath == root_abs or apath.startswith(root_abs + os.sep):
            return True
    return False


def _frame_source(lines: list[str], frame_line_index: int) -> str:
    if frame_line_index + 1 >= len(lines):
        return ""
    source = lines[frame_line_index + 1].rstrip("\n")
    stripped = source.strip()
    if not stripped or stripped.startswith("File ") or stripped.startswith("Traceback"):
        return ""
    if _EXCEPTION_RE.match(stripped):
        return ""
    return stripped


def _parse_exception_line(line: str) -> tuple[str, str, str | None, str | None]:
    match = _EXCEPTION_RE.match(line.strip())
    if not match:
        return "unknown", "", None, None

    etype = match.group("etype").rsplit(".", 1)[-1]
    message = match.group("msg") or ""
    kind = "unknown"
    provider = None
    missing = None

    if etype == "ImportError":
        kind = "import_error"
        imp = re.search(
            r"cannot import name ['\"]([^'\"]+)['\"] from "
            r"(?:partially initialized module )?['\"]([^'\"]+)['\"]",
            message,
        )
        if imp:
            missing, provider = imp.group(1), imp.group(2)
            if "partially initialized module" in message or "circular import" in message:
                kind = "circular_import"
        else:
            imp = re.search(r"cannot import name ['\"]([^'\"]+)['\"]", message)
            if imp:
                missing = imp.group(1)
    elif etype == "AttributeError":
        kind = "attribute_error"
        attr = re.search(
            r"(?:partially initialized )?module ['\"]([^'\"]+)['\"] has no attribute ['\"]([^'\"]+)['\"]",
            message,
        )
        if attr:
            provider, missing = attr.group(1), attr.group(2)
            if "partially initialized" in message:
                kind = "circular_import"
        else:
            obj_attr = re.search(r"has no attribute ['\"]([^'\"]+)['\"]", message)
            if obj_attr:
                missing = obj_attr.group(1)
    elif etype == "NameError":
        kind = "name_error"
        name = re.search(r"name ['\"]([^'\"]+)['\"] is not defined", message)
        if name:
            missing = name.group(1)
    elif etype == "UnboundLocalError":
        kind = "name_error"
        name = re.search(r"(?:local variable|free variable) ['\"]([^'\"]+)['\"]", message)
        if name:
            missing = name.group(1)
    elif etype == "ModuleNotFoundError":
        kind = "module_not_found"
        mod = re.search(r"No module named ['\"]([^'\"]+)['\"]", message)
        if mod:
            provider = mod.group(1)
            missing = provider.split(".", 1)[0]

    return kind, etype, provider, missing


def parse_oracle_failure(
    oracle_error: str,
    library_paths: list[str],
    target_script: str | None,
    resolve_module_by_path: Callable[[str], Optional[str]],
) -> OracleFailureHint:
    text = oracle_error or ""
    lines = text.splitlines()
    roots = [os.path.abspath(p) for p in (library_paths or [])]
    target_abs = os.path.abspath(target_script) if target_script else ""

    frames: list[OracleFrame] = []
    for idx, line in enumerate(lines):
        match = _FRAME_RE.match(line)
        if not match:
            continue
        path = match.group(1)
        try:
            lineno = int(match.group(2))
        except ValueError:
            lineno = 0
        module = None
        if not _is_noise_file(path):
            try:
                module = resolve_module_by_path(os.path.abspath(path))
            except Exception:
                module = None
        is_target = bool(target_abs and not _is_noise_file(path) and os.path.abspath(path) == target_abs)
        in_library = bool(module) or _is_in_roots(path, roots)
        frames.append(
            OracleFrame(
                file=path,
                line=lineno,
                func=match.group(3).strip(),
                source_line=_frame_source(lines, idx),
                module=module,
                in_library=in_library,
                is_target=is_target,
                index=idx,
            )
        )

    exc_index = -1
    exc_line = ""
    for idx in range(len(lines) - 1, -1, -1):
        if _EXCEPTION_RE.match(lines[idx].strip()):
            exc_index = idx
            exc_line = lines[idx].strip()
            break

    kind, etype, provider, missing = _parse_exception_line(exc_line)
    before_exception = [frame for frame in frames if exc_index < 0 or frame.index < exc_index]
    nearest = before_exception[-1] if before_exception else (frames[-1] if frames else None)

    consumer = None
    if nearest and nearest.in_library and not nearest.is_target and not _is_noise_file(nearest.file):
        consumer = nearest
    else:
        for frame in reversed(before_exception or frames):
            if frame.in_library and not frame.is_target and not _is_noise_file(frame.file):
                consumer = frame
                break

    confidence = "none"
    if provider and missing and consumer:
        confidence = "high"
    elif missing and consumer:
        confidence = "medium"
    elif provider or missing:
        confidence = "low"

    return OracleFailureHint(
        kind=kind,
        exception_type=etype,
        missing_name=missing,
        provider_module=provider,
        nearest_frame=nearest,
        consumer_frame=consumer,
        confidence=confidence,
        raw_message=exc_line,
    )
