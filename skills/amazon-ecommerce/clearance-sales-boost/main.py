#!/usr/bin/env python3
"""Unified command-line entry point for all clearance reports."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from marketplace import MARKETPLACES
from runtime import PROJECT_ROOT, data_folder, find_data_file, quarter_end


def parse_date(value: str):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("日期必须使用 YYYY-MM-DD 格式") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="生成亚马逊多站点清库存/动销报告")
    parser.add_argument("--report", choices=("all", "jp", "us"), default="all", help="报告范围，默认 all")
    parser.add_argument("--as-of", type=parse_date, default=datetime.now().date(), help="分析日期，默认今天")
    parser.add_argument("--deadline", type=parse_date, help="清货截止日期，默认当前季度末")
    parser.add_argument("--output-dir", default="reports", help="报告输出目录")
    parser.add_argument("--open", action="store_true", dest="open_report", help="生成后打开 HTML")
    parser.add_argument("--check", action="store_true", help="只检查输入文件，不生成报告")
    return parser


def selected_inputs(report_scope: str = "all") -> list[tuple[str, Path]]:
    selected: list[tuple[str, Path]] = []
    for store, cfg in MARKETPLACES.items():
        if report_scope == "jp" and not cfg["is_japan"]:
            continue
        if report_scope == "us" and cfg["is_japan"]:
            continue
        folder = data_folder(cfg["data_folder"])
        inventory_patterns = (
            ("*haisstronica*库龄*.csv",) if store == "haisstronica-US"
            else ("*screwish*库龄*.csv",) if store == "Screwish-US"
            else ("*库龄*.csv",)
        )
        selected.extend(
            [
                (f"{store} 产品", find_data_file(folder, cfg.get("product_excel"), ("*产品信息*.xlsx",))),
                (f"{store} 库存", find_data_file(folder, cfg.get("inv_csv"), inventory_patterns)),
                (f"{store} 补货建议", find_data_file(folder, cfg.get("replenish_excel"), ("*补货建议*.xlsx",))),
            ]
        )
    return [(label, path) for label, path in selected if path is not None]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    deadline = args.deadline or quarter_end(args.as_of)
    if deadline < args.as_of:
        raise SystemExit("错误：--deadline 不能早于 --as-of")

    try:
        inputs = selected_inputs(args.report)
    except FileNotFoundError as exc:
        raise SystemExit(f"输入检查失败：{exc}") from exc

    print("输入文件检查：", flush=True)
    for label, path in inputs:
        print(f"  {label}: {path.relative_to(PROJECT_ROOT)}", flush=True)
    print(f"分析周期：{args.as_of} 至 {deadline}", flush=True)
    if args.check:
        print("检查通过。")
        return 0

    scripts = {"all": "merge_all.py", "jp": "final_report.py", "us": "us_report.py"}
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    env = os.environ.copy()
    env.update(
        {
            "CLEARANCE_AS_OF": args.as_of.isoformat(),
            "CLEARANCE_DEADLINE": deadline.isoformat(),
            "CLEARANCE_OUTPUT_DIR": str(output_dir.resolve()),
            "CLEARANCE_OPEN_REPORT": "1" if args.open_report else "0",
            "PYTHONUTF8": "1",
        }
    )
    result = subprocess.run(
        [sys.executable, scripts[args.report]],
        cwd=PROJECT_ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
