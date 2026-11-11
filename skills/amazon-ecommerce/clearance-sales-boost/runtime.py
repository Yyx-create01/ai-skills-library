#!/usr/bin/env python3
"""Runtime helpers shared by the clearance report entry points."""

from __future__ import annotations

import os
import re
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_ROOT = PROJECT_ROOT / "data"


def _env_date(name: str, default: date) -> date:
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{name} 必须使用 YYYY-MM-DD 格式，当前值：{value}") from exc


def as_of_date() -> date:
    """Analysis date, overridable for reproducible reports."""
    return _env_date("CLEARANCE_AS_OF", date.today())


def quarter_end(day: date) -> date:
    month = ((day.month - 1) // 3 + 1) * 3
    if month == 12:
        return date(day.year, 12, 31)
    return date(day.year, month + 1, 1) - timedelta(days=1)


def deadline_date() -> date:
    """Clearance deadline; defaults to the end of the current quarter."""
    deadline = _env_date("CLEARANCE_DEADLINE", quarter_end(as_of_date()))
    if deadline < as_of_date():
        raise ValueError(f"清货截止日期 {deadline} 早于分析日期 {as_of_date()}")
    return deadline


def remaining_months() -> float:
    """Calendar days remaining expressed as months, with a one-day minimum."""
    days = max(1, (deadline_date() - as_of_date()).days + 1)
    return days / 30.4375


def target_label() -> str:
    return f"{as_of_date():%Y-%m-%d} 至 {deadline_date():%Y-%m-%d}"


def data_folder(name: str) -> Path:
    return DATA_ROOT / name


def _file_sort_key(path: Path) -> tuple[str, float, str]:
    ranges = re.findall(r"(20\d{2}-\d{2}-\d{2})", path.name)
    date_key = ranges[-1] if ranges else ""
    return date_key, path.stat().st_mtime, path.name.lower()


def find_data_file(
    folder: str | Path,
    preferred: str | None = None,
    patterns: Iterable[str] = (),
    *,
    required: bool = True,
) -> Path | None:
    """Use the configured file when present, otherwise choose the newest match."""
    base = Path(folder)
    candidates: dict[str, Path] = {}
    if preferred:
        exact = base / preferred
        if exact.exists():
            candidates[str(exact.resolve()).lower()] = exact
    for pattern in patterns:
        for path in base.glob(pattern):
            if path.is_file() and not path.name.startswith("~$"):
                candidates[str(path.resolve()).lower()] = path

    if candidates:
        return sorted(candidates.values(), key=_file_sort_key)[-1]
    if required:
        expected = preferred or " / ".join(patterns)
        raise FileNotFoundError(f"在 {base} 中找不到数据文件：{expected}")
    return None


def recent_data_files(folder: str | Path, patterns: Iterable[str], limit: int = 2) -> list[Path]:
    base = Path(folder)
    candidates: dict[str, Path] = {}
    for pattern in patterns:
        for path in base.glob(pattern):
            if path.is_file() and not path.name.startswith("~$"):
                candidates[str(path.resolve()).lower()] = path
    return sorted(candidates.values(), key=_file_sort_key)[-limit:]


def period_label(path: str | Path | None, fallback: str) -> str:
    if not path:
        return fallback
    match = re.search(r"(20\d{2})-(\d{2})-\d{2}~", Path(path).name)
    if match:
        return f"{match.group(1)}年{int(match.group(2))}月"
    match = re.search(r"(\d{1,2})月", Path(path).name)
    return f"{int(match.group(1))}月" if match else fallback


def report_dir() -> Path:
    configured = os.environ.get("CLEARANCE_OUTPUT_DIR", "").strip()
    path = Path(configured) if configured else PROJECT_ROOT / "reports"
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


def should_open_report() -> bool:
    return os.environ.get("CLEARANCE_OPEN_REPORT", "0").strip().lower() in {"1", "true", "yes"}


def open_report(path: str | Path) -> None:
    if not should_open_report():
        return
    resolved = str(Path(path).resolve())
    if os.name == "nt":
        os.startfile(resolved)  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", resolved], check=False)
