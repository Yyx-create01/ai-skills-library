#!/usr/bin/env python3
"""Offline preparation and verification for Lingxing SP keyword tests (stdlib only)."""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def dec(value, label="number", minimum=Decimal("0")):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InputError(f"{label}: invalid number") from None
    require(result.is_finite() and result >= minimum, f"{label}: invalid range")
    return result


def money(value):
    result = dec(value)
    require(result == result.quantize(Decimal("0.01")), "Money must use at most 2 decimals")
    return result


def norm(text):
    require(isinstance(text, str) and text.strip(), "Keyword text must be nonempty")
    # Keep slash and hyphen semantics distinct; never silently rewrite a rejected word.
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def ident(value, label):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value),
            f"{label} must be a positive integer string")
    return value


def match(value):
    require(isinstance(value, str), "Missing keyword match")
    result = value.upper()
    require(result in ("EXACT", "PHRASE", "BROAD"), f"Unsupported match: {value}")
    return result


def key(row):
    return norm(row.get("text")), match(row.get("match"))


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def rows_from(payload):
    """Unwrap successful MCP reports, preserving report-specific success conventions."""
    for _ in range(10):
        if isinstance(payload, list):
            require(all(isinstance(x, dict) for x in payload), "Report rows must be objects")
            return payload
        require(isinstance(payload, dict), "Report has no row array")
        require(not payload.get("isError"), "MCP isError")
        require(payload.get("success") is not False, "Report success=false")
        if "code" in payload:
            require(payload["code"] in (0, 1, "0", "1"), "Report error code")
        require(not payload.get("next_token"), "Incomplete report: fetch remaining pages first")
        if isinstance(payload.get("data"), list):
            count = payload.get("recordsFiltered", payload.get("total"))
            if count is not None:
                require(int(count) <= len(payload["data"]), "Incomplete report: total exceeds returned rows")
        if "content" in payload:
            blocks = [x["text"] for x in payload["content"] if x.get("type") == "text"]
            require(len(blocks) == 1, "Expected one JSON text report block")
            payload = json.loads(blocks[0])
        elif "data" in payload:
            payload = payload["data"]
        elif "list" in payload:
            payload = payload["list"]
        else:
            raise InputError("Report has no data/list array")
    raise InputError("Report wrapper too deep")


