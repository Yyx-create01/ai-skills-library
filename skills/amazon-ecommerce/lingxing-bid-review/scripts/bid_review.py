#!/usr/bin/env python3
"""Offline Lingxing SP bid change preparation, verification and review. No network."""
import argparse
import copy
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path


def fail(message):
    raise ValueError(message)


def ident(value, label="id"):
    if not isinstance(value, str) or not value.strip():
        fail(f"{label} must be a non-empty string; keep IDs as text")
    return value


def source_id(value):
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return ident(value)


def number(value, label="number", positive=False):
    if isinstance(value, bool) or value is None:
        fail(f"{label} is missing or boolean")
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        fail(f"{label} is not numeric")
    if not result.is_finite() or result < 0 or (positive and result == 0):
        fail(f"{label} must be finite and {'positive' if positive else 'non-negative'}")
    return result


def bid(value):
    result = number(value, "bid", positive=True)
    if result != result.quantize(Decimal("0.01")):
        fail("bid must have at most two decimal places")
    return result


def stamp(value):
    if not isinstance(value, str):
        fail("timestamp must be ISO-8601 text with timezone")
    value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        fail("timestamp needs an explicit timezone")
    return value.astimezone(timezone.utc)


def scope_of(obj):
    scope = obj["scope"]
    for key in ("profile_id", "portfolio_id", "currency"):
        ident(scope.get(key), key)
    return {key: scope[key] for key in ("profile_id", "portfolio_id", "currency")}


def decode(raw):
    if isinstance(raw, str):
        raw = json.loads(raw)
    if isinstance(raw, dict) and "content" in raw:
        if raw.get("isError"):
            fail("MCP returned isError")
        texts = [x["text"] for x in raw["content"] if x.get("type") == "text"]
        if len(texts) != 1:
            fail("expected one JSON text block in saved MCP response")
        raw = json.loads(texts[0])
    if not isinstance(raw, dict):
        fail("response must be a JSON object")
    return raw


def tri(value):
    if value in (False, "false", 0, "0"):
        return False
    if value in (True, "true", 1, "1"):
        return True
    return None


def normal_bidding(raw):
    if isinstance(raw, str):
        raw = json.loads(raw)
    if not isinstance(raw, dict) or not raw.get("strategy"):
        fail("missing bidding strategy")
    result = copy.deepcopy(raw)
    adjustments = result.get("adjustments", [])
    if not isinstance(adjustments, list):
        fail("bidding adjustments must be a list")
    seen = set()
    normalized = []
    for item in adjustments:
        predicate = ident(item.get("predicate"), "placement predicate")
        if predicate in seen:
            fail("duplicate placement predicate")
        seen.add(predicate)
        row = dict(item)
        row["percentage"] = float(number(row["percentage"], "placement percentage"))
        if row["percentage"] != 0:
            normalized.append(row)
    result["adjustments"] = sorted(normalized, key=lambda x: x["predicate"])
    if result.get("shopperCohortBidding") == []:
        result.pop("shopperCohortBidding")
    return result


def entity(raw, kind):
    return {
        "profile_id": source_id(raw["profile_id"]),
        "portfolio_id": source_id(raw["portfolio_id"]),
        "campaign_id": source_id(raw["campaign_id"]),
        "ad_group_id": source_id(raw["ad_group_id"]),
        "entity_id": source_id(raw["keyword_id" if kind == "keyword" else "target_id"]),
        "kind": kind,
        "text": raw.get("keyword_text" if kind == "keyword" else "targeting_text"),
        "match_type": raw.get("match_type" if kind == "keyword" else "exp_type"),
        "bid": raw.get("bid"),
        "state": raw.get("state", "").lower(),
        "campaign_state": raw.get("campaign_state", "").lower(),
        "ad_group_state": raw.get("ad_group_state", "").lower(),
        "is_apply_time": tri(raw.get("is_apply_time")),
        "is_ad_group_apply_time": tri(raw.get("is_ad_group_apply_time")),
        "is_apply_rule": tri(raw.get("is_apply_rule")),
        "last_updated_date": raw.get("last_updated_date"),
    }


