"""Experiment-only network replay shim for cold-start measurements.

The shim is intentionally lazy: it only patches urllib3/botocore after the
application imports those modules by itself, so replay support does not inflate
the app-level import timer in lambda.py.
"""
from __future__ import annotations

import base64
import builtins
import io
import json
import os
import sys
import threading
from dataclasses import dataclass
from functools import lru_cache
from typing import Any
from urllib.parse import urlsplit


_STATE = threading.local()
_INSTALLED = False
_ORIGINAL_IMPORT = None


@dataclass(frozen=True)
class ReplayEntry:
    kind: str
    method: str
    scheme: str
    host: str
    path: str
    status: int
    headers: dict[str, str]
    body: bytes
    reason: str = "OK"
    service: str = ""
    operation: str = ""
    bucket: str = ""
    key: str = ""


def _is_enabled() -> bool:
    return os.environ.get("AUTO_TRIMMER_HTTP_REPLAY") == "1"


def _fixture_paths() -> tuple[str, ...]:
    multi = os.environ.get("AUTO_TRIMMER_HTTP_REPLAY_FIXTURES", "")
    if multi:
        return tuple(path for path in multi.split(os.pathsep) if path)
    path = os.environ.get("AUTO_TRIMMER_HTTP_REPLAY_FIXTURE", "")
    if path:
        return (path,)
    raise FileNotFoundError("AUTO_TRIMMER_HTTP_REPLAY_FIXTURE(S) is not set")


def _decode_body(raw: Any) -> bytes:
    if isinstance(raw, str):
        try:
            return base64.b64decode(raw.encode("utf-8"))
        except Exception:
            return raw.encode("utf-8")
    if isinstance(raw, list):
        return bytes(raw)
    return bytes(raw or b"")


@lru_cache(maxsize=16)
def _load_fixtures(paths: tuple[str, ...]) -> tuple[ReplayEntry, ...]:
    entries = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        headers = raw.get("headers") or {}
        if not isinstance(headers, dict):
            headers = dict(headers)
        entries.append(
            ReplayEntry(
                kind=str(raw.get("kind", "http")).lower(),
                method=str(raw.get("method", "GET")).upper(),
                scheme=str(raw.get("scheme", "https")).lower(),
                host=str(raw.get("host", "")).lower(),
                path=str(raw.get("path", "/")),
                status=int(raw.get("status", 200)),
                headers={str(k): str(v) for k, v in headers.items()},
                body=_decode_body(raw.get("body", "")),
                reason=str(raw.get("reason", "OK")),
                service=str(raw.get("service", "")).lower(),
                operation=str(raw.get("operation", "")),
                bucket=str(raw.get("bucket", "")),
                key=str(raw.get("key", "")),
            )
        )
    return tuple(entries)


def _entries(kind: str) -> tuple[ReplayEntry, ...]:
    return tuple(e for e in _load_fixtures(_fixture_paths()) if e.kind == kind)


def _request_url(method: str, url: str, conn: Any) -> tuple[str, str, str, str]:
    parsed = urlsplit(url or "")
    scheme = (parsed.scheme or getattr(getattr(conn, "pool", None), "scheme", "https")).lower()
    host = (parsed.hostname or getattr(conn, "host", "") or "").lower()
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"
    return method.upper(), scheme, host, path


def _matches_http(entry: ReplayEntry, method: str, scheme: str, host: str, path: str) -> bool:
    return (
        entry.method == method.upper()
        and entry.scheme == scheme.lower()
        and entry.host == host.lower()
        and entry.path == path
    )


def _build_urllib3_response(entry: ReplayEntry, method: str, url: str):
    from urllib3.response import HTTPResponse

    headers = dict(entry.headers)
    headers.setdefault("Content-Length", str(len(entry.body)))
    headers.setdefault("Content-Type", "application/octet-stream")
    return HTTPResponse(
        body=io.BytesIO(entry.body),
        headers=headers,
        status=entry.status,
        reason=entry.reason,
        preload_content=False,
        decode_content=True,
        request_method=method.upper(),
        request_url=url,
        auto_close=True,
    )


