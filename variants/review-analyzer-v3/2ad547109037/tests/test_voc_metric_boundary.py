import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class VocMetricBoundaryTests(unittest.TestCase):
    def test_image_prompt_does_not_generate_metric_testing_plan(self):
        prompt = (ROOT / "src" / "image_strategy" / "prompts" / "image_strategy_system.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("Do not output a `testing_plan`", prompt)
        self.assertNotIn("unit_session_percentage", prompt)
        self.assertNotIn("low_ctr", prompt)
        self.assertNotIn("low_cvr", prompt)

    def test_master_prompt_marks_outputs_as_voc_hypotheses(self):
        prompt = (ROOT / "src" / "prompts" / "insights_v2.md").read_text(encoding="utf-8")

        self.assertIn("VOC 驱动的 Listing 假设", prompt)
        self.assertIn("不做经营归因", prompt)


if __name__ == "__main__":
    unittest.main()
