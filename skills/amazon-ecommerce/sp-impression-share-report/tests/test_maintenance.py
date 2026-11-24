"""Check maintenance fixes with synthetic data; no network or real reports."""
from pathlib import Path
import contextlib
import importlib.util
import io

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('is_report', ROOT / 'scripts/sp_search_term_is_analyze.py')
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)
data = report.load(ROOT / 'examples/synthetic.csv')

def check(df, expected):
    with contextlib.redirect_stdout(io.StringIO()):
        actual = report.preflight(df, report.pivot(df))
    assert actual == expected, (actual, expected)

check(data, 0)
check(data.iloc[:0], 1)
bad = data.copy()
bad.loc[0, 'IS'] = -1
check(bad, 1)
bad = data.copy()
bad.loc[0, 'Clicks'] = float('nan')
check(bad, 1)
bad = data.copy()
bad.loc[1, 'Term'] = bad.loc[0, 'Term']
check(bad, 1)
print('5 preflight checks passed: valid, empty, negative, missing, inconsistent IS/ISR')
