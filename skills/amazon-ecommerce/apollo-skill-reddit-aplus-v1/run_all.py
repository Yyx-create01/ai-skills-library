#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次跑完五步。

  python3 run_all.py --demo
  python3 run_all.py --input ./my_data --out ./out
  python3 run_all.py --demo --jev          # 有 JEV 凭据时加语义复核
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "scripts")

STEPS = [
    ("step1_questions.py", "整理消费者问题面"),
    ("step2_positioning.py", "定卖点与人群"),
    ("step3_visual.py", "建立视觉系统"),
    ("step4_aplus_plan.py", "规划 A+ 图片内容"),
    ("step5_image_qa.py", "出图提示词与质检"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--jev", action="store_true")
    ap.add_argument("--taxonomy")
    a = ap.parse_args()

    if not a.demo and not a.input:
        print("用法：python3 run_all.py --demo  或  --input <目录> [--out <目录>]")
        sys.exit(2)

    base = [sys.executable]
    common_args = []
    if a.demo:
        common_args.append("--demo")
    if a.input:
        common_args += ["--input", a.input]
    if a.out:
        common_args += ["--out", a.out]
    if a.taxonomy:
        common_args += ["--taxonomy", a.taxonomy]

    print("=" * 56)
    print("Reddit 调研 → A+ 图片 · 五步流水线")
    print("=" * 56)

    for i, (script, title) in enumerate(STEPS, 1):
        args = base + [os.path.join(SCRIPTS, script)] + common_args
        if script == "step2_positioning.py" and a.jev:
            args.append("--jev")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run(args, cwd=HERE, env=env)
        if r.returncode != 0:
            print(f"\n[FAIL] 第 {i} 步失败：{title}（exit {r.returncode}）")
            sys.exit(r.returncode)

    out = a.out or (os.path.join(HERE, "demo", "output") if a.demo else
                    os.path.abspath(os.path.join(a.input, os.pardir, "output")))
    print("\n" + "=" * 56)
    print(f"全部完成，产物在：{out}")
    for f in ("01_questions.md", "02_positioning.md", "03_visual_system.md",
              "design_tokens.json", "04_aplus_plan.md", "05_image_prompts.md",
              "05_qa_checklist.md"):
        p = os.path.join(out, f)
        print(f"  {'✓' if os.path.exists(p) else '✗'} {f}")
    print("=" * 56)


if __name__ == "__main__":
    main()
