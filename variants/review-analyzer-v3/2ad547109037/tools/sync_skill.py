"""Keep the installed Codex skill copy aligned with the project source of truth."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CANONICAL_SKILL = PROJECT_ROOT / "SKILL.md"
DEFAULT_INSTALLED_SKILL = (
    PROJECT_ROOT.parent / ".agents" / "skills" / "review-analyzer-v3" / "SKILL.md"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="检查或同步 review-analyzer-v3 的 Codex 技能副本。"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="只检查项目主版本与安装副本是否一致（默认）。",
    )
    mode.add_argument(
        "--sync",
        action="store_true",
        help="用项目 SKILL.md 覆盖 Codex 安装副本。",
    )
    parser.add_argument(
        "--installed-path",
        type=Path,
        default=DEFAULT_INSTALLED_SKILL,
        help="自定义 Codex 技能副本路径。",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    installed = args.installed_path.expanduser().resolve()

    if not CANONICAL_SKILL.is_file():
        print(f"错误：项目主技能文件不存在：{CANONICAL_SKILL}", file=sys.stderr)
        return 2

    if args.sync:
        installed.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CANONICAL_SKILL, installed)
        print(f"已同步：{CANONICAL_SKILL} -> {installed}")

    if not installed.is_file():
        print(f"不一致：Codex 技能副本不存在：{installed}", file=sys.stderr)
        print("运行 python tools/sync_skill.py --sync 创建副本。", file=sys.stderr)
        return 1

    canonical_hash = sha256(CANONICAL_SKILL)
    installed_hash = sha256(installed)
    if canonical_hash != installed_hash:
        print("不一致：项目主技能文件与 Codex 技能副本内容不同。", file=sys.stderr)
        print(f"项目：{canonical_hash}", file=sys.stderr)
        print(f"副本：{installed_hash}", file=sys.stderr)
        print("运行 python tools/sync_skill.py --sync 完成同步。", file=sys.stderr)
        return 1

    print(f"一致：{canonical_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
