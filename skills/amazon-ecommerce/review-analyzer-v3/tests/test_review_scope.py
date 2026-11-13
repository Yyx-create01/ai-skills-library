import unittest

from src.review_scope import partition_reviews


class ReviewScopeTests(unittest.TestCase):
    def test_partition_dedupes_parent_reviews_and_keeps_competitors_separate(self):
        reviews = [
            {"review_id": "R1", "body": "same parent review", "asin": "A1"},
            {"review_id": "R1", "body": "same parent review", "asin": "A2"},
            {"review_id": "R2", "body": "child only", "_original_data": {"ASIN": "A1"}},
            {"review_id": "R3", "body": "competitor", "asin": "C1"},
            {"review_id": "R3", "body": "competitor", "asin": "C1"},
        ]

        target, competitor, scope = partition_reviews(reviews, ["A1", "A2", "A3"])

        self.assertEqual(len(target), 2)
        self.assertEqual(len(competitor), 1)
        self.assertEqual(scope["target_raw_rows"], 3)
        self.assertEqual(scope["target_duplicate_rows_removed"], 1)
        self.assertEqual(scope["shared_target_review_id_count"], 1)
        self.assertEqual(scope["child_unique_review_id_counts"]["A3"], 0)


if __name__ == "__main__":
    unittest.main()
