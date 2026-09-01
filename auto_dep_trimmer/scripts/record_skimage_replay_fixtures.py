#!/usr/bin/env python3
"""Record skimage replay fixtures from the real remote images."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

import urllib3


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "http_replay" / "fixtures"
APP_DIR = ROOT.parent / "auto_dep_trimmer_benchmark" / "skimage-trimmed-20260814-030244"


def save_fixture(url: str, filename: str, fixture_name: str) -> None:
    http = urllib3.PoolManager()
    resp = http.request("GET", url)
    body = resp.data
    parsed = urllib3.util.parse_url(url)
    payload = {
        "kind": "http",
        "method": "GET",
        "scheme": parsed.scheme or "https",
        "host": parsed.host,
        "path": parsed.request_uri,
        "status": int(resp.status),
        "reason": getattr(resp, "reason", "OK"),
        "headers": {str(k): str(v) for k, v in resp.headers.items()},
        "body": base64.b64encode(body).decode("ascii"),
    }
    out = FIXTURE_DIR / fixture_name
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {out}")


def main() -> None:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(APP_DIR / "data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    tests = data["tests"]
    for item in tests:
        event = item.get("event", item)
        url = event["url"]
        filename = event["filename"]
        fixture_name = f"skimage_{Path(filename).stem}_png.json"
        save_fixture(url, filename, fixture_name)


if __name__ == "__main__":
    main()