def campaign(raw):
    daily = raw.get("daily_budget")
    if daily is None and raw.get("budget_type") == "daily":
        daily = raw.get("budget")
    return {
        "profile_id": source_id(raw["profile_id"]),
        "portfolio_id": source_id(raw["portfolio_id"]),
        "campaign_id": source_id(raw["campaign_id"]),
        "state": raw.get("state", "").lower(),
        "daily_budget": str(number(daily, "daily budget")),
        "bidding": normal_bidding(raw.get("bidding")),
        "is_apply_time": tri(raw.get("is_apply_time")),
        "is_apply_rule": tri(raw.get("is_apply_rule")),
    }


def unique(rows, key):
    result = {}
    for row in rows:
        value = ident(row.get(key), key)
        if value in result:
            fail(f"duplicate {key}: {value}")
        result[value] = row
    return result


def snapshot(document):
    """Validate saved pages before normalizing. Each group is one fixed query."""
    scope = scope_of(document)
    stamp(document["captured_at"])
    entities, campaigns, logs, sources = [], [], [], []
    for group in document["groups"]:
        role = group["role"]
        id_key = {"keywords": "keyword_id", "targets": "target_id",
                  "campaigns": "campaign_id", "logs": "object_id"}.get(role)
        if not id_key:
            fail(f"unknown group role: {role}")
        pages, expected, rows, offsets, filters = group["pages"], None, [], [], None
        if not pages:
            fail("empty page group")
        for page in pages:
            raw = decode(page["response"])
            if raw.get("success") is not True or raw.get("code") != 1:
                fail("read request did not succeed")
            data = raw.get("data", {})
            if not isinstance(data, dict) or data.get("code") not in (0, 1):
                fail("nested report did not succeed")
            total = data.get("recordsFiltered", data.get("total"))
            if not isinstance(total, int) or isinstance(total, bool) or total < 0:
                fail("missing integer pagination total")
            if expected is not None and total != expected:
                fail("pagination total changed; recollect a stable query")
            expected = total
            request = page["request"]
            stable = {k: v for k, v in request.items() if k not in ("page", "offset", "next_token")}
            if filters is not None and stable != filters:
                fail("filters changed between pages")
            filters = stable
            length = int(request["length"])
            if length <= 0 or length > (1000 if role == "campaigns" else 200):
                fail("invalid pagination length")
            offset = (int(request["page"]) - 1) * length if "page" in request else int(request.get("offset", 0))
            if offset < 0:
                fail("negative page offset")
            data_rows = data.get("data")
            if not isinstance(data_rows, list):
                fail("report rows missing")
            detail = [r for r in data_rows if r.get(id_key) is not None]
            if len(detail) > length:
                fail("page exceeds requested length")
            offsets.append((offset, len(detail)))
            rows.extend(detail)
            sources.append({"group": group.get("name", role), "offset": offset,
                            "rows": len(detail), "total": total, "trace_id": raw.get("traceId")})
        cursor = 0
        if len({offset for offset, _ in offsets}) != len(offsets):
            fail("repeated pagination offset")
        for offset, count in sorted(offsets):
            if offset != cursor:
                fail("missing, overlapping, or repeated pagination slice")
            cursor += count
        if cursor != expected:
            fail(f"incomplete {role} group: got {cursor}, expected {expected}")
        if role != "logs" and len({source_id(r[id_key]) for r in rows}) != len(rows):
            fail("duplicate object across report pages")
        if role in ("keywords", "targets"):
            entities.extend(entity(r, "keyword" if role == "keywords" else "target") for r in rows)
        elif role == "campaigns":
            campaigns.extend(campaign(r) for r in rows)
        else:
            for row in rows:
                if source_id(row["profile_id"]) != scope["profile_id"]:
                    fail("operation log profile differs from scope")
                logs.append({**row, "object_id": source_id(row["object_id"]),
                             "recent_for_preflight": group.get("recent_for_preflight") is True})
    unique(entities, "entity_id")
    unique(campaigns, "campaign_id")
    return {"scope": scope, "captured_at": document["captured_at"],
            "pagination_verified": True, "entities": entities, "campaigns": campaigns,
            "logs": logs, "sources": sources}


