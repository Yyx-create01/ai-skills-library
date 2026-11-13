import json
import unittest

from src import review_analyzer


def _reviews(count=40):
    return [
        {"review_id": f"R{index:03d}", "body": f"review {index}", "rating": 5}
        for index in range(count)
    ]


def _tagged(batch):
    return [
        {**review, "sentiment": "推荐", "info_score": 10, "tags": {}}
        for review in batch
    ]


def test_analyze_all_resumes_valid_batches_in_original_order(tmp_path, monkeypatch):
    checkpoint_dir = tmp_path / "checkpoints"
    monkeypatch.setenv("TAGGING_CHECKPOINT_DIR", str(checkpoint_dir))
    monkeypatch.setattr(review_analyzer.config, "MAX_CONCURRENT_AGENTS", 2)

    calls = []

    def fake_analyze_batch(batch, batch_idx):
        calls.append(batch_idx)
        return list(reversed(_tagged(batch)))

    monkeypatch.setattr(review_analyzer, "analyze_batch", fake_analyze_batch)
    first = review_analyzer.analyze_all(_reviews(), batch_size=20)

    assert sorted(calls) == [0, 1]
    assert [item["review_id"] for item in first] == [f"R{i:03d}" for i in range(40)]
    assert (checkpoint_dir / "batch_0001.json").exists()
    assert (checkpoint_dir / "batch_0002.json").exists()

    calls.clear()
    second = review_analyzer.analyze_all(_reviews(), batch_size=20)

    assert calls == []
    assert [item["review_id"] for item in second] == [f"R{i:03d}" for i in range(40)]


def test_invalid_or_failed_checkpoint_is_not_reused(tmp_path, monkeypatch):
    checkpoint_dir = tmp_path / "checkpoints"
    checkpoint_dir.mkdir()
    monkeypatch.setenv("TAGGING_CHECKPOINT_DIR", str(checkpoint_dir))
    monkeypatch.setattr(review_analyzer.config, "MAX_CONCURRENT_AGENTS", 1)

    stale = {
        "schema_version": 1,
        "batch_index": 0,
        "review_ids": ["WRONG"],
        "results": [],
    }
    (checkpoint_dir / "batch_0001.json").write_text(
        json.dumps(stale), encoding="utf-8"
    )

    calls = []

    def failed_batch(batch, batch_idx):
        calls.append(batch_idx)
        return [
            {
                **review,
                "sentiment": "分析失败",
                "info_score": 0,
                "tags": {},
                "_error": "test failure",
            }
            for review in batch
        ]

    monkeypatch.setattr(review_analyzer, "analyze_batch", failed_batch)
    with unittest.TestCase().assertRaisesRegex(RuntimeError, "仍有 1 个批次未成功"):
        review_analyzer.analyze_all(_reviews(20), batch_size=20)

    # Initial attempt plus one bounded retry; failures must not become successful output.
    assert calls == [0, 0]
    assert json.loads((checkpoint_dir / "batch_0001.json").read_text(encoding="utf-8")) == stale
