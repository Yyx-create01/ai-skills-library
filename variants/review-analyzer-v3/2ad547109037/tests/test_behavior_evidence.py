import unittest

import pandas as pd

from main import _reconstruct_tagged_reviews
from src.pre_tagger import build_light_prompt, pre_tag_batch


class BehaviorEvidenceTests(unittest.TestCase):
    def test_light_prompt_requires_independent_behavior_evidence(self):
        reviews = pre_tag_batch([{
            "review_id": "R1",
            "title": "Garage repair",
            "body": "I used these connectors in my garage to repair a trailer wire.",
            "rating": 5,
        }])

        prompt = build_light_prompt(reviews)

        self.assertIn("behavior_evidence", prompt)
        self.assertIn("evidence_quote", prompt)
        self.assertIn("不放入 tags", prompt)

    def test_flat_csv_reconstructs_behavior_outside_tags(self):
        df = pd.DataFrame([{
            "review_id": "R1",
            "body": "I repaired the wire before a trip.",
            "rating": 4,
            "情感_总体评价": "推荐",
            "任务_核心任务": "修复拖车线路",
            "行为证据_person": "拖车车主",
            "行为证据_moment": "出发前",
            "行为证据_action": "修复线路",
            "行为证据_result": "恢复连接",
            "行为证据_confidence": "direct",
        }])

        review = _reconstruct_tagged_reviews(df)[0]

        self.assertEqual(review["behavior_evidence"]["moment"], "出发前")
        self.assertEqual(review["behavior_evidence"]["result"], "恢复连接")
        self.assertNotIn("行为证据_moment", review["tags"])


if __name__ == "__main__":
    unittest.main()