def recent_reductions(snapshot_data, entity_id):
    result = []
    for row in snapshot_data.get("logs", []):
        if str(row.get("object_id")) != entity_id or row.get("recent_for_preflight") is not True:
            continue
        before = next((x.get("value") for x in row.get("operate_before", []) if x.get("code") == "BID_AMOUNT"), None)
        after = next((x.get("value") for x in row.get("operate_after", []) if x.get("code") == "BID_AMOUNT"), None)
        if before not in (None, "") and after not in (None, "") and number(before) > number(after) > 0:
            result.append(row)
    return result


def config_same(left, right):
    return (left["state"] == right["state"] and
            number(left["daily_budget"]) == number(right["daily_budget"]) and
            normal_bidding(left["bidding"]) == normal_bidding(right["bidding"]))


def change_intent(candidate):
    """Validate a declared decision; these fields never confer live authorization."""
    old, new = bid(candidate["old_bid"]), bid(candidate["new_bid"])
    action = candidate.get("action", "reduce")
    if action not in ("reduce", "restore", "increase_test"):
        fail("action must be reduce, restore, or increase_test")
    if action == "reduce":
        if new >= old:
            fail("reduce requires new_bid below old_bid")
    else:
        if new <= old:
            fail("restore/increase_test requires new_bid above current old_bid")
        reference = bid(candidate.get("reference_bid"))
        # A past order and a recent zero-order count cannot substitute for diagnosis.
        for key in ("prior_change_reason", "traffic_diagnosis", "cost_diagnosis", "observation_limits"):
            ident(candidate.get(key), key)
        if action == "restore" and (old >= reference or new > reference):
            fail("restore must start below and end at or below reference_bid; use increase_test for an overshoot")
        if action == "increase_test" and new > reference:
            ident(candidate.get("above_reference_reason"), "above_reference_reason")
    source = candidate.get("decision_source", "operator_recommendation")
    if source not in ("operator_recommendation", "explicit_user_step"):
        fail("unknown decision_source")
    if source == "explicit_user_step":
        ident(candidate.get("user_instruction"), "user_instruction")
        step = bid(candidate.get("requested_step"))
        if abs(new - old) != step:
            fail("requested_step differs from the actual bid change")
    reference = bid(candidate["reference_bid"]) if candidate.get("reference_bid") is not None else None
    return {"action": action, "decision_source": source,
            "reference_bid": str(reference) if reference is not None else None,
            "above_reference_bid": reference is not None and new > reference,
            "relative_change": float((new - old) / old),
            "business_recommendation_validated": False}


