"""Synthetic behavior checks; no live account access."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
import root_pool as r

ROOT = Path(__file__).resolve().parents[1]


class RootTests(unittest.TestCase):
    def setUp(self):
        self.payload = r.read(ROOT/"assets/synthetic-input.json")
        self.config = r.read(ROOT/"assets/analysis-config.json")

    def test_zero_order_clicks_and_ratio_of_totals(self):
        a = r.analyze(self.payload, self.config)
        root = next(x for x in a["roots"]["2"] if x["term"] == "wire connector")
        self.assertEqual(root["clicks"], 25)
        self.assertEqual(root["zero_order_clicks"], 10)
        self.assertEqual(root["cvr"], 4/25)
        self.assertEqual(root["cpa"], 18/4)
        self.assertEqual(a["window_days"], 90)
        self.assertTrue(any(x["kind"] == "root2" for x in a["queue"]))

    def test_repeated_root_in_one_query_counted_once(self):
        self.payload["records"][0]["query"] = "example wire connector wire connector"
        a = r.analyze(self.payload, self.config)
        root = next(x for x in a["roots"]["2"] if x["term"] == "wire connector")
        self.assertEqual(root["clicks"], 25)

    def test_anomaly_preserved_but_excluded_from_queue(self):
        self.payload["records"][0]["orders"] = 11
        a = r.analyze(self.payload, self.config)
        q = next(x for x in a["queries"] if x["term"] == "example wire connector")
        self.assertEqual(q["cvr"], 1.1)
        self.assertTrue(q["needs_attribution_review"])
        self.assertFalse(any(x["term"] == q["term"] for x in a["queue"]))

    def test_missing_direct_metric_is_not_zero(self):
        del self.payload["records"][0]["direct_orders"]
        a = r.analyze(self.payload, self.config)
        root = next(x for x in a["roots"]["2"] if x["term"] == "wire connector")
        self.assertIsNone(root["direct_cvr"])
        self.assertEqual(root["cvr"], 0.16)

    def test_unreviewed_terms_not_sent_to_launch(self):
        self.config["approvals"] = []
        a = r.analyze(self.payload, self.config)
        self.assertTrue(a["high_cvr_terms"])
        self.assertEqual(a["queue"], [])

    def test_scope_and_asin_separation(self):
        extra = copy.deepcopy(self.payload["records"][0])
        extra.update(record_id="other", ad_group_id="999", clicks=100, orders=100)
        self.payload["records"].append(extra)
        self.payload["records"][0]["query"] = "B000000002"
        a = r.analyze(self.payload, self.config)
        self.assertEqual(a["counts"]["excluded_records"], 1)
        self.assertEqual(a["counts"]["asin_queries"], 1)
        self.assertFalse(any("b000000002" in x["term"] for rows in a["roots"].values() for x in rows))

    def test_missing_duplicate_and_nonfinite_rejected(self):
        for mutation in ("missing", "duplicate", "nan", "fraction"):
            p = copy.deepcopy(self.payload)
            if mutation == "missing": del p["records"][0]["orders"]
            if mutation == "duplicate": p["records"].append(copy.deepcopy(p["records"][0]))
            if mutation == "nan": p["records"][0]["spend"] = "NaN"
            if mutation == "fraction": p["records"][0]["orders"] = 1.5
            with self.subTest(mutation=mutation), self.assertRaises(r.InputError):
                r.analyze(p, self.config)

    def test_partial_pages_and_duplicate_record_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            rows = [{"query": "example", "ad_group_id": "201", "campaign_id": "101", "keyword_id": "301"}]
            (base/"one.json").write_text(json.dumps({"code":1,"data":{"recordsFiltered":2,"data":[{"query":None}]+rows}}))
            manifest = {"context": self.payload["context"], "pages":[{"page":1,"params":{"profile_ids":[999],"report_date":"2030-01-01 - 2030-03-31"},"file":"one.json"}], "expected_rows":2,"key_fields":["query","keyword_id"],"summary_field":"query"}
            with self.assertRaises(r.InputError): r.collect(manifest, base)
            manifest["expected_rows"] = 1
            with self.assertRaises(r.InputError): r.collect(manifest, base)
            (base/"one.json").write_text(json.dumps({"code":1,"data":{"recordsFiltered":1,"data":[{"query":None}]+rows}}))
            self.assertEqual(len(r.collect(manifest, base)["records"]), 1)
            manifest["pages"].append(dict(manifest["pages"][0], page=2))
            manifest["expected_rows"] = 2
            with self.assertRaises(r.InputError): r.collect(manifest, base)

    def test_failure_and_unconsumed_cursor_not_rows(self):
        for value in ({"isError":True}, {"success":False}, {"code":500}, {"next_token":"more","data":[]}):
            with self.assertRaises(r.InputError): r.unwrap(value)


if __name__ == "__main__":
    unittest.main()