def preflight(plan):
    require(isinstance(plan, dict), "Plan must be an object")
    ident(plan.get("profile_id"), "profile_id")
    ident(plan.get("portfolio_id"), "portfolio_id")
    require(isinstance(plan.get("asin"), str) and re.fullmatch(r"[A-Z0-9]{10}", plan["asin"]), "Invalid child ASIN")
    for field in ("sku", "currency", "site_timezone"):
        require(isinstance(plan.get(field), str) and plan[field].strip(), f"Missing {field}")
    try:
        start = date.fromisoformat(plan["start_date"])
        end = date.fromisoformat(plan["end_date"]) if plan.get("end_date") else None
    except (KeyError, ValueError, TypeError):
        raise InputError("Invalid start_date/end_date") from None
    require(end is None or start <= end, "end_date before start_date")
    # Python on Windows can lack IANA tzdata. Validate syntax, warn instead of importing a dependency.
    warnings = []
    try:
        ZoneInfo(plan["site_timezone"])
    except ZoneInfoNotFoundError:
        require(re.fullmatch(r"[A-Za-z_+-]+(?:/[A-Za-z_+-]+)+|UTC", plan["site_timezone"]), "Invalid timezone")
        warnings.append("Timezone database unavailable or zone unknown; verify site_timezone in MCP before execution")
    budget_mode = plan.get("budget_mode", "cumulative")
    require(budget_mode in ("daily_only", "cumulative"), "Unknown budget_mode")
    if budget_mode == "cumulative":
        for field in ("stop_owner", "stop_evidence"):
            require(isinstance(plan.get(field), str) and plan[field].strip(), f"Missing {field}")
        require(plan.get("stop_method") in ("manual", "automatic"), "Unresolved cumulative stop method")
        require(money(plan.get("first_round_limit")) > 0, "first_round_limit must be positive")
    else:
        require(plan.get("budget_authorization"), "daily_only needs current budget_authorization")
        require(plan.get("first_round_limit") is None, "daily_only cannot silently discard a cumulative limit")
    cap = money(plan.get("daily_budget_limit"))
    require(cap > 0, "daily_budget_limit must be positive")
    campaigns = plan.get("campaigns")
    require(isinstance(campaigns, list) and campaigns, "No campaigns")
    names, campaign_ids, group_ids = set(), set(), set()
    existing = {key(x) for x in plan.get("existing_keywords", [])}
    all_targets, duplicate_targets, summaries = set(), [], []
    total = Decimal(0)
    for c in campaigns:
        name = c.get("name")
        require(isinstance(name, str) and name.strip() and name not in names, "Missing/duplicate campaign name")
        names.add(name)
        for field, seen in (("campaign_id", campaign_ids), ("ad_group_id", group_ids)):
            if field in c:
                value = ident(c[field], field)
                require(value not in seen, f"Duplicate {field}")
                seen.add(value)
        require(c.get("bid_strategy") in ("MANUAL", "LEGACY_FOR_SALES"), "Helper supports fixed or down-only bids")
        budget, default_bid = money(c.get("budget")), money(c.get("default_bid"))
        require(budget > 0 and default_bid > 0, "budget/default_bid must be positive")
        total += budget
        placements = c.get("placements")
        require(isinstance(placements, dict) and set(placements) == {"top", "rest", "product"}, "Explicit top/rest/product required")
        require(all(type(p) is int and 0 <= p <= 900 for p in placements.values()), "Placement percentage must be integer 0..900")
        require(not c.get("audience_adjustments") and not c.get("other_bid_adjustments"), "Unsupported extra bid adjustments")
        words = c.get("keywords")
        require(isinstance(words, list) and words, "Campaign has no keywords")
        own, effective = set(), []
        for word in words:
            k = key(word)
            require(k not in own, f"Duplicate keyword in {name}: {k}")
            own.add(k)
            if k in existing:
                require(plan.get("allow_existing_overlap") is True and plan.get("existing_overlap_reason"), f"Already targeted for this product: {k}")
                warnings.append(f"Authorized existing same-match overlap retained: {k}")
            if k in all_targets:
                duplicate_targets.append({"text": word["text"], "match": k[1]})
            all_targets.add(k)
            require(word.get("source") in ("historical", "external", "constructed"), "Keyword source required")
            bid = money(word.get("bid"))
            require(bid > 0, "Keyword bid must be positive")
            if bid != default_bid:
                warnings.append(f"{name}: independent bid differs from group default for {word['text']}")
            effective.append({"text": word["text"], "match": k[1], "base_bid": float(bid),
                              "placement_bids": {p: float(bid * (1 + Decimal(v) / 100)) for p, v in placements.items()}})
            if "/" in word["text"]:
                warnings.append(f"{name}: slash in keyword; platform acceptance must be verified")
        summaries.append({"name": name, "budget": float(budget), "keyword_count": len(words), "effective_bids": effective})
    require(total <= cap, "Total campaign budgets exceed daily_budget_limit")
    require(not duplicate_targets, f"Duplicate same-match targets across new campaigns: {duplicate_targets}")
    if "historical_cpc" in plan:
        hist = dec(plan["historical_cpc"])
        require(hist > 0, "historical_cpc must be positive")
        for c in summaries:
            c["bid_to_historical_cpc"] = [round(w["base_bid"] / float(hist), 4) for w in c["effective_bids"]]
    warnings.extend(["Daily budgets are not hard spend caps", "Script does not enforce cumulative spend or authorize advertising"])
    return {"ok": True, "authorization": "not_assessed", "platform_acceptance": "not_assessed", "daily_budget_total": float(total), "first_round_limit": float(money(plan["first_round_limit"])) if budget_mode == "cumulative" else None,
            "campaigns": summaries, "warnings": warnings}