def prepare(plan, current, as_of=None):
    scope = scope_of(plan)
    if scope != scope_of(current) or current.get("pagination_verified") is not True:
        fail("scope differs or snapshot pagination was not verified")
    now = stamp(as_of) if as_of else datetime.now(timezone.utc)
    age = (now - stamp(current["captured_at"])).total_seconds()
    max_age = number(plan.get("max_snapshot_age_minutes", 15), "snapshot age", positive=True) * 60
    if age < -60 or age > float(max_age):
        fail("snapshot is stale or in the future; collect it again")
    entities = unique(current["entities"], "entity_id")
    campaigns = unique(current["campaigns"], "campaign_id")
    unique(plan["candidates"], "entity_id")
    decisions = []
    for candidate in plan["candidates"]:
        c = copy.deepcopy(candidate)
        for key in ("entity_id", "campaign_id", "ad_group_id", "text", "match_type", "reason", "placement_risk"):
            ident(c.get(key), key)
        if c.get("kind") not in ("keyword", "target"):
            fail("kind must be keyword or target")
        old, new = bid(c["old_bid"]), bid(c["new_bid"])
        intent = change_intent(c)
        baseline = c["baseline_campaign"]
        normal_bidding(baseline["bidding"])
        c.update(intent, old_bid=str(old), new_bid=str(new),
                 relative_reduction=float((old - new) / old) if intent["action"] == "reduce" else None)
        e = entities.get(c["entity_id"])
        campaign_row = campaigns.get(c["campaign_id"])
        reasons = []
        if not e or not campaign_row:
            reasons.append("missing_current_object")
        else:
            if any(e.get(k) != c[k] for k in ("entity_id", "campaign_id", "ad_group_id", "kind", "text", "match_type")):
                reasons.append("entity_identity_mismatch")
            if any(obj.get(k) != scope[k] for obj in (e, campaign_row) for k in ("profile_id", "portfolio_id")):
                reasons.append("account_or_portfolio_mismatch")
            if any(e.get(k) != "enabled" for k in ("state", "campaign_state", "ad_group_state")) or campaign_row.get("state") != "enabled":
                reasons.append("not_enabled")
            if not config_same(baseline, campaign_row):
                reasons.append("campaign_configuration_changed")
            flags = [e.get(k) for k in ("is_apply_time", "is_ad_group_apply_time", "is_apply_rule")]
            flags += [campaign_row.get(k) for k in ("is_apply_time", "is_apply_rule")]
            if any(flag is not False for flag in flags):
                reasons.append("automation_present_or_unknown")
        recent = recent_reductions(current, c["entity_id"])
        if c.get("hold_for_recent_update") is True or (recent and c["action"] == "reduce"):
            reasons.append("recent_reduction_confirmed" if recent else "recent_update_unresolved")
        current_bid = bid(e["bid"]) if e and e.get("bid") is not None else None
        if current_bid is None:
            reasons.append("current_bid_missing")
        if reasons:
            status = "skipped"
        elif current_bid == new:
            status = "already_at_target"
        elif c["action"] == "reduce" and current_bid < new:
            status = "skipped"
            reasons.append("current_bid_below_target")
        elif c["action"] != "reduce" and current_bid > new:
            status = "skipped"
            reasons.append("current_bid_above_target")
        elif current_bid != old:
            status = "skipped"
            reasons.append("current_bid_changed")
        else:
            status = "ready"
        adjustments = {x["predicate"]: number(x["percentage"]) for x in baseline["bidding"].get("adjustments", [])}
        position_bids = {p: {"before": float(old * (1 + adjustments.get(p, Decimal(0)) / 100)),
                             "after": float(new * (1 + adjustments.get(p, Decimal(0)) / 100))}
                         for p in ("placementTop", "placementRestOfSearch", "placementProductPage")}
        decisions.append({**c, "status": status, "reasons": reasons,
                          "current_bid": str(current_bid) if current_bid is not None else None,
                          "before_entity": e, "before_campaign": campaign_row,
                          "recent_reduction_logs": recent, "position_bid_calculations_not_cpc": position_bids})
    ready = [x for x in decisions if x["status"] == "ready"]
    packet_size = int(plan.get("packet_size", 100))
    if not 1 <= packet_size <= 1000:
        fail("packet_size must be between 1 and 1000")
    def packet(rows, key):
        return {"profile_id": scope["profile_id"], "api_version": "adsV1", "module_name": "Mcp",
                "one_more": 0, "api_method": "put_targets", "ad_type": "sp",
                "api_params": {"targets": [{"targetId": x["entity_id"], "bid": f"{bid(x[key]):.2f}"} for x in rows]}}
    slices = [ready[i:i + packet_size] for i in range(0, len(ready), packet_size)]
    return {"scope": scope, "prepared_at": now.isoformat(), "snapshot_at": current["captured_at"],
            "requires_current_user_authorization": True, "decisions": decisions,
            "counts": dict(Counter(x["status"] for x in decisions)),
            "requests": [packet(rows, "new_bid") for rows in slices],
            "restore_requests_not_executed": [packet(rows, "current_bid") for rows in slices],
            "undo_requests_not_executed": [packet(rows, "current_bid") for rows in slices],
            "business_recommendation_validated": False}


def receipt_rows(raw):
    raw = decode(raw)
    if "items" in raw:
        return raw["items"], raw.get("success") is True
    nested = raw.get("data", {})
    rows = nested.get("data", []) if isinstance(nested, dict) else []
    ok = (raw.get("success") is True and raw.get("code") == 1 and
          nested.get("success") is True and nested.get("code") == 1)
    return rows if isinstance(rows, list) else [], ok


