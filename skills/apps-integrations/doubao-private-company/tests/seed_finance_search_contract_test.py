#!/usr/bin/env python3
"""Public financial data does not stand in for missing private deal materials."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from search_router import plan


def main():
    runtime = json.loads((ROOT / 'config/runtime.json').read_text(encoding='utf-8'))
    routed = plan({'skill': 'private-market-project-evaluation', 'object_frozen': True, 'needs_current_public_facts': True})
    assert 'public_funding' in routed['seed_finance_policy']['allowed_scope']
    assert {'bp', 'cap_table', 'term_sheet'} <= set(routed['seed_finance_policy']['forbidden_substitutions'])
    assert runtime['seed_finance_search']['library_result_is_primary'] is False
    assert routed['max_calls_is_hard_limit'] is False
    print('PASS private-data boundary without fixed search rounds')


if __name__ == '__main__':
    raise SystemExit(main())
