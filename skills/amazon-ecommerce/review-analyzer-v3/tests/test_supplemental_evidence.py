import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.prompts.manager import build_insights_prompt
from src.supplemental_evidence import (
    extract_search_term_references,
    load_supplemental_evidence,
)


class SupplementalEvidenceTests(unittest.TestCase):
    def _write_fixture_files(self, directory: Path):
        pd.DataFrame([{
            "商品名称": "Heat Shrink Connectors",
            "ASIN": "B001",
            "品牌名称": "ExampleBrand",
            "分类名称": "Biss",
            "订单数": 100,
            "#1 购买组合：商品名称": "Crimping Tool",
            "排名第1的捆绑搭配：ASIN": "B002",
            "排名第1的捆绑搭配：搭配占比%": 12.5,
            "排名第2的捆绑搭配: 商品标题": "Mini Heat Gun",
            "#2 购买组合：ASIN": "B003",
            "排名第2的捆绑搭配：搭配成交占比%": 3.2,
            "排名第3的购买组合：商品名称": "",
            "排名第3的捆绑搭配：ASIN": "",
            "前3捆绑搭配：搭配占比%": None,
            "报告日期": "2026年第一季度",
        }]).to_csv(directory / "US_购物篮分析_fixture.csv", index=False, encoding="gb18030")

        pd.DataFrame([{
            "品牌名称": "ExampleBrand",
            "人口统计类型": "age_group",
            "人口统计": "45-54",
            "唯一身份买家：占此人口统计群体的总数的百分比": 13.08,
            "订购件数：该客群订单总占比%": 12.27,
            "报告日期": "2026年第一季度",
        }]).to_csv(directory / "US_人口统计_fixture.csv", index=False, encoding="gb18030")

        pd.DataFrame([{
            "搜索查询": "wiring tool kit",
            "搜索查询量": 837,
            "曝光: 品牌曝光占比 %": 13.56,
            "点击量：品牌点击占比 %": 13.26,
            "购物车添加：品牌份额 %": 16.22,
            "购买次数：品牌份额 %": 16.0,
            "报告日期": "2026年第一季度",
        }]).to_csv(directory / "US_搜索查询绩效_fixture.csv", index=False, encoding="gb18030")

        pd.DataFrame([{
            "ASIN 商品名称": "Heat Shrink Connectors",
            "ASIN": "B001",
            "分类": "Automotive",
            "曝光: 曝光总量": 1000,
            "点击: 点击量": 50,
            "加入购物车 : 加购数": 15,
            "下单成交：成交总量": 8,
            "下单成交：搜索来源销售额": 199.92,
            "报告日期": "2026年第一季度",
        }]).to_csv(directory / "US_搜索目录绩效_fixture.csv", index=False, encoding="gb18030")

    def test_semantic_only_keeps_relationships_and_excludes_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            directory = Path(tmpdir)
            self._write_fixture_files(directory)
            bundle = load_supplemental_evidence(
                directory=directory,
                mode="semantic_only",
                relevant_asins=["B001"],
                relevant_brands=["ExampleBrand"],
            )

        self.assertEqual(len(bundle["basket_behavior"]["pairs"]), 2)
        self.assertEqual(bundle["search_query_semantics"]["terms"][0]["term"], "wiring tool kit")
        self.assertEqual(bundle["search_catalog_context"]["products"][0]["asin"], "B001")
        self.assertEqual(bundle["brand_demographics"]["segments"][0]["segment"], "45-54")
        serialized = json.dumps(bundle, ensure_ascii=False)
        self.assertNotIn("contextual_metrics", serialized)
        self.assertNotIn("199.92", serialized)
        self.assertNotIn("12.5", serialized)

    def test_contextual_validation_is_isolated(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            directory = Path(tmpdir)
            self._write_fixture_files(directory)
            bundle = load_supplemental_evidence(
                directory=directory,
                mode="contextual_validation",
                relevant_asins=["B001"],
            )

        pair = bundle["basket_behavior"]["pairs"][0]
        query = bundle["search_query_semantics"]["terms"][0]
        self.assertIn("contextual_metrics", pair)
        self.assertIn("contextual_metrics", query)
        self.assertEqual(bundle["policy"]["priority_boundary"], "No opportunity is prioritized from a metric alone.")

    def test_search_query_terms_feed_semantic_references(self):
        bundle = {
            "search_query_semantics": {
                "terms": [{"term": "heat shrink connectors kit"}]
            }
        }

        references = extract_search_term_references(bundle)

        self.assertEqual(references, [{
            "term": "heat shrink connectors kit",
            "source": "search_query_report",
        }])

    def test_insights_prompt_preserves_source_boundaries(self):
        supplemental = {
            "policy": {"mode": "semantic_only"},
            "basket_behavior": {"pairs": [{
                "primary_asin": "B001",
                "paired_asin": "B002",
                "source": "basket_behavior",
            }]},
        }
        prompt = build_insights_prompt(
            stats={"total": 0, "tagged": 0, "dimensional_stats": {}, "scene_analysis": {}},
            personas=[],
            samples=[],
            asin="B001",
            chapters=[],
            context={"supplemental_evidence": supplemental},
        )

        self.assertIn("basket_behavior", prompt)
        self.assertIn("不证明应当组套", prompt)
        self.assertIn("不能单独驱动痛点", prompt)


if __name__ == "__main__":
    unittest.main()