def verify(prepared, receipt_document, after):
    if scope_of(prepared) != scope_of(after) or after.get("pagination_verified") is not True:
        fail("post-read scope differs or pagination unverified")
    if stamp(after["captured_at"]) < stamp(prepared["prepared_at"]):
        fail("post-read snapshot predates preflight")
    entities, campaigns = unique(after["entities"], "entity_id"), unique(after["campaigns"], "campaign_id")
    receipt_index = defaultdict(list)
    packets = receipt_document.get("receipts") if isinstance(receipt_document, dict) and "receipts" in receipt_document else [receipt_document]
    for packet in packets:
        rows, top_ok = receipt_rows(packet)
        for r in rows:
            if r.get("targetId") is not None:
                receipt_index[source_id(r["targetId"])].append((r, top_ok))
    results = []
    for d in prepared["decisions"]:
        e, c = entities.get(d["entity_id"]), campaigns.get(d["campaign_id"])
        before = d.get("before_entity")
        identity_ok = bool(e and before and all(e.get(k) == before.get(k) for k in
            ("profile_id", "portfolio_id", "campaign_id", "ad_group_id", "entity_id", "kind", "text", "match_type")))
        target = d["new_bid"] if d["status"] == "ready" else d.get("current_bid")
        bid_ok = bool(e and target is not None and e.get("bid") is not None and bid(e["bid"]) == bid(target))
        state_ok = bool(e and before and all(e.get(k) == before.get(k) for k in
            ("state", "campaign_state", "ad_group_state", "is_apply_time", "is_ad_group_apply_time", "is_apply_rule")))
        config_ok = bool(c and d.get("before_campaign") and
                         all(c.get(k) == d["before_campaign"].get(k) for k in
                             ("profile_id", "portfolio_id", "campaign_id", "is_apply_time", "is_apply_rule")) and
                         config_same(c, d["before_campaign"]))
        matches = receipt_index.get(d["entity_id"], [])
        receipt_ok = False
        if len(matches) == 1:
            row, top_ok = matches[0]
            receipt_ok = (top_ok and row.get("code") == "SUCCESS" and row.get("bid") is not None and
                          bid(row["bid"]) == bid(d["new_bid"]) and
                          all(str(row[k]) == d[v] for k, v in (("campaignId", "campaign_id"), ("adGroupId", "ad_group_id")) if k in row))
        read_ok = identity_ok and bid_ok and state_ok and config_ok
        if d["status"] == "ready":
            result = "verified_changed" if read_ok and receipt_ok else "target_matches_receipt_unconfirmed" if read_ok else "needs_review"
        else:
            result = "verified_unchanged_" + d["status"] if read_ok else "skipped_object_changed_or_unavailable"
        results.append({"entity_id": d["entity_id"], "text": d["text"], "decision": d["status"],
                        "action": d.get("action", "reduce"), "reference_bid": d.get("reference_bid"),
                        "above_reference_bid": d.get("above_reference_bid", False),
                        "skip_reasons": d["reasons"], "before_bid": d.get("current_bid"),
                        "target_bid": d["new_bid"], "after_bid": e.get("bid") if e else None,
                        "identity_verified": identity_ok, "bid_verified": bid_ok,
                        "state_verified": state_ok, "campaign_config_unchanged": config_ok,
                        "receipt_verified": receipt_ok, "result": result})
    return {"scope": scope_of(prepared), "verified_at": after["captured_at"],
            "counts": dict(Counter(x["result"] for x in results)), "results": results,
            "unexpected_receipt_ids": sorted(set(receipt_index) - {x["entity_id"] for x in prepared["decisions"] if x["status"] == "ready"}),
            "automatic_retry_allowed": False}


FIELDS = ("impressions", "clicks", "spends", "orders", "sales")


def totals(rows):
    result = {k: sum((number(r[k], k) for r in rows), Decimal(0)) for k in FIELDS}
    return {k: float(v) for k, v in result.items()}


