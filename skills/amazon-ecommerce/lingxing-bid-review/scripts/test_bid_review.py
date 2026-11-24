"""Synthetic behavior checks; never call the advertising service."""
import copy
import unittest
from bid_review import snapshot, prepare, verify, review, metrics


def fixture():
    scope = {"profile_id": "900001", "portfolio_id": "900002", "currency": "USD"}
    bidding = {"strategy": "legacyForSales", "adjustments": [{"predicate": "placementTop", "percentage": 10}]}
    keyword = {**{k: scope[k] for k in ("profile_id", "portfolio_id")},
               "keyword_id": "900005", "campaign_id": "900003", "ad_group_id": "900004",
               "keyword_text": "synthetic connector", "match_type": "phrase", "bid": "1.00",
               "state": "enabled", "campaign_state": "enabled", "ad_group_state": "enabled",
               "is_apply_time": False, "is_ad_group_apply_time": False, "is_apply_rule": False}
    campaign = {**{k: scope[k] for k in ("profile_id", "portfolio_id")},
                "campaign_id": "900003", "state": "enabled", "daily_budget": "1.00",
                "bidding": bidding, "is_apply_time": False, "is_apply_rule": False}
    def group(role, row):
        key = "keyword_id" if role == "keywords" else "campaign_id"
        return {"role": role, "pages": [{"request": {"page": 1, "length": 200},
                "response": {"success": True, "code": 1, "traceId": "synthetic-trace",
                             "data": {"code": 1, "recordsFiltered": 1, "data": [{key: None}, row]}}}]}
    raw = {"scope": scope, "captured_at": "2030-01-02T04:00:00Z",
           "groups": [group("keywords", keyword), group("campaigns", campaign)]}
    plan = {"scope": scope, "candidates": [{"entity_id": "900005", "campaign_id": "900003", "ad_group_id": "900004",
            "kind": "keyword", "text": "synthetic connector", "match_type": "phrase", "old_bid": "1.00", "new_bid": "0.95",
            "reason": "合成：低贡献高成本小步降价", "placement_risk": "合成：检查有效搜索流量",
            "hold_for_recent_update": False,
            "baseline_campaign": {k: copy.deepcopy(campaign[k]) for k in ("state", "daily_budget", "bidding")}}]}
    receipt = {"success": True, "code": 1, "data": {"success": True, "code": 1, "data": [
        {"targetId": "900005", "code": "SUCCESS", "bid": 0.95, "campaignId": "900003", "adGroupId": "900004"}]}}
    raw_after = copy.deepcopy(raw)
    raw_after["captured_at"] = "2030-01-02T04:02:00Z"
    raw_after["groups"][0]["pages"][0]["response"]["data"]["data"][1]["bid"] = "0.95"
    row = {"entity_id": "900005", "impressions": 1000, "clicks": 100, "spends": 100, "orders": 20, "sales": 1000}
    after = {**row, "spends": 90, "orders": 18, "sales": 900}
    periods = {"scope": scope, "changed_entity_ids": ["900005"], "goals": {"acos": 0.15, "cpa": 2.5},
               "attribution": {"before_mature": True, "after_mature": False},
               "context": {"comparable": True}, "cutover_day_excluded": True,
               "before": {"days": 7, "entities": [row], "placements": []},
               "after": {"days": 7, "entities": [after], "placements": []}}
    return {"plan": plan, "raw_before": raw, "raw_after": raw_after, "receipt": receipt, "periods": periods}


class BidReviewTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture()
        self.s = snapshot(self.f["raw_before"])
        self.p = self.f["plan"]
        self.now = "2030-01-02T04:01:00Z"

    def prep(self):
        return prepare(self.p, self.s, self.now)

    def test_end_to_end_only_bid_fields_and_restore(self):
        p = self.prep()
        self.assertEqual(p["requests"][0]["api_params"]["targets"], [{"targetId": "900005", "bid": "0.95"}])
        self.assertEqual(p["restore_requests_not_executed"][0]["api_params"]["targets"][0]["bid"], "1.00")
        r = verify(p, self.f["receipt"], snapshot(self.f["raw_after"]))
        self.assertEqual(r["counts"], {"verified_changed": 1})

    def test_no_raise_no_duplicate_no_stale(self):
        for value in ("1.00", "1.05", "0", "NaN", "0.955"):
            p = copy.deepcopy(self.p)
            p["candidates"][0]["new_bid"] = value
            with self.assertRaises(ValueError):
                prepare(p, self.s, self.now)
        self.p["candidates"].append(copy.deepcopy(self.p["candidates"][0]))
        with self.assertRaises(ValueError):
            self.prep()
        with self.assertRaises(ValueError):
            prepare(self.f["plan"], self.s, "2030-01-02T05:00:00Z")

    def test_paused_lower_target_changed_current_are_not_written(self):
        for value, status, reason in (("0.95", "already_at_target", None),
                                      ("0.90", "skipped", "current_bid_below_target"),
                                      ("0.98", "skipped", "current_bid_changed")):
            s = copy.deepcopy(self.s)
            s["entities"][0]["bid"] = value
            p = prepare(self.p, s, self.now)
            self.assertEqual(p["requests"], [])
            self.assertEqual(p["decisions"][0]["status"], status)
            if reason:
                self.assertIn(reason, p["decisions"][0]["reasons"])
        self.s["entities"][0]["state"] = "paused"
        self.assertIn("not_enabled", self.prep()["decisions"][0]["reasons"])

    def test_scope_identity_rules_and_config(self):
        mutations = [("entities", "profile_id", "other", "account_or_portfolio_mismatch"),
                     ("entities", "ad_group_id", "other", "entity_identity_mismatch"),
                     ("entities", "is_apply_rule", None, "automation_present_or_unknown"),
                     ("campaigns", "daily_budget", "2", "campaign_configuration_changed")]
        for rows, field, value, reason in mutations:
            s = copy.deepcopy(self.s)
            s[rows][0][field] = value
            p = prepare(self.p, s, self.now)
            self.assertEqual(p["requests"], [])
            self.assertIn(reason, p["decisions"][0]["reasons"])
        s = copy.deepcopy(self.s)
        s["scope"]["profile_id"] = "other"
        with self.assertRaises(ValueError):
            prepare(self.p, s, self.now)

    def test_recent_logs_do_not_confuse_status_change_with_bid(self):
        status_log = {"object_id": "900005", "recent_for_preflight": True,
                      "operate_before": [{"code": "STATUS", "value": "paused"}],
                      "operate_after": [{"code": "STATUS", "value": "enabled"}]}
        self.s["logs"] = [status_log]
        self.assertEqual(self.prep()["counts"], {"ready": 1})
        self.s["logs"].append({"object_id": "900005", "recent_for_preflight": True,
                               "operate_before": [{"code": "BID_AMOUNT", "value": "1.10"}],
                               "operate_after": [{"code": "BID_AMOUNT", "value": "1.00"}]})
        self.assertIn("recent_reduction_confirmed", self.prep()["decisions"][0]["reasons"])
        self.s["logs"] = []
        self.p["candidates"][0]["hold_for_recent_update"] = True
        self.assertIn("recent_update_unresolved", self.prep()["decisions"][0]["reasons"])

    def test_partial_pages_and_duplicate_ids_are_rejected(self):
        raw = copy.deepcopy(self.f["raw_before"])
        raw["groups"][0]["pages"][0]["response"]["data"]["recordsFiltered"] = 2
        with self.assertRaises(ValueError):
            snapshot(raw)
        page = raw["groups"][0]["pages"][0]
        page["response"]["data"]["data"].append(copy.deepcopy(page["response"]["data"]["data"][1]))
        with self.assertRaises(ValueError):
            snapshot(raw)

    def test_verified_readback_does_not_replace_success_receipt(self):
        p = self.prep()
        after = snapshot(self.f["raw_after"])
        self.f["receipt"]["data"]["data"][0]["code"] = "ERROR"
        r = verify(p, self.f["receipt"], after)
        self.assertEqual(r["counts"], {"target_matches_receipt_unconfirmed": 1})
        self.assertFalse(r["automatic_retry_allowed"])
        r = verify(p, {"approval_ref": "synthetic-pending"}, after)
        self.assertEqual(r["counts"], {"target_matches_receipt_unconfirmed": 1})

    def test_success_receipt_does_not_replace_readback(self):
        p = self.prep()
        after = snapshot(self.f["raw_after"])
        after["entities"][0]["bid"] = "1.00"
        self.assertEqual(verify(p, self.f["receipt"], after)["counts"], {"needs_review": 1})
        after = snapshot(self.f["raw_after"])
        after["campaigns"][0]["bidding"]["adjustments"][0]["percentage"] = 20
        self.assertEqual(verify(p, self.f["receipt"], after)["counts"], {"needs_review": 1})

    def test_product_target_uses_target_id_and_asin_text(self):
        e = self.s["entities"][0]
        e.update(kind="target", text='asin="SYNTHETIC_ASIN"', match_type="asin")
        self.p["candidates"][0].update(kind="target", text=e["text"], match_type="asin")
        self.assertEqual(self.prep()["counts"], {"ready": 1})

    def test_skipped_rows_do_not_create_unexpected_receipts(self):
        self.s["entities"][0]["bid"] = "0.95"
        p = self.prep()
        r = verify(p, {"receipts": []}, snapshot(self.f["raw_after"]))
        self.assertEqual(r["unexpected_receipt_ids"], [])
        self.assertEqual(r["counts"], {"verified_unchanged_already_at_target": 1})

    def test_ratio_recomputed_not_averaged_and_zero_denominators(self):
        f = self.f["periods"]
        row = {"entity_id": "900005", "impressions": 1, "clicks": 1, "spends": 10, "orders": 1, "sales": 10}
        f["before"]["entities"].append(row)
        r = review(f)
        self.assertAlmostEqual(r["entities"][0]["before"]["cpc"], 110 / 101)
        z = metrics({"impressions": 0, "clicks": 0, "spends": 0, "orders": 0, "sales": 0}, 1)
        self.assertIsNone(z["cpc"])
        self.assertIsNone(z["acos"])

    def test_cheaper_clicks_same_cpa_and_missing_is_not_zero(self):
        r = review(self.f["periods"])
        self.assertAlmostEqual(r["entities"][0]["relative_change"]["cpa"], 0)
        self.assertFalse(r["attribution_confirmed_mature"])
        self.assertFalse(r["causal_claim_supported"])
        self.assertFalse(r["entities"][0]["after_within_both_goals"])
        self.f["periods"]["after"]["entities"] = []
        r = review(self.f["periods"])
        self.assertIsNone(r["entities"][0]["after"])
        self.assertEqual(r["cohort"]["after"]["missing_entity_ids"], ["900005"])

    def test_placement_shares_use_campaign_totals(self):
        f = self.f["periods"]
        common = {"campaign_id": "900003", "impressions": 100, "orders": 1, "sales": 10}
        f["after"]["placements"] = [{**common, "placement": "top", "clicks": 2, "spends": 4},
                                     {**common, "placement": "product", "clicks": 8, "spends": 6}]
        r = review(f)
        positions = {x["placement"]: x for x in r["placements"]}
        self.assertAlmostEqual(positions["product"]["after"]["shares"]["clicks"], 0.8)
        self.assertAlmostEqual(positions["product"]["after"]["shares"]["spends"], 0.6)
        self.assertEqual(positions["product"]["level"], "campaign_only")


class RecoveryBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture()
        self.now = "2030-01-02T04:01:00Z"

    def recovery(self, old="0.95", new="1.00", reference="1.00", action="restore"):
        p = copy.deepcopy(self.f["plan"])
        c = p["candidates"][0]
        c.update(action=action, old_bid=old, new_bid=new, reference_bid=reference,
                 prior_change_reason="合成：原成本超目标，曾小步下降",
                 traffic_diagnosis="合成：核日均流量及位置，不能把零单当因果",
                 cost_diagnosis="合成：保留历史成本与贡献的区别",
                 observation_limits="合成：归因未成熟，按新干预起点观察")
        s = snapshot(self.f["raw_before"])
        s["entities"][0]["bid"] = old
        return p, s

    def test_restore_end_to_end_only_bid_and_correct_undo(self):
        plan, before = self.recovery()
        p = prepare(plan, before, self.now)
        self.assertEqual(p["requests"][0]["api_params"]["targets"], [{"targetId": "900005", "bid": "1.00"}])
        self.assertEqual(p["undo_requests_not_executed"][0]["api_params"]["targets"][0]["bid"], "0.95")
        self.assertFalse(p["business_recommendation_validated"])
        after = copy.deepcopy(before)
        after["captured_at"] = "2030-01-02T04:02:00Z"
        after["entities"][0]["bid"] = "1.00"
        receipt = copy.deepcopy(self.f["receipt"])
        receipt["data"]["data"][0]["bid"] = "1.00"
        verified = verify(p, receipt, after)
        self.assertEqual(verified["counts"], {"verified_changed": 1})
        self.assertEqual(verified["results"][0]["action"], "restore")
        self.assertFalse(verified["results"][0]["above_reference_bid"])

    def test_restore_cannot_overshoot_or_start_above_reference(self):
        for old, new, ref in [("0.95", "1.03", "1.00"), ("1.00", "1.05", "1.00")]:
            p, s = self.recovery(old, new, ref)
            with self.assertRaises(ValueError):
                prepare(p, s, self.now)

    def test_history_zero_order_selection_cannot_replace_raise_diagnosis(self):
        p, s = self.recovery()
        for field in ["reference_bid", "prior_change_reason", "traffic_diagnosis", "cost_diagnosis", "observation_limits"]:
            c = copy.deepcopy(p)
            c["candidates"][0].pop(field)
            with self.assertRaises(ValueError):
                prepare(c, s, self.now)

    def test_explicit_user_step_can_exceed_original_without_silent_cap(self):
        p, s = self.recovery("0.78", "0.83", "0.80", "increase_test")
        c = p["candidates"][0]
        c.update(decision_source="explicit_user_step", requested_step="0.05",
                 user_instruction="合成：按现价统一加0.05，包含超出原价的试验",
                 above_reference_reason="合成：用户明确指定现价加0.05，0.83比原价高0.03")
        r = prepare(p, s, self.now)
        self.assertEqual(r["requests"][0]["api_params"]["targets"][0], {"targetId": "900005", "bid": "0.83"})
        self.assertTrue(r["decisions"][0]["above_reference_bid"])
        self.assertFalse(r["business_recommendation_validated"])
        self.assertEqual(r["undo_requests_not_executed"][0]["api_params"]["targets"][0]["bid"], "0.78")

    def test_overshoot_requires_explanation_and_exact_step(self):
        p, s = self.recovery("0.78", "0.83", "0.80", "increase_test")
        with self.assertRaises(ValueError):
            prepare(p, s, self.now)
        c = p["candidates"][0]
        c.update(above_reference_reason="合成：明确的额外加价试验",
                 decision_source="explicit_user_step", requested_step="0.02",
                 user_instruction="合成：按现价加0.02")
        with self.assertRaises(ValueError):
            prepare(p, s, self.now)

    def test_changed_raise_snapshot_does_not_overwrite_new_bid(self):
        p, s = self.recovery()
        for current, status, reason in [("1.00", "already_at_target", None),
                                        ("1.05", "skipped", "current_bid_above_target"),
                                        ("0.90", "skipped", "current_bid_changed")]:
            snap = copy.deepcopy(s)
            snap["entities"][0]["bid"] = current
            r = prepare(p, snap, self.now)
            self.assertEqual(r["requests"], [])
            self.assertEqual(r["decisions"][0]["status"], status)
            if reason:
                self.assertIn(reason, r["decisions"][0]["reasons"])

    def test_known_reduction_log_does_not_freeze_declared_recovery(self):
        p, s = self.recovery()
        s["logs"] = [{"object_id": "900005", "recent_for_preflight": True,
                      "operate_before": [{"code": "BID_AMOUNT", "value": "1.00"}],
                      "operate_after": [{"code": "BID_AMOUNT", "value": "0.95"}]}]
        self.assertEqual(prepare(p, s, self.now)["counts"], {"ready": 1})
        p["candidates"][0]["hold_for_recent_update"] = True
        self.assertEqual(prepare(p, s, self.now)["requests"], [])

    def test_zero_orders_is_only_a_screen_even_with_prior_good_cost(self):
        doc = copy.deepcopy(self.f["periods"])
        doc["before"]["entities"][0].update(spends=10)
        doc["after"]["entities"][0].update(clicks=0, spends=0, orders=0, sales=0)
        r = review(doc)["entities"][0]
        self.assertTrue(r["before_cost_status"]["within_both_goals"])
        self.assertTrue(r["historical_order_zero_order_screen"])
        self.assertFalse(r["automatic_recovery_justified"])
        self.assertEqual(r["action"], "human_review_only")
        self.assertIn("impressions_without_clicks; inspect_ctr_and_relevant_traffic", r["diagnostic_signals"])
        doc["after"]["entities"] = []
        self.assertFalse(review(doc)["entities"][0]["historical_order_zero_order_screen"])

    def test_orders_present_is_not_cost_qualified(self):
        r = review(self.f["periods"])["entities"][0]
        self.assertTrue(r["before_cost_status"]["orders_present"])
        self.assertFalse(r["before_cost_status"]["within_both_goals"])
        self.assertEqual(r["before_cost_status"]["allowed_spend_both_goals"], 50)

    def test_daily_rates_and_ctr_distinguish_click_loss_from_no_impressions(self):
        doc = copy.deepcopy(self.f["periods"])
        doc["before"]["days"] = 14
        doc["after"]["days"] = 7
        doc["after"]["entities"][0].update(impressions=500, clicks=20)
        r = review(doc)["entities"][0]
        self.assertAlmostEqual(r["relative_change"]["impressions_per_day"], 0)
        self.assertNotIn("daily_impressions_lower", r["diagnostic_signals"])
        self.assertIn("ctr_lower; bid_loss_not_established", r["diagnostic_signals"])

    def test_cheaper_cpc_and_same_clicks_do_not_hide_cvr_and_cpa_damage(self):
        doc = copy.deepcopy(self.f["periods"])
        doc["after"]["entities"][0].update(clicks=100, spends=90, orders=10, sales=500)
        r = review(doc)["entities"][0]
        self.assertIn("traffic_preserved_conversion_lower; inspect_offer_and_traffic_quality", r["diagnostic_signals"])
        self.assertIn("cheaper_clicks_higher_order_cost", r["diagnostic_signals"])

    def test_daily_budget_fallback_requires_daily_budget_type(self):
        raw = copy.deepcopy(self.f["raw_before"])
        row = raw["groups"][1]["pages"][0]["response"]["data"]["data"][1]
        row.update(daily_budget=None, budget_type="daily", budget="1.00")
        self.assertEqual(snapshot(raw)["campaigns"][0]["daily_budget"], "1.00")
        row["budget_type"] = "lifetime"
        with self.assertRaises(ValueError):
            snapshot(raw)

    def test_equivalent_zero_positions_do_not_hide_real_config_changes(self):
        s = snapshot(self.f["raw_before"])
        s["campaigns"][0]["bidding"]["adjustments"].append({"predicate": "placementProductPage", "percentage": 0})
        s["campaigns"][0]["bidding"]["shopperCohortBidding"] = []
        self.assertEqual(prepare(self.f["plan"], s, self.now)["counts"], {"ready": 1})
        s["campaigns"][0]["bidding"]["adjustments"][-1]["percentage"] = 20
        self.assertEqual(prepare(self.f["plan"], s, self.now)["requests"], [])


if __name__ == "__main__":
    unittest.main()
