import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.data_loader import load_reviews_from_file


class DataLoaderMappingTests(unittest.TestCase):
    def test_maps_amazon_review_identity_and_product_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "reviews.xlsx"
            pd.DataFrame([{
                "数据板块": "现有产品",
                "ASIN": "B000TEST01",
                "品名": "Nylon Spade Connectors",
                "品牌": "haisstronica",
                "评论标题": "Useful kit",
                "评论正文": "These connectors work well for automotive wiring.",
                "星级数值": 5,
                "亚马逊评论ID": "R-REAL-ID",
                "评论日期": "2026-01-01",
            }]).to_excel(path, index=False)

            reviews, _ = load_reviews_from_file(str(path))

        review = reviews[0]
        self.assertEqual(review["review_id"], "R-REAL-ID")
        self.assertEqual(review["title"], "Useful kit")
        self.assertEqual(review["asin"], "B000TEST01")
        self.assertEqual(review["brand"], "haisstronica")
        self.assertEqual(review["product_name"], "Nylon Spade Connectors")
        self.assertEqual(review["source_role"], "现有产品")


if __name__ == "__main__":
    unittest.main()