def placements(payload, ids):
    selected = set(ids)
    require(selected, "Select at least one campaign ID")
    rows = rows_from(payload)
    totals, seen, found = defaultdict(lambda: defaultdict(Decimal)), set(), set()
    for r in rows:
        cid = r.get("campaign_id")
        if cid is None or str(cid) not in selected:
            continue
        cid, place = str(cid), r.get("placement") or r.get("placement_type")
        require(isinstance(place, str) and place, "Missing placement")
        require((cid, place) not in seen, "Duplicate campaign/placement; use one aggregate period, no summary duplication")
        seen.add((cid, place))
        found.add(cid)
        for dst, aliases in {"impressions": ("impressions",), "clicks": ("clicks",), "spend": ("spends", "cost"),
                             "orders": ("orders",), "sales": ("sales",)}.items():
            vals = [r[a] for a in aliases if a in r]
            require(vals, f"Missing {dst}")
            number = dec(vals[0], dst)
            if dst in ("impressions", "clicks", "orders"):
                require(number == number.to_integral_value(), f"{dst} must be a count")
            totals[place][dst] += number
    require(found == selected, f"Campaigns missing from report: {sorted(selected - found)}")
    result = []
    for place, t in sorted(totals.items()):
        row = {"placement": place, **{k: float(v) for k, v in t.items()}}
        for metric, numerator, denominator in (("cpc", "spend", "clicks"), ("cvr", "orders", "clicks"),
                                                ("cpa", "spend", "orders"), ("acos", "spend", "sales")):
            row[metric] = float(t[numerator] / t[denominator]) if t[denominator] else None
        result.append(row)
    return {"campaign_ids": sorted(selected), "sku_attribution": "unverified", "period": "supplied_report_period",
            "rows": result, "note": "Ratios are fractions; small samples do not establish an optimal premium"}


def identity(plan, actual):
    preflight(plan)
    require(isinstance(actual, dict), "Readback must be an object")
    for field in ("campaigns", "groups", "products", "keywords"):
        require(isinstance(actual.get(field), list), f"Missing readback {field}")
    def one(rows, field, value):
        selected = [r for r in rows if r.get(field) == value]
        require(len(selected) == 1, f"Expected exactly one {field}={value}")
        return selected[0]
    out = []
    for c in plan["campaigns"]:
        cid = ident(c.get("campaign_id"), "campaign_id")
        gid = ident(c.get("ad_group_id"), "ad_group_id")
        a = one(actual["campaigns"], "campaign_id", cid)
        g = one(actual["groups"], "ad_group_id", gid)
        require(a.get("profile_id") == plan["profile_id"] and a.get("portfolio_id") == plan["portfolio_id"], "Campaign account/portfolio mismatch")
        require(a.get("name") == c["name"], "Campaign name mismatch")
        require(a.get("bid_strategy") == c["bid_strategy"] and not a.get("audience_adjustments") and not a.get("other_bid_adjustments"), "Unsupported/mismatched live bid settings")
        require(a.get("state", "").upper() in ("ENABLED", "PAUSED"), "Campaign cannot be resumed")
        require(g.get("campaign_id") == cid, "Group campaign mismatch")
        products = [p for p in actual["products"] if p.get("campaign_id") == cid and str(p.get("state", "")).upper() != "ARCHIVED"]
        require(len(products) == 1, "Expected one non-archived product per campaign")
        product = products[0]
        require(product.get("ad_group_id") == gid and product.get("asin") == plan["asin"] and product.get("sku") == plan["sku"] and product.get("state", "").upper() == "ENABLED", "Product identity/state mismatch")
        keywords = [w for w in actual["keywords"] if w.get("campaign_id") == cid and str(w.get("state", "")).upper() != "ARCHIVED"]
        keys = [key(w) for w in keywords]
        require(len(keys) == len(set(keys)) and set(keys) == {key(w) for w in c["keywords"]}, "Keyword set mismatch")
        require(all(w.get("ad_group_id") == gid and w.get("state", "").upper() == "ENABLED" for w in keywords), "Keyword ownership/state mismatch")
        require(g.get("state", "").upper() == "ENABLED", "Group not enabled")
        for word in keywords:
            ident(word.get("keyword_id"), "keyword_id")
        out.append((c, a, g, {key(w): w for w in keywords}))
    ids = [w["keyword_id"] for _, _, _, words in out for w in words.values()]
    require(len(ids) == len(set(ids)), "Duplicate keyword IDs across campaigns")
    return out


