#!/usr/bin/env python3
"""Backward-compatible wrapper for the unified report entry point."""

from main import main


if __name__ == '__main__':
    raise SystemExit(main(['--report', 'all']))
