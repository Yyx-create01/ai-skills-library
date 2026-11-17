"""Synthetic behavioral checks. Does not contact Lingxing or modify live ads."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import sp_test as s


ROOT = Path(__file__).resolve().parents[1]


def plan():
    return s.read(ROOT / "assets" / "example-plan.json")


def readback(p):
    c = p["campaigns"][0]
    return {
        "campaigns": [{"campaign_id": c["campaign_id"], "profile_id": p["profile_id"], "portfolio_id": p["portfolio_id"],
                       "name": c["name"], "budget": c["budget"], "bid_strategy": "MANUAL", "state": "ENABLED",
                       "placements": dict(c["placements"]), "start_date": p["start_date"], "end_date": p["end_date"]}],
        "groups": [{"campaign_id": c["campaign_id"], "ad_group_id": c["ad_group_id"], "default_bid": c["default_bid"], "state": "ENABLED"}],
        "products": [{"campaign_id": c["campaign_id"], "ad_group_id": c["ad_group_id"], "asin": p["asin"], "sku": p["sku"], "state": "ENABLED"}],
        "keywords": [{"keyword_id": "301", "campaign_id": c["campaign_id"], "ad_group_id": c["ad_group_id"],
                      "text": c["keywords"][0]["text"], "match": "EXACT", "bid": 0.9, "state": "ENABLED"}],
    }


def placement(cid="101", **changes):
    return dict({"campaign_id": cid, "placement": "TOP OF SEARCH ON-AMAZON", "impressions": 100,
                 "clicks": 2, "spends": 3, "orders": 1, "sales": 10}, **changes)


class BehaviorTests(unittest.TestCase):
    def test_effective_bid_and_budget(self):
        checked = s.preflight(plan())
        self.assertEqual(checked["daily_budget_total"], 2)
        self.assertEqual(checked["campaigns"][0]["effective_bids"][0]["placement_bids"]["top"], 0.99)
        self.assertEqual(checked["authorization"], "not_assessed")

    def test_budget_overflow_and_unresolved_stop(self):
        for field, value in (("daily_budget_limit", 1), ("stop_method", "unknown"), ("first_round_limit", 0)):
            p = plan()
            p[field] = value
            with self.subTest(field=field), self.assertRaises(s.InputError):
                s.preflight(p)

    def test_keyword_duplicates_and_distinct_matching(self):
        p = plan()
        word = copy.deepcopy(p["campaigns"][0]["keywords"][0])
        word["text"] = " EXAMPLE  Mounting screw "
        p["campaigns"][0]["keywords"].append(word)
        with self.assertRaises(s.InputError):
            s.preflight(p)
        word["match"] = "PHRASE"
        self.assertTrue(s.preflight(p)["ok"])

    def test_existing_same_match_is_blocked(self):
        p = plan()
        p["existing_keywords"] = [{"text": "example mounting screw", "match": "exact"}]
        with self.assertRaises(s.InputError):
            s.preflight(p)

    def test_slash_not_silently_rewritten(self):
        self.assertNotEqual(s.norm("10/32 rack screws"), s.norm("10-32 rack screws"))

    def test_bad_money_and_extra_adjustment(self):
        for bid in ("NaN", "Infinity", -1, 0, "0.001"):
            p = plan()
            p["campaigns"][0]["keywords"][0]["bid"] = bid
            with self.subTest(bid=bid), self.assertRaises(s.InputError):
                s.preflight(p)
        p = plan()
        p["campaigns"][0]["audience_adjustments"] = [{"percentage": 20}]
        with self.assertRaises(s.InputError):
            s.preflight(p)

    def test_placement_weighting_skips_summary(self):
        rows = [{"campaign_id": None}, placement(), placement("102", clicks=8, spends=4, orders=1, sales=10)]
        raw = {"content": [{"type": "text", "text": json.dumps({"code": 1, "data": {"code": 1, "data": rows}})}]}
        result = s.placements(raw, ["101", "102"])
        self.assertEqual(result["rows"][0]["cpc"], 0.7)
        self.assertEqual(result["rows"][0]["cpa"], 3.5)
        self.assertEqual(result["sku_attribution"], "unverified")

    def test_placement_zero_denominators(self):
        r = s.placements([placement(clicks=0, spends=0, orders=0, sales=0)], ["101"])["rows"][0]
        self.assertIsNone(r["cpc"])
        self.assertIsNone(r["acos"])

    def test_placement_duplicate_missing_and_partial_report(self):
        for payload, ids in (([placement(), placement()], ["101"]), ([placement()], ["102"]),
                             ({"next_token": "more", "data": [placement()]}, ["101"]),
                             ({"total": 5, "data": [placement()]}, ["101"]),
                             ({"isError": True, "data": [placement()]}, ["101"])):
            with self.subTest(payload=payload), self.assertRaises(s.InputError):
                s.placements(payload, ids)

    def test_verification_detects_independent_bid_drift(self):
        p = plan()
        b = readback(p)
        self.assertTrue(s.verify(p, b)["ok"])
        b["keywords"][0]["bid"] = 0.3
        self.assertFalse(s.verify(p, b)["ok"])
        with self.assertRaises(s.InputError):
            s.requests(p, b, "activate")

    def test_account_product_and_group_identity(self):
        p = plan()
        for table, field, value in (("campaigns", "portfolio_id", "777"), ("products", "asin", "B000000002"),
                                    ("groups", "campaign_id", "102"), ("keywords", "ad_group_id", "202")):
            b = readback(p)
            b[table][0][field] = value
            with self.subTest(table=table), self.assertRaises(s.InputError):
                s.verify(p, b)

    def test_bid_requests_use_readback_ids(self):
        p = plan()
        b = readback(p)
        b["keywords"][0]["keyword_id"] = "345"
        r = s.requests(p, b, "bids")
        self.assertTrue(r["draft_only"])
        self.assertEqual(r["requests"][1]["params"]["api_params"]["targets"][0]["targetId"], "345")

    def test_placements_request_has_no_spv_or_baseline_fields(self):
        p = plan()
        r = s.requests(p, readback(p), "placements")
        c = r["requests"][0]["params"]["api_params"]["campaigns"][0]
        self.assertEqual(set(c), {"campaignId", "dynamicBidding"})
        self.assertEqual(set(c["dynamicBidding"]), {"placementBidding"})

    def test_activation_accepts_verified_paused_campaign(self):
        p = plan()
        b = readback(p)
        b["campaigns"][0]["state"] = "PAUSED"
        self.assertTrue(s.verify(p, b, "PAUSED")["ok"])
        self.assertEqual(s.requests(p, b, "activate")["requests"][0]["params"]["api_params"]["campaigns"][0],
                         {"campaignId": "101", "state": "ENABLED"})
        b["campaigns"][0]["state"] = "ARCHIVED"
        with self.assertRaises(s.InputError):
            s.requests(p, b, "activate")

    def test_cli_returns_json_error_and_nonzero(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder) / "plan.json", Path(folder) / "out.json"
            p = plan()
            p["daily_budget_limit"] = 1
            source.write_text(json.dumps(p), encoding="utf-8")
            run = subprocess.run([sys.executable, str(ROOT / "scripts" / "sp_test.py"), "preflight", str(source), "--out", str(output)], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(s.read(output)["ok"])


if __name__ == "__main__":
    unittest.main()
