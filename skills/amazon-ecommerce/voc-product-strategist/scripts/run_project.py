"""Optional launcher for an explicitly configured external preprocessor."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('args', nargs=argparse.REMAINDER)
    options = parser.parse_args()
    root = options.project_root or (Path(os.environ['VOC_PRODUCT_STRATEGIST_PROJECT']) if os.environ.get('VOC_PRODUCT_STRATEGIST_PROJECT') else None)
    entry = root.resolve() / 'main.py' if root else None
    available = bool(entry and entry.is_file())
    if options.check:
        print(json.dumps({'external_preprocessor_available': available, 'method_skill_usable_without_preprocessor': True,
            'next_action': 'reuse existing VOC evidence or explicitly configure --project-root'}, ensure_ascii=False))
        return 0
    if not available:
        print('No external preprocessor configured. Reuse existing VOC outputs, or provide --project-root with main.py.', file=sys.stderr)
        return 2
    forwarded = options.args[1:] if options.args[:1] == ['--'] else options.args
    return subprocess.call([sys.executable, str(entry), *forwarded], cwd=entry.parent)

if __name__ == '__main__':
    raise SystemExit(main())