def metrics(row, days):
    values = {k: float(number(row[k], k)) for k in FIELDS}
    ratio = lambda a, b: values[a] / values[b] if values[b] else None
    return {**values, "ctr": ratio("clicks", "impressions"),
            "cpc": ratio("spends", "clicks"), "cvr": ratio("orders", "clicks"),
            "cpa": ratio("spends", "orders"), "acos": ratio("spends", "sales"),
            "impressions_per_day": values["impressions"] / days,
            "clicks_per_day": values["clicks"] / days, "orders_per_day": values["orders"] / days}


def comparison(before, after):
    return {k: (after[k] / before[k] - 1 if before.get(k) not in (None, 0) and after.get(k) is not None else None)
            for k in ("impressions_per_day", "clicks_per_day", "orders_per_day", "ctr", "cpc", "cvr", "cpa", "acos")}


def cost_status(row, target_acos, target_cpa):
    if row is None:
        return None
    allowed = min(number(row["sales"]) * target_acos, number(row["orders"]) * target_cpa)
    return {"allowed_spend_both_goals": float(allowed),
            "spend_above_allowed": float(max(Decimal(0), number(row["spends"]) - allowed)),
            "within_both_goals": row["orders"] > 0 and number(row["spends"]) <= allowed,
            "orders_present": row["orders"] > 0,
            "zero_order_cost_is_observation_only": row["orders"] == 0}


def diagnostic_signals(before, after):
    """Descriptive funnel flags, deliberately not an automatic bid recommender."""
    if before is None or after is None:
        return ["missing_period_data"]
    signals = []
    if before["orders"] > 0 and after["orders"] == 0:
        signals.append("historical_orders_current_zero_screen_only")
    if after["impressions"] > 0 and after["clicks"] == 0:
        signals.append("impressions_without_clicks; inspect_ctr_and_relevant_traffic")
    if after["impressions_per_day"] < before["impressions_per_day"]:
        signals.append("daily_impressions_lower")
    if after["clicks_per_day"] < before["clicks_per_day"]:
        signals.append("daily_clicks_lower; inspect_auctions_positions_and_interventions")
    if before["ctr"] is not None and after["ctr"] is not None and after["ctr"] < before["ctr"]:
        signals.append("ctr_lower; bid_loss_not_established")
    if (before["cvr"] is not None and after["cvr"] is not None and
            after["clicks_per_day"] >= before["clicks_per_day"] and after["cvr"] < before["cvr"]):
        signals.append("traffic_preserved_conversion_lower; inspect_offer_and_traffic_quality")
    if (all(x[k] is not None for x in (before, after) for k in ("cpc", "cpa")) and
            after["cpc"] < before["cpc"] and after["cpa"] > before["cpa"]):
        signals.append("cheaper_clicks_higher_order_cost")
    return signals


