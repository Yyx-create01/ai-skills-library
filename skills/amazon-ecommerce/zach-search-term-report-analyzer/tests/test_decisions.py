#!/usr/bin/env /usr/bin/python3
"""Stage C finalize_search_term_report 决策规则与输出单元测试（契约 §5/§6）。"""

from __future__ import annotations

import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
SCRIPTS_DIR = TESTS_DIR.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import finalize_search_term_report as fin  # noqa: E402

WORKBOOK_PATH = FIXTURES_DIR / "finalize_workbook.json"
CLASSIFICATIONS_PATH = FIXTURES_DIR / "finalize_classifications.json"
WORKBOOK_NO_ORDERS_PATH = FIXTURES_DIR / "finalize_workbook_no_orders.json"
CLASSIFICATIONS_NO_ORDERS_PATH = FIXTURES_DIR / "finalize_classifications_no_orders.json"
STUB_TEMPLATE_PATH = FIXTURES_DIR / "finalize_stub_template.html"


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _blk(clicks, spend, orders=0, sales=0.0):
    return dict(clicks=clicks,spend=spend,orders=orders,sales=sales,
                cvr=orders/clicks if clicks else None,acos=spend/sales if sales else None)


def _term(name,root_id,clicks,spend):
    return dict(search_term=name,root_id=root_id,metrics={k:_blk(clicks,spend) for k in ['total','w7','w14','w30']})


class ValidationTest(unittest.TestCase):
    """启动严格校验：覆盖率 + 枚举，fail loud exit 1。"""

    def setUp(self):
        self.workbook = load(WORKBOOK_PATH)
        self.classifications = load(CLASSIFICATIONS_PATH)

    def test_valid_passes(self):
        fin.validate_classifications(self.workbook, self.classifications)

    def test_missing_root_fails(self):
        broken = copy.deepcopy(self.classifications)
        del broken["roots"]["rivalone"]
        with self.assertRaises(fin.ClassificationValidationError) as ctx:
            fin.validate_classifications(self.workbook, broken)
        self.assertTrue(any("rivalone" in p for p in ctx.exception.problems))

    def test_invalid_category_fails(self):
        broken = copy.deepcopy(self.classifications)
        broken["roots"]["rivalone"]["category"] = "uncertain_term"
        with self.assertRaises(fin.ClassificationValidationError) as ctx:
            fin.validate_classifications(self.workbook, broken)
        self.assertTrue(any("category 非法" in p for p in ctx.exception.problems))

    def test_invalid_relevance_fails(self):
        broken = copy.deepcopy(self.classifications)
        broken["roots"]["rivalone"]["relevance"] = "maybe"
        with self.assertRaises(fin.ClassificationValidationError) as ctx:
            fin.validate_classifications(self.workbook, broken)
        self.assertTrue(any("relevance 非法" in p for p in ctx.exception.problems))

    def test_invalid_override_category_fails(self):
        broken = copy.deepcopy(self.classifications)
        broken["term_overrides"]["rivalone coloring"]["category"] = "banana"
        with self.assertRaises(fin.ClassificationValidationError):
            fin.validate_classifications(self.workbook, broken)

    def test_main_exits_1_on_missing_root(self):
        broken = copy.deepcopy(self.classifications)
        del broken["roots"]["karaoke machine"]
        with tempfile.TemporaryDirectory() as tmp:
            broken_path = Path(tmp) / "broken_classifications.json"
            broken_path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
            code = fin.main([
                str(WORKBOOK_PATH),
                "--classifications", str(broken_path),
                "--output-dir", tmp,
                "--console-template", str(STUB_TEMPLATE_PATH),
                "--report-template", str(STUB_TEMPLATE_PATH),
            ])
            self.assertEqual(code, 1)

class InjectionTest(unittest.TestCase):
    STUB = '<script id="payload" type="application/json">__PAYLOAD_JSON__</script>'

    def test_placeholder_required(self):
        with self.assertRaises(ValueError):
            fin.inject_payload("<html>no placeholder</html>", {"a": 1})

    def test_script_close_escaped(self):
        html = fin.inject_payload(self.STUB, {"x": "</script>"})
        self.assertNotIn("</script></script>", html)
        # 注入的 JSON 内不允许出现任何字面 '<'（< 转义超集）
        inner = html.split(">", 1)[1].rsplit("</script>", 1)[0]
        self.assertNotIn("<", inner)
        self.assertEqual(json.loads(inner)["x"], "</script>")

    def test_double_escape_comment_script_neutralized(self):
        """'<!--' + '<script' 组合会触发 script-data double-escape 吞掉后续 JS，必须整体转义。"""
        payload = {"meta": {"listing_context": "before <!-- weird snapshot <script src=x> no close"}}
        html = fin.inject_payload(self.STUB, payload)
        inner = html.split(">", 1)[1].rsplit("</script>", 1)[0]
        self.assertNotIn("<!--", inner)
        self.assertNotIn("<script", inner)
        self.assertEqual(json.loads(inner), payload)

class W7RisingSpanTest(unittest.TestCase):
    """w7 点击上升判定必须按报表实际跨度折算，周报（跨度≤7天）不得判上升。"""

    def _term_with_windows(self, w7, w30):
        t = _term("waterproof karaoke machine", "karaoke machine", w30, 5.0)
        t["metrics"]["w7"]["clicks"] = w7
        t["metrics"]["w30"]["clicks"] = w30
        return t

    def test_seven_day_report_never_rising(self):
        t = self._term_with_windows(3, 3)
        self.assertFalse(fin.w7_clicks_rising(t, 7))

    def test_unknown_span_never_rising(self):
        t = self._term_with_windows(3, 3)
        self.assertFalse(fin.w7_clicks_rising(t, None))

    def test_uniform_14_day_report_not_rising(self):
        # 均匀分布：w7 日均 == w30 日均，不应判上升
        t = self._term_with_windows(3, 6)
        self.assertFalse(fin.w7_clicks_rising(t, 14))

    def test_30_day_report_true_rise_detected(self):
        t = self._term_with_windows(6, 12)  # 近 7 天贡献一半点击
        self.assertTrue(fin.w7_clicks_rising(t, 30))

    def test_min_clicks_guard(self):
        t = self._term_with_windows(1, 1)
        self.assertFalse(fin.w7_clicks_rising(t, 30))

    def test_report_span_days(self):
        self.assertEqual(fin.report_span_days({"date_range": ["2026-07-01", "2026-07-07"]}), 7)
        self.assertEqual(fin.report_span_days({"date_range": ["2026-06-08", "2026-07-07"]}), 30)
        self.assertIsNone(fin.report_span_days({"date_range": []}))
        self.assertIsNone(fin.report_span_days({}))

class WindowSliceTest(unittest.TestCase):
    def test_missing_window_is_null_not_zero(self):
        metrics = {"total": _blk(18, 20.0, 2, 60.0), "w30": _blk(18, 20.0, 2, 60.0)}
        self.assertEqual(fin.window_slice(metrics, "w7"),
                         {"clicks": None, "cvr": None, "acos": None})

    def test_present_window_zero_clicks_stays_zero(self):
        metrics = {"w7": _blk(0, 0.0)}
        self.assertEqual(fin.window_slice(metrics, "w7")["clicks"], 0)

class LoadJsonErrorTest(unittest.TestCase):
    def test_broken_json_error_names_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "broken.json"
            bad.write_text('{"roots": ,}', encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                fin.load_json(bad)
            self.assertIn("broken.json", str(ctx.exception))
            self.assertIn("JSON 解析失败", str(ctx.exception))

if __name__ == "__main__": unittest.main()