def _patch_urllib3() -> bool:
    connectionpool = sys.modules.get("urllib3.connectionpool")
    if connectionpool is None:
        return False
    pool_cls = getattr(connectionpool, "HTTPConnectionPool", None)
    if pool_cls is None:
        return False
    original = getattr(pool_cls, "urlopen", None)
    if original is None or getattr(original, "_autotrim_http_replay_wrapped", False):
        return True

    http_entries = _entries("http")

    def _replay_urlopen(self, method, url, *args, **kwargs):
        if getattr(_STATE, "depth", 0) > 0:
            return original(self, method, url, *args, **kwargs)
        _STATE.depth = getattr(_STATE, "depth", 0) + 1
        try:
            req_method, scheme, host, path = _request_url(method, url, self)
            for fixture in http_entries:
                if _matches_http(fixture, req_method, scheme, host, path):
                    print(
                        "[AUTO_TRIM][HTTP_REPLAY_HIT] "
                        + json.dumps(
                            {
                                "kind": "http",
                                "method": req_method,
                                "scheme": scheme,
                                "host": host,
                                "path": path,
                                "status": fixture.status,
                            },
                            ensure_ascii=False,
                        ),
                        file=sys.stderr,
                    )
                    return _build_urllib3_response(fixture, req_method, url)
            raise RuntimeError(
                "HTTP replay miss: "
                + json.dumps({"method": req_method, "scheme": scheme, "host": host, "path": path}, ensure_ascii=False)
            )
        finally:
            _STATE.depth = max(0, getattr(_STATE, "depth", 1) - 1)

    _replay_urlopen._autotrim_http_replay_wrapped = True
    pool_cls.urlopen = _replay_urlopen
    return True


def _patch_botocore() -> bool:
    client_mod = sys.modules.get("botocore.client")
    if client_mod is None:
        return False
    base_cls = getattr(client_mod, "BaseClient", None)
    if base_cls is None:
        return False
    original = getattr(base_cls, "_make_api_call", None)
    if original is None or getattr(original, "_autotrim_http_replay_wrapped", False):
        return True

    s3_entries = _entries("s3")

    def _replay_api_call(self, operation_name, api_params):
        service_name = getattr(getattr(self, "meta", None), "service_model", None)
        service_name = getattr(service_name, "service_name", "")
        if service_name == "s3" and operation_name == "GetObject":
            bucket = str((api_params or {}).get("Bucket", ""))
            key = str((api_params or {}).get("Key", ""))
            for fixture in s3_entries:
                if fixture.service == "s3" and fixture.operation == "GetObject" and fixture.bucket == bucket and fixture.key == key:
                    print(
                        "[AUTO_TRIM][HTTP_REPLAY_HIT] "
                        + json.dumps(
                            {"kind": "s3", "service": "s3", "operation": operation_name, "bucket": bucket, "key": key},
                            ensure_ascii=False,
                        ),
                        file=sys.stderr,
                    )
                    return {
                        "Body": io.BytesIO(fixture.body),
                        "ContentLength": len(fixture.body),
                        "ContentType": fixture.headers.get("Content-Type", "application/octet-stream"),
                        "ResponseMetadata": {"HTTPStatusCode": fixture.status},
                    }
            raise RuntimeError(
                "S3 replay miss: "
                + json.dumps({"operation": operation_name, "bucket": bucket, "key": key}, ensure_ascii=False)
            )
        return original(self, operation_name, api_params)

    _replay_api_call._autotrim_http_replay_wrapped = True
    base_cls._make_api_call = _replay_api_call
    return True


def _install_import_hook() -> None:
    global _ORIGINAL_IMPORT
    if _ORIGINAL_IMPORT is not None:
        return
    _ORIGINAL_IMPORT = builtins.__import__

    def _autotrim_import(name, globals=None, locals=None, fromlist=(), level=0):
        module = _ORIGINAL_IMPORT(name, globals, locals, fromlist, level)
        if name == "urllib3.connectionpool" or name.startswith("urllib3"):
            _patch_urllib3()
        if name == "botocore.client" or name.startswith("botocore") or name.startswith("boto3"):
            _patch_botocore()
        return module

    builtins.__import__ = _autotrim_import


def install() -> None:
    global _INSTALLED
    if _INSTALLED or not _is_enabled():
        return
    _load_fixtures(_fixture_paths())
    patched_http = _patch_urllib3()
    patched_s3 = _patch_botocore()
    if not (patched_http and patched_s3):
        _install_import_hook()
    _INSTALLED = True
