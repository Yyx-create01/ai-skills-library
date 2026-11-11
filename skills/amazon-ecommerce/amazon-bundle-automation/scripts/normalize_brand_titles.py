#!/usr/bin/env python3
"""Normalize the haisstronica brand casing in existing Feishu Bundle titles."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib import parse


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "webapp"))

from feishu_client import (  # noqa: E402
    APP_TOKEN,
    BASE_URL,
    TABLE_ID,
    FeishuBundleClient,
    _cell_text,
    _http_json,
    load_robot_credentials,
)


BRAND = "haisstronica"
DEFAULT_ENV_PATH = Path(
    os.environ.get(
        "BUNDLE_ROBOT_ENV",
        r"C:\Users\Administrator\Desktop\项目文件\自己ASIN监控\.env",
    )
)


def normalize_brand(value: str) -> str:
    return re.sub(rf"\b{re.escape(BRAND)}\b", BRAND, value, flags=re.IGNORECASE)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize haisstronica casing in Feishu Bundle titles"
    )
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_PATH)
    parser.add_argument("--field", default="Bundle-标题")
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    credentials = load_robot_credentials(args.env_file)
    client = FeishuBundleClient(
        credentials["FEISHU_APP_ID"], credentials["FEISHU_APP_SECRET"]
    )
    records = client.list_records(limit=args.limit)
    changes: list[dict[str, str]] = []

    for record in records:
        record_id = str(record.get("record_id") or "")
        old_title = _cell_text(record.get("fields", {}).get(args.field))
        new_title = normalize_brand(old_title)
        if not record_id or not old_title or new_title == old_title:
            continue

        changes.append(
            {"record_id": record_id, "old_title": old_title, "new_title": new_title}
        )
        if args.dry_run:
            continue

        url = (
            f"{BASE_URL}/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/"
            f"{TABLE_ID}/records/{parse.quote(record_id)}"
        )
        _http_json(
            "PUT",
            url,
            token=client.token(),
            payload={"fields": {args.field: new_title}},
        )

    print(
        json.dumps(
            {
                "dry_run": args.dry_run,
                "scanned": len(records),
                "updated": 0 if args.dry_run else len(changes),
                "would_update": len(changes),
                "record_ids": [change["record_id"] for change in changes],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
