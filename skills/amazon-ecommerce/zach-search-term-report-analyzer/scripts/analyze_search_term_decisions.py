#!/usr/bin/env python3
"""Retired v1 pipeline. The v3 policy must not be bypassed via a legacy CLI."""
import sys
if __name__ == '__main__':
    sys.exit('旧单步决策入口已停用。请先运行 prepare_search_term_analysis.py，再分类，最后运行 finalize_search_term_report.py --policy <policy.json>。')
