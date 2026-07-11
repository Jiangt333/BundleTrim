from __future__ import annotations

import json

EXTERNAL_WAIT_MARKER = "[AUTO_TRIM][EXTERNAL_WAIT] "
EXTERNAL_SUMMARY_MARKER = "[AUTO_TRIM][ORACLE_EXTERNAL_SUMMARY] "


def parse_external_wait_seconds(text: str | bytes | None, service: str | None = None) -> float:
    if not text:
        return 0.0
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    total = 0.0
    for line in str(text).splitlines():
        if EXTERNAL_WAIT_MARKER not in line:
            continue
        payload = line.split(EXTERNAL_WAIT_MARKER, 1)[1].strip()
        try:
            data = json.loads(payload)
        except Exception:
            continue
        if service and data.get("service") != service:
            continue
        try:
            total += float(data.get("seconds") or 0.0)
        except Exception:
            continue
    return total


def adjusted_seconds(total_seconds: float, external_wait_seconds: float) -> float:
    return max(0.0, float(total_seconds or 0.0) - float(external_wait_seconds or 0.0))
