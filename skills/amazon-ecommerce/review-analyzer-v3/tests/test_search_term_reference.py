import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.prompts.manager import build_insights_prompt
from src.search_term_reference import load_search_term_references


ROOT = Path(__file__).resolve().parents[1]


class SearchTermReferenceTests(unittest.TestCase):
    def test_csv_extracts_terms_and_discards_performance_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "terms.csv"
            pd.DataFrame([
                {
                    "Customer Search Term": "heat shrink spade connectors",
                    "Impressions": 1200,
                    "Clicks": 23,
                    "CTR": "1.9%",
                    "Orders": 4,
                },
                {
                    "Customer Search Term": "  heat shrink spade connectors  ",
                    "Impressions": 9999,
                    "Clicks": 99,
                    "CTR": "9.9%",
                    "Orders": 9,
                },
                {
                    "Customer Search Term": "trailer wire connector kit",
                    "Impressions": 50,
                    "Clicks": 2,
                    "CTR": "4%",
                    "Orders": 1,
                },
            ]).to_csv(path, index=False)

            references = load_search_term_references(path)

        self.assertEqual(
            references,
            [
                {"term": "heat shrink spade connectors", "source": "user_search_term"},
                {"term": "trailer wire connector kit", "source": "user_search_term"},
            ],
        )
        serialized = json.dumps(references)
        for forbidden in ("Impressions", "Clicks", "CTR", "Orders", "1200", "1.9%"):
            self.assertNotIn(forbidden, serialized)

    def test_json_row_objects_only_emit_recognized_text_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "terms.json"
            path.write_text(
                json.dumps([
                    {"query": "marine electrical connectors", "cvr": 0.2},
                    {"关键词": "waterproof trailer wiring", "orders": 15},
                ], ensure_ascii=False),
                encoding="utf-8",
            )

            references = load_search_term_references(path)

        self.assertEqual([item["term"] for item in references], [
            "marine electrical connectors",
            "waterproof trailer wiring",
        ])

    def test_xlsx_supports_chinese_term_column_without_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "terms.xlsx"
            pd.DataFrame([
                {"用户搜索词": "拖车线路连接器", "CTR": "3.2%", "CVR": "8.1%"},
                {"用户搜索词": "防水电线端子", "CTR": "2.5%", "CVR": "7.0%"},
            ]).to_excel(path, index=False)

            references = load_search_term_references(path)

        self.assertEqual([item["term"] for item in references], [
            "拖车线路连接器",
            "防水电线端子",
        ])
        self.assertNotIn("CTR", json.dumps(references, ensure_ascii=False))
        self.assertNotIn("CVR", json.dumps(references, ensure_ascii=False))

    def test_insights_prompt_receives_terms_with_semantic_boundary(self):
        prompt = build_insights_prompt(
            stats={"total": 0, "tagged": 0, "dimensional_stats": {}},
            personas=[],
            samples=[],
            asin="B000TEST",
            chapters=[],
            context={
                "search_term_references": [
                    {"term": "connectors for trailer wiring", "source": "user_search_term"}
                ]
            },
        )

        self.assertIn("connectors for trailer wiring", prompt)
        self.assertIn("不能说明需求量", prompt)
        self.assertIn("不能依据搜索词出现次数", prompt)

    def test_downstream_prompts_allow_raw_terms_but_reject_metric_inference(self):
        prompt_paths = [
            ROOT / "src" / "image_strategy" / "prompts" / "image_strategy_system.md",
            ROOT / "src" / "aplus_strategy" / "prompts" / "aplus_strategy_system.md",
            ROOT / "src" / "listing_generator" / "prompts" / "listing_copy_system.md",
        ]

        for path in prompt_paths:
            prompt = path.read_text(encoding="utf-8")
            self.assertIn("raw search-term text", prompt)
            self.assertIn("demand volume", prompt)
            self.assertIn("performance", prompt)

        listing_prompt = prompt_paths[-1].read_text(encoding="utf-8")
        self.assertNotIn("**Search Volume**", listing_prompt)
        self.assertIn("cannot serve as claim evidence", listing_prompt)


if __name__ == "__main__":
    unittest.main()
