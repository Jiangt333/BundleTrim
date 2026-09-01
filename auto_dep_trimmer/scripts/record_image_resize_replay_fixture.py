#!/usr/bin/env python3
"""Record the S3 fixture used by image-resize replay."""
from __future__ import annotations

import base64
import json
from pathlib import Path

import boto3


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "http_replay" / "fixtures"


def main() -> None:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    bucket = "serverless-torch-xl"
    key = "happyFace.jpg"
    region = "us-east-1"

    client = boto3.client("s3", region_name=region)
    response = client.get_object(Bucket=bucket, Key=key)
    body = response["Body"].read()
    payload = {
        "kind": "s3",
        "service": "s3",
        "operation": "GetObject",
        "bucket": bucket,
        "key": key,
        "status": int(response.get("ResponseMetadata", {}).get("HTTPStatusCode", 200)),
        "headers": {
            "Content-Type": response.get("ContentType", "application/octet-stream"),
            "Content-Length": str(len(body)),
        },
        "body": base64.b64encode(body).decode("ascii"),
    }
    out = FIXTURE_DIR / "image_resize_s3_happyFace.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {out}")


if __name__ == "__main__":
    main()