def review(document):
    scope = scope_of(document)
    selected = document["changed_entity_ids"]
    if not selected or len(set(ident(x) for x in selected)) != len(selected):
        fail("changed_entity_ids must be a non-empty unique list")
    grouped = {}
    placements = {}
    days = {}
    for name in ("before", "after"):
        period = document[name]
        days[name] = float(number(period["days"], "period days", positive=True))
        if not days[name].is_integer():
            fail("period days must be complete integer natural days")
        table = defaultdict(list)
        for row in period["entities"]:
            ident(row["entity_id"])
            if row["entity_id"] in selected:
                table[row["entity_id"]].append(row)
        grouped[name] = {eid: totals(rows) for eid, rows in table.items()}
        by_position = defaultdict(list)
        for row in period.get("placements", []):
            by_position[(ident(row["campaign_id"]), ident(row["placement"]))].append(row)
        placements[name] = {k: totals(rows) for k, rows in by_position.items()}
    target_acos = number(document["goals"]["acos"], "target acos", positive=True)
    if target_acos > 1:
        fail("ACoS must be a fraction, e.g. 0.15")
    target_cpa = number(document["goals"]["cpa"], "target CPA", positive=True)
    mature = all(document.get("attribution", {}).get(k) is True for k in ("before_mature", "after_mature"))
    comparable = document.get("context", {}).get("comparable") is True
    cutover_excluded = document.get("cutover_day_excluded") is True
    items = []
    for eid in selected:
        rows = {p: grouped[p].get(eid) for p in ("before", "after")}
        missing = any(r is None for r in rows.values())
        b = metrics(rows["before"], days["before"]) if rows["before"] else None
        a = metrics(rows["after"], days["after"]) if rows["after"] else None
        notes = []
        if missing:
            notes.append("missing_entity_period; not assumed zero")
        if not mature:
            notes.append("attribution_not_confirmed_mature")
        if not comparable or not cutover_excluded:
            notes.append("comparability_or_cutover_unconfirmed")
        before_cost = cost_status(b, target_acos, target_cpa)
        after_cost = cost_status(a, target_acos, target_cpa)
        allowed = after_cost["allowed_spend_both_goals"] if after_cost else None
        delta = comparison(b, a) if b and a else None
        if a and not a["orders"]:
            notes.append("zero_orders_not_proof_of_invalid_demand")
        if delta and delta["cpc"] is not None and delta["cvr"] is not None and delta["cpc"] < 0 and delta["cvr"] < delta["cpc"]:
            notes.append("cvr_fell_faster_than_cpc; inspect_traffic_mix")
        if delta and delta["orders_per_day"] is not None and delta["orders_per_day"] < 0:
            notes.append("daily_orders_declined; inspect_position_and_interventions")
        items.append({"entity_id": eid, "before": b, "after": a, "relative_change": delta,
                      "before_cost_status": before_cost, "after_cost_status": after_cost,
                      "diagnostic_signals": diagnostic_signals(b, a),
                      "historical_order_zero_order_screen": bool(b and a and b["clicks"] > 0 and b["orders"] > 0 and a["orders"] == 0),
                      "automatic_recovery_justified": False,
                      "after_allowed_spend_both_goals": allowed,
                      "after_within_both_goals": bool(a and a["orders"] > 0 and number(a["spends"]) <= number(allowed)),
                      "observations": notes, "sample_sufficiency": "not_inferred_from_fixed_click_or_order_threshold",
                      "action": "human_review_only"})
    position_results = []
    for key in sorted(set(placements["before"]) | set(placements["after"])):
        cid, position = key
        result = {"campaign_id": cid, "placement": position, "level": "campaign_only"}
        for name in ("before", "after"):
            row = placements[name].get(key)
            if row is None:
                result[name] = None
                continue
            denominator = totals([r for (c, _), r in placements[name].items() if c == cid])
            result[name] = metrics(row, days[name])
            result[name]["shares"] = {k: row[k] / denominator[k] if denominator[k] else None for k in ("clicks", "spends", "orders")}
        position_results.append(result)
    cohort = {}
    for name in ("before", "after"):
        cohort[name] = metrics(totals(list(grouped[name].values())), days[name])
        cohort[name]["missing_entity_ids"] = [eid for eid in selected if eid not in grouped[name]]
    return {"scope": scope, "cohort": cohort, "cohort_relative_change": comparison(cohort["before"], cohort["after"]),
            "cohort_diagnostic_signals": diagnostic_signals(cohort["before"], cohort["after"]),
            "entities": items, "placements": position_results, "attribution_confirmed_mature": mature,
            "comparable_confirmed": comparable and cutover_excluded, "causal_claim_supported": False,
            "automatic_bid_changes": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, files in (("snapshot", ["raw_pages"]), ("prepare", ["plan", "current"]),
                        ("verify", ["prepared", "receipts", "after"]), ("review", ["periods"])):
        p = sub.add_parser(name)
        for key in files:
            p.add_argument(key)
        p.add_argument("--out", required=True)
        if name == "prepare":
            p.add_argument("--as-of", help="explicit ISO time for reproducible replay, not live freshness bypass")
    args = parser.parse_args()
    read = lambda p: json.loads(Path(p).read_text(encoding="utf-8-sig"))
    try:
        if args.command == "snapshot":
            result = snapshot(read(args.raw_pages))
        elif args.command == "prepare":
            result = prepare(read(args.plan), read(args.current), args.as_of)
        elif args.command == "verify":
            result = verify(read(args.prepared), read(args.receipts), read(args.after))
        else:
            result = review(read(args.periods))
        destination = Path(args.out)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(json.dumps({"output": str(destination), "counts": result.get("counts")}, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
