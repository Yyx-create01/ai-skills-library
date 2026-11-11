from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def find_project() -> Path:
    candidates: list[Path] = []
    for origin in (Path.cwd().resolve(), Path(__file__).resolve()):
        candidates.extend([origin, *origin.parents])
    seen: set[Path] = set()
    for base in candidates:
        if base in seen:
            continue
        seen.add(base)
        direct = base / "main.py"
        if base.name == "voc-product-strategist" and direct.is_file():
            return base
        sibling = base / "voc-product-strategist" / "main.py"
        if sibling.is_file():
            return sibling.parent
    raise FileNotFoundError("未找到 voc-product-strategist 项目目录。")


def main() -> int:
    try:
        project = find_project()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    command = [sys.executable, str(project / "main.py"), *sys.argv[1:]]
    return subprocess.call(command, cwd=project)


if __name__ == "__main__":
    raise SystemExit(main())
