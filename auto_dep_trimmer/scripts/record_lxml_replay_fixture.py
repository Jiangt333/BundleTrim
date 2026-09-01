#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen


DEFAULT_URL = "https://github.com/spyrospav"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "http_replay" / "fixtures" / "lxml_github_spyrospav.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record the lxml GitHub page as an HTTP replay fixture.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    request = Request(args.url, headers={"User-Agent": "Agent-Slicer-AutoTrimmer/1.0"})
    with urlopen(request, timeout=30) as response:
        body = response.read()
        headers = {key: value for key, value in response.headers.items()}
        status = int(response.status)
        reason = str(response.reason or "OK")

    fixture = {
        "method": "GET",
        "scheme": "https",
        "host": "github.com",
        "path": "/spyrospav",
        "status": status,
        "reason": reason,
        "headers": headers,
        "body": base64.b64encode(body).decode("ascii"),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(fixture, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"wrote {args.output} ({len(body)} bytes, status={status})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