def verify(plan, actual, expected_state="ENABLED", ignore_state=False):
    differences = []
    for c, a, g, words in identity(plan, actual):
        cid = c["campaign_id"]
        if not ignore_state and a.get("state", "").upper() != expected_state:
            differences.append(f"{cid}: campaign state")
        for field, expected in (("budget", c["budget"]),):
            if money(a.get(field)) != money(expected):
                differences.append(f"{cid}: {field}")
        if money(g.get("default_bid")) != money(c["default_bid"]):
            differences.append(f"{cid}: default_bid")
        for field in ("start_date", "end_date"):
            if a.get(field) != plan.get(field):
                differences.append(f"{cid}: {field}")
        if a.get("placements") != c["placements"]:
            differences.append(f"{cid}: placements")
        for word in c["keywords"]:
            if money(words[key(word)].get("bid")) != money(word["bid"]):
                differences.append(f"{cid}: bid {word['text']}")
    return {"ok": not differences, "differences": differences, "expected_state": "unchanged" if ignore_state else expected_state}


def wrapper(profile, method, field, items):
    return {"toolId": f"{method}_sp", "params": {"profile_id": profile, "api_version": "adsV1", "module_name": "Mcp",
            "one_more": 0, "api_method": method, "ad_type": "sp", "api_params": {field: items}}}


def requests(plan, actual, kind):
    entries = identity(plan, actual)
    if kind == "activate":
        checked = verify(plan, actual, ignore_state=True)
        require(checked["ok"], f"Cannot activate mismatched configuration: {checked['differences']}")
        require(all(a.get("state", "").upper() in ("PAUSED", "ENABLED") for _, a, _, _ in entries), "Cannot activate unknown/archived state")
        packets = [wrapper(plan["profile_id"], "put_campaigns", "campaigns", [{"campaignId": c["campaign_id"], "state": "ENABLED"} for c, _, _, _ in entries])]
    elif kind == "bids":
        targets = [{"targetId": words[key(w)]["keyword_id"], "bid": str(money(w["bid"]))} for c, _, _, words in entries for w in c["keywords"]]
        groups = [{"adGroupId": c["ad_group_id"], "defaultBid": str(money(c["default_bid"]))} for c, _, _, _ in entries]
        packets = [wrapper(plan["profile_id"], "put_adGroups", "adGroups", groups), wrapper(plan["profile_id"], "put_targets", "targets", targets)]
    else:
        enum = {"top": "PLACEMENT_TOP", "rest": "PLACEMENT_REST_OF_SEARCH", "product": "PLACEMENT_PRODUCT_PAGE"}
        packets = [wrapper(plan["profile_id"], "put_campaigns", "campaigns", [{"campaignId": c["campaign_id"], "dynamicBidding": {"placementBidding": [{"placement": enum[p], "percentage": v} for p, v in c["placements"].items()]}} for c, _, _, _ in entries])]
    for packet in packets:
        require(all(len(v) <= 1000 for v in packet["params"]["api_params"].values()), "Batch exceeds 1000; split and reconcile before retry")
    return {"draft_only": True, "requires": ["Current MCP search schema", "Current user authorization", "Entity-level receipts and readback"], "requests": packets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("preflight", "placements", "verify", "requests"):
        p = sub.add_parser(name)
        p.add_argument("input")
        p.add_argument("--out")
        if name in ("verify", "requests"):
            p.add_argument("readback")
        if name == "placements":
            p.add_argument("--campaign-id", action="append", required=True)
        if name == "verify":
            p.add_argument("--expected-state", choices=("PAUSED", "ENABLED"), default="ENABLED")
        if name == "requests":
            p.add_argument("--kind", choices=("bids", "placements", "activate"), required=True)
    args = parser.parse_args()
    try:
        payload = read(args.input)
        if args.command == "preflight":
            result = preflight(payload)
        elif args.command == "placements":
            result = placements(payload, args.campaign_id)
        elif args.command == "verify":
            result = verify(payload, read(args.readback), args.expected_state)
        else:
            result = requests(payload, read(args.readback), args.kind)
        status = 2 if result.get("ok") is False else 0
    except (InputError, OSError, json.JSONDecodeError) as exc:
        result, status = {"ok": False, "error": str(exc)}, 2
    rendered = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return status


if __name__ == "__main__":
    sys.exit(main())
