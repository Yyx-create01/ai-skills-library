import json
import tempfile
import unittest
from pathlib import Path

from main import _export_findings_json
from src.insights_generator import calculate_stats_summary
from src.prompts.manager import build_insights_prompt
from src.scene_analyzer import analyze_scenes
from src.template_engine import _adapt_to_deep_voc_data


def _review(rid, scene, rating, tags=None, behavior=None, body="review text"):
    merged_tags = {"场景_使用场景": scene}
    merged_tags.update(tags or {})
    return {
        "review_id": rid,
        "rating": rating,
        "body": body,
        "sentiment": "推荐" if rating >= 4 else "不推荐",
        "tags": merged_tags,
        "behavior_evidence": behavior or {},
    }


class SceneAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.reviews = [
            _review(
                "R1", "车库维修", 2,
                {"体验_易用性": "困难", "任务_任务完成度": "未满足", "任务_核心任务": "修复拖车线路"},
                {"person": "车主", "environment": "车库", "constraint": "空间狭窄", "task": "修复拖车线路", "result": "未完成"},
                "The connector was hard to crimp in a tight garage workspace.",
            ),
            _review(
                "R2", "车库维修", 4,
                {"体验_易用性": "简单", "任务_任务完成度": "完全满足", "任务_核心任务": "修复汽车线路"},
                {"environment": "车库", "task": "修复汽车线路", "result": "恢复连接"},
            ),
            _review(
                "R3", "船用接线", 1,
                {"质量_耐用性": "易坏", "功能_满意度": "低于预期", "功能_具体功能": "防水连接", "任务_任务完成度": "部分满足"},
                {"environment": "船舱", "constraint": "潮湿", "task": "连接船用线路", "result": "短期可用"},
            ),
            _review(
                "R4", "船用接线", 5,
                {"质量_耐用性": "耐用", "任务_任务完成度": "完全满足"},
            ),
            _review("R5", "未提及", 3, {}),
        ]

    def test_scene_shares_use_fixed_denominators(self):
        analysis = analyze_scenes(self.reviews)
        scenes = {item["scene"]: item for item in analysis["scenes"]}

        self.assertEqual(analysis["identified_scene_reviews"], 4)
        self.assertEqual(analysis["scene_coverage_pct"], 80.0)
        self.assertEqual(analysis["unidentified_scene_share_pct"], 20.0)
        self.assertEqual(scenes["车库维修"]["share_total_reviews_pct"], 40.0)
        self.assertEqual(scenes["车库维修"]["share_identified_scenes_pct"], 50.0)
        self.assertEqual(
            sum(item["share_identified_scenes_pct"] for item in analysis["scenes"]),
            100.0,
        )
        self.assertEqual(
            analysis["identified_scene_reviews"] + analysis["unidentified_scene_reviews"],
            analysis["total_reviews"],
        )

    def test_duplicate_review_ids_do_not_collapse_scene_counts(self):
        reviews = [
            _review("DUP", "车库维修", 4),
            _review("DUP", "车库维修", 2, {"体验_易用性": "困难"}),
        ]

        analysis = analyze_scenes(reviews)

        self.assertEqual(analysis["identified_scene_reviews"], 2)
        self.assertEqual(analysis["scenes"][0]["review_count"], 2)
        self.assertEqual(analysis["scenes"][0]["pain_points"][0]["count"], 1)

    def test_behavior_specific_scene_overrides_broad_tag(self):
        reviews = [
            _review(
                "R6", "开车", 5,
                behavior={"scene_name": "拖车线路维修", "environment": "车库"},
            )
        ]

        analysis = analyze_scenes(reviews)

        self.assertEqual(analysis["scenes"][0]["scene"], "拖车线路维修")
        self.assertEqual(
            analysis["scenes"][0]["scene_source_counts"],
            {"behavior_scene_name": 1},
        )

    def test_large_corpus_groups_near_duplicate_wiring_scenes(self):
        reviews = [
            _review(f"R{i}", scene, 5, body="Used for electrical terminal crimping")
            for i, scene in enumerate(
                (["电线压接", "导线压接", "端子接线"] * 34)[:101]
            )
        ]

        analysis = analyze_scenes(reviews)

        self.assertEqual(len(analysis["scenes"]), 1)
        self.assertEqual(analysis["scenes"][0]["scene"], "通用电气接线与端子压接")
        self.assertEqual(analysis["scene_coverage_pct"], 100.0)
        self.assertEqual(len(analysis["scenes"][0]["scene_aliases"]), 3)

    def test_each_scene_has_internal_pain_distribution_and_evidence(self):
        analysis = analyze_scenes(self.reviews)
        scenes = {item["scene"]: item for item in analysis["scenes"]}

        garage_pains = {item["pain"]: item for item in scenes["车库维修"]["pain_points"]}
        marine_pains = {item["pain"]: item for item in scenes["船用接线"]["pain_points"]}

        self.assertEqual(garage_pains["操作困难"]["share_within_scene_pct"], 50.0)
        self.assertEqual(garage_pains["核心任务未完成"]["review_ids"], ["R1"])
        self.assertEqual(marine_pains["耐用性问题"]["share_within_scene_pct"], 50.0)
        self.assertEqual(marine_pains["功能未达预期"]["top_details"][0]["detail"], "防水连接")
        self.assertEqual(
            garage_pains["操作困难"]["behavior_chains"][0]["constraint"],
            "空间狭窄",
        )

    def test_stats_prompt_and_findings_receive_scene_analysis(self):
        stats = calculate_stats_summary(self.reviews)
        prompt = build_insights_prompt(
            stats=stats,
            personas=[],
            samples=[],
            asin="B000SCENE",
            chapters=[],
            context={},
        )

        self.assertIn("share_identified_scenes_pct", prompt)
        self.assertIn("pain_share_denominator", prompt)
        self.assertIn("车库维修", prompt)

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "tagged.csv"
            findings_path = _export_findings_json(
                csv_path,
                stats,
                asin="B000SCENE",
                strategic={},
                scene_analysis=stats["scene_analysis"],
            )
            findings = json.loads(findings_path.read_text(encoding="utf-8"))

        self.assertEqual(findings["scenes"][0]["review_count"], 2)
        self.assertEqual(findings["scene_analysis"]["identified_scene_reviews"], 4)

    def test_deep_voc_adapter_renders_scene_and_pain_tables(self):
        analysis = analyze_scenes(self.reviews)
        adapted = _adapt_to_deep_voc_data({
            "asin": "B000SCENE",
            "summary": {"total": 5, "tagged": 5, "avg_rating": 3.0},
            "scene_analysis": analysis,
        })

        scene_html = adapted["scene_analysis"]
        self.assertIn("场景覆盖率账本", scene_html)
        self.assertIn("车库维修", scene_html)
        self.assertIn("操作困难", scene_html)
        self.assertIn("场景内占比", scene_html)


if __name__ == "__main__":
    unittest.main()
