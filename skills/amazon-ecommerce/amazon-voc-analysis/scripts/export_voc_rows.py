#!/usr/bin/env python3
"""Export selected VOC rows from a Lark Base table with offset pagination."""
import argparse
import json
import os
import subprocess
from pathlib import Path


FIELDS = [
    "亚马逊评论ID",
    "星级",
    "品牌",
    "ASIN",
    "市场",
    "评论标题",
    "评论正文",
    "Helpful数",
    "评论日期",
    "是否认证购买",
    "Vine评论",
    "含图片",
    "图片链接",
    "问题大类",
    "关键主题",
]


def run_json(args):
    env = {**os.environ, "LARK_CLI_NO_PROXY": "1"}
    out = subprocess.run(args, capture_output=True, text=True, env=env, check=True).stdout
    return json.loads(out[out.index("{"):])


def cell(v):
    if isinstance(v, list) and len(v) == 1:
        return v[0]
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("table")
    ap.add_argument("--as-identity", default="bot", choices=["bot", "user"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rows_out = []
    offset = 0
    while True:
        cmd = [
            "lark-cli", "base", "+record-list",
            "--base-token", a.base,
            "--table-id", a.table,
            "--limit", "200",
            "--offset", str(offset),
            "--format", "json",
            "--as", a.as_identity,
        ]
        for f in FIELDS:
            cmd.extend(["--field-id", f])
        d = run_json(cmd)["data"]
        rows = d.get("data", [])
        rids = d.get("record_id_list", [])
        for rid, vals in zip(rids, rows):
            rec = {"record_id": rid}
            for name, val in zip(FIELDS, vals):
                rec[name] = cell(val)
            rows_out.append(rec)
        if not d.get("has_more"):
            break
        offset += len(rows)

    Path(a.out).write_text(json.dumps(rows_out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"exported {len(rows_out)} rows -> {a.out}")


if __name__ == "__main__":
    main()
