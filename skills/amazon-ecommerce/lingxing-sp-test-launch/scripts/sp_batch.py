#!/usr/bin/env python3
"""Offline grouping, byte-bounded MCP requests and entity-level creation ledger."""
import argparse
import copy
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import sp_test as s


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def group(queue, settings):
    s.require(isinstance(queue, list) and queue, "Empty queue")
    count = settings.get("campaign_count")
    s.require(type(count) is int and 1 <= count <= len(queue), "campaign_count must be between 1 and number of targets")
    buckets, seen = defaultdict(list), set()
    for word in queue:
        text = word.get("text", word.get("term"))
        key = (s.norm(text), s.match(word.get("match")))
        s.require(key not in seen, "Duplicate normalized text/match in queue")
        seen.add(key)
        s.require(word.get("theme") and word.get("evidence"), "Reviewed theme/evidence required for each queue word")
        s.require(word.get("source") in ("historical", "external", "constructed"), "Source required")
        buckets[(word["theme"], key[1])].append({"text": text, "match": key[1], "bid": float(s.money(settings["base_bid"])), "source": word["source"], "evidence": word["evidence"], "source_kind": word.get("kind")})
    s.require(count >= len(buckets), "Requested activity count is smaller than distinct themes/matches; review theme merges explicitly")
    parts = {k: 1 for k in buckets}
    while sum(parts.values()) < count:
        available = [k for k in buckets if parts[k] < len(buckets[k])]
        best = min(available, key=lambda k: (-len(buckets[k])/parts[k], k))
        parts[best] += 1
    p = {k: copy.deepcopy(v) for k, v in settings.items() if k not in ("campaign_count", "campaign_budget", "base_bid", "name_prefix", "placements", "bid_strategy")}
    p["campaigns"] = []
    index = 0
    for (theme, matching), words in sorted(buckets.items()):
        words.sort(key=lambda w:s.norm(w["text"]))
        n = parts[(theme, matching)]
        for j in range(n):
            index += 1
            chunk = words[j::n]
            name = f"{settings['name_prefix']}-{index:02d}-{matching}-{theme}"
            s.require(len(name) <= 128, "Campaign name too long")
            p["campaigns"].append({"local_key": f"c{index:03d}", "name": name, "ad_group_name": f"{settings['sku']}-{index:02d}-{matching}", "theme": theme, "budget": settings["campaign_budget"], "default_bid": settings["base_bid"], "bid_strategy": settings["bid_strategy"], "placements": settings["placements"], "keywords": chunk})
    checked = s.preflight(p)
    p["summary"] = {"campaign_count": len(p["campaigns"]), "keyword_count": len(queue), "daily_budget_total": checked["daily_budget_total"], "minimum_words": min(len(c["keywords"]) for c in p["campaigns"]), "maximum_words": max(len(c["keywords"]) for c in p["campaigns"])}
    return p


def new_ledger(plan):
    return {"version": 1, "plan_sha256": digest(plan), "entities": {}, "receipts": []}


def validate_ledger(plan, ledger):
    s.preflight(plan)
    s.require(ledger.get("plan_sha256") == digest(plan), "Plan changed: review/migrate successful IDs before creating against a revised plan")
    s.require(isinstance(ledger.get("entities"), dict), "Invalid ledger")


def entity_key(stage, c, i=None):
    return stage+":"+c["local_key"]+(":"+str(i) if i is not None else "")


def success_id(ledger, key):
    row = ledger["entities"].get(key, {})
    s.require(row.get("status") == "success" and row.get("id"), f"Successful dependency missing: {key}")
    return row["id"]


def split_packets(tool_id, fixed, field, items, bindings, stage, max_items, max_bytes, plan):
    packets, current, own = [], [], []
    def make(rows, maps):
        request = {"toolId": tool_id, "params": {**fixed, field: rows}}
        packet = {"stage": stage, "plan_sha256": digest(plan), "request": request, "bindings": maps}
        packet["packet_id"] = digest(packet)
        return packet
    for item, binding in zip(items, bindings):
        candidate = make(current+[item], own+[binding])
        if current and (len(current) >= max_items or len(json.dumps(candidate, ensure_ascii=False).encode()) > max_bytes):
            packets.append(make(current, own)); current, own = [], []
        current.append(item); own.append(binding)
        s.require(len(json.dumps(make(current, own), ensure_ascii=False).encode()) <= max_bytes, "One item exceeds transport limit")
    if current:
        packets.append(make(current, own))
    return packets


def prepare(plan, ledger, stage, max_items=40, max_bytes=20000, readback=None):
    validate_ledger(plan, ledger)
    s.require(type(max_items) is int and 1 <= max_items <= 1000 and max_bytes >= 1024, "Invalid batch limits")
    s.require(not any(r.get("status") == "unknown" for r in ledger["entities"].values()), "Unknown outcome present: query actual IDs before retry; do not recreate")
    items, bindings = [], []
    profile = plan["profile_id"]
    if stage == "activate":
        actual_plan = copy.deepcopy(plan)
        for c in actual_plan["campaigns"]:
            c["campaign_id"] = success_id(ledger, entity_key("campaigns", c))
            c["ad_group_id"] = success_id(ledger, entity_key("groups", c))
            success_id(ledger, entity_key("ads", c))
            for i in range(len(c["keywords"])):
                success_id(ledger, entity_key("keywords", c, i))
        s.require(readback is not None, "Activation draft requires independent readback")
        checked = s.verify(actual_plan, readback, ignore_state=True)
        s.require(checked["ok"], f"Activation readback mismatch: {checked['differences']}")
        for c in actual_plan["campaigns"]:
            expected_ad = success_id(ledger, entity_key("ads", c))
            products = [r for r in readback["products"] if r.get("campaign_id") == c["campaign_id"] and r.get("ad_group_id") == c["ad_group_id"] and r.get("ad_id") == expected_ad]
            s.require(len(products) == 1, "Readback product-ad ID differs from creation ledger")
            for i, word in enumerate(c["keywords"]):
                expected_id = success_id(ledger, entity_key("keywords", c, i))
                found = [r for r in readback["keywords"] if r.get("keyword_id") == expected_id and r.get("campaign_id") == c["campaign_id"] and r.get("ad_group_id") == c["ad_group_id"] and s.key(r) == s.key(word)]
                s.require(len(found) == 1, "Readback target IDs differ from creation ledger")
        packet = s.requests(actual_plan, readback, "activate")["requests"][0]
        return {"draft_only": True, "stage": stage, "requests": [packet], "note": "Execute only within current authorization; activation also requires per-item receipt and post-update readback."}
    for c in plan["campaigns"]:
        if stage == "campaigns":
            stamp = plan.get("start_datetime")
            s.require(isinstance(stamp, str) and stamp.endswith("Z"), "start_datetime must be an explicit UTC RFC3339 string")
            dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            s.require(dt.tzinfo is not None, "Naive campaign start")
            end_stamp = plan.get("end_datetime")
            s.require(bool(plan.get("end_date")) == bool(end_stamp), "end_date and end_datetime must be supplied together")
            if end_stamp:
                s.require(isinstance(end_stamp, str) and end_stamp.endswith("Z"), "end_datetime must be explicit UTC")
                end_dt = datetime.fromisoformat(end_stamp.replace("Z", "+00:00"))
                s.require(end_dt >= dt, "End time before start time")
            try:
                tz = s.ZoneInfo(plan["site_timezone"])
            except s.ZoneInfoNotFoundError:
                tz = None
            if tz:
                s.require(dt.astimezone(tz).date().isoformat() == plan["start_date"], "start_datetime does not match site start_date")
                if end_stamp:
                    s.require(end_dt.astimezone(tz).date().isoformat() == plan["end_date"], "end_datetime does not match site end_date")
            item = {"adProduct": "SPONSORED_PRODUCTS", "marketplaceScope": "SINGLE_MARKETPLACE", "marketplaces": [plan["marketplace"]], "name": c["name"], "state": "PAUSED", "startDateTime": stamp, "portfolioId": plan["portfolio_id"], "autoCreationSettings": {"autoCreateTargets": False}, "budgets": [{"budgetType": "MONETARY", "recurrenceTimePeriod": "DAILY", "budgetValue": {"monetaryBudgetValue": {"monetaryBudget": {"value": float(s.money(c["budget"]))}}}}], "optimizations": {"bidSettings": {"bidStrategy": "SALES_DOWN_ONLY" if c["bid_strategy"] == "LEGACY_FOR_SALES" else "MANUAL", "bidAdjustments": {"placementBidAdjustments": [{"placement": {"top": "TOP_OF_SEARCH", "rest": "REST_OF_SEARCH", "product": "PRODUCT_PAGE"}[k], "percentage": v} for k, v in c["placements"].items() if v]}}}}
            if plan.get("end_datetime"):
                item["endDateTime"] = plan["end_datetime"]
            rows = [(entity_key(stage, c), item)]
        else:
            cid = success_id(ledger, entity_key("campaigns", c))
            if stage == "groups":
                rows = [(entity_key(stage, c), {"adProduct": "SPONSORED_PRODUCTS", "campaignId": cid, "name": c["ad_group_name"], "state": "ENABLED", "bid": {"defaultBid": c["default_bid"]}})]
            else:
                gid = success_id(ledger, entity_key("groups", c))
                if stage == "ads":
                    rows = [(entity_key(stage, c), {"adGroupId": gid, "adProduct": "SPONSORED_PRODUCTS", "adType": "PRODUCT_AD", "state": "ENABLED", "creative": {"productCreative": {"productCreativeSettings": {"advertisedProduct": {"productId": plan["sku"], "productIdType": "SKU"}}}}})]
                else:
                    success_id(ledger, entity_key("ads", c))
                    rows = [(entity_key(stage, c, i), {"campaignId": cid, "adGroupId": gid, "keyword": w["text"], "matchType": w["match"], "state": "ENABLED", "bid": w["bid"]}) for i, w in enumerate(c["keywords"])]
        for key, item in rows:
            prior = ledger["entities"].get(key)
            if prior and prior.get("status") == "success":
                continue
            items.append(item); bindings.append({"key": key, "item": item})
    tool_id, field = {"campaigns": ("advertising_create_sp_campaign", "campaigns"), "groups": ("advertising_create_sp_ad_group", "adGroups"), "ads": ("advertising_create_sp_ad", "ads"), "keywords": ("advertising_sp_add_keywords", "keywords")}[stage]
    fixed = {"sid": str(plan["sid"])} if stage == "keywords" and plan.get("sid") else ({"profileId": int(profile)} if stage == "keywords" else {"profile_id": profile})
    packets = split_packets(tool_id, fixed, field, items, bindings, stage, max_items, max_bytes, plan)
    return {"draft_only": True, "stage": stage, "item_count": len(items), "packet_count": len(packets), "requests": packets, "note": "Persist each packet and receipt. Current MCP schema, account/product lookup, name check and current authorization remain required."}


def receipt_body(payload):
    for _ in range(10):
        s.require(isinstance(payload, dict) and not payload.get("isError"), "Transport/timeout/error receipt is unknown; query before retry")
        s.require(payload.get("success") is not False, "Outer failure is not per-item evidence")
        if "code" in payload:
            s.require(payload["code"] in (0, 1, "0", "1"), "Outer error code is not per-item success")
        if "apiResult" in payload or isinstance(payload.get("success"), list):
            return payload
        if isinstance(payload.get("data"), list):
            return {"apiResult": payload["data"]}
        if "content" in payload:
            blocks = [x["text"] for x in payload["content"] if x.get("type") == "text"]
            s.require(len(blocks) == 1, "Expected JSON receipt")
            payload = json.loads(blocks[0])
        else:
            payload = payload.get("data")
    raise s.InputError("Receipt wrapper too deep")


def record(plan, ledger, packet, receipt):
    validate_ledger(plan, ledger)
    s.require(packet.get("plan_sha256") == digest(plan), "Packet plan mismatch")
    check = {k:v for k,v in packet.items() if k != "packet_id"}
    s.require(packet.get("packet_id") == digest(check), "Packet changed after prepare")
    stage, bindings = packet["stage"], packet["bindings"]
    s.require(stage in ("campaigns", "groups", "ads", "keywords"), "Not a creation receipt")
    out = copy.deepcopy(ledger)
    if packet["packet_id"] in out["receipts"]:
        return out
    try:
        body = receipt_body(receipt)
        if "apiResult" in body:
            successes = [r for r in body["apiResult"] if r.get("code") == "SUCCESS"]
            failures = [r for r in body["apiResult"] if r.get("code") != "SUCCESS"]
        else:
            successes, failures = body.get("success", []), body.get("error", [])
        evidence = {}
        for ok, records in ((True, successes), (False, failures)):
            for r in records:
                i = r.get("index")
                s.require(type(i) is int and 0 <= i < len(bindings) and i not in evidence, "Invalid/duplicate response index")
                evidence[i] = (ok, r)
        for i, binding in enumerate(bindings):
            old = out["entities"].get(binding["key"])
            s.require(not old or old.get("status") != "success", "Refuse overwriting a successful ID")
            if i not in evidence:
                out["entities"][binding["key"]] = {"status": "unknown", "packet_id": packet["packet_id"]}
                continue
            ok, raw = evidence[i]
            if not ok:
                out["entities"][binding["key"]] = {"status": "failed", "packet_id": packet["packet_id"], "error": raw}
                continue
            r, item = raw.get("target", raw), binding["item"]
            field = {"campaigns": "campaignId", "groups": "adGroupId", "ads": "adId", "keywords": "targetId"}[stage]
            value = s.ident(str(r.get(field, r.get("keywordId", ""))), field)
            for parent in ("campaignId", "adGroupId"):
                if parent in item:
                    s.require(str(r.get(parent)) == str(item[parent]), "Response parent-ID mismatch")
            if stage in ("campaigns", "groups"):
                s.require(r.get("name") == item["name"], "Response name mismatch")
            if stage == "keywords":
                detail = r.get("targetDetails", {}).get("keywordTarget", {})
                s.require(detail.get("keyword") == item["keyword"] and detail.get("matchType") == item["matchType"], "Response keyword/match mismatch")
                s.require(s.money(r.get("bid", {}).get("bid")) == s.money(item["bid"]), "Response bid mismatch")
            s.require(r.get("state") == item["state"], "Response state mismatch")
            if stage == "ads":
                product = r.get("creative", {}).get("productCreative", {}).get("productCreativeSettings", {}).get("advertisedProduct", {})
                s.require(product.get("productId") == plan["sku"] and product.get("resolvedProductId") == plan["asin"], "Resolved advertised SKU/ASIN mismatch")
            s.require(not any(x.get("id") == value for key, x in out["entities"].items() if key.startswith(stage+":")), "Repeated successful entity ID")
            out["entities"][binding["key"]] = {"status": "success", "id": value, "packet_id": packet["packet_id"]}
    except (s.InputError, ValueError, TypeError, KeyError) as exc:
        # An uncertain response must not erase known successes or be treated as safe to resend.
        for binding in bindings:
            if out["entities"].get(binding["key"], {}).get("status") != "success":
                out["entities"][binding["key"]] = {"status": "unknown", "packet_id": packet["packet_id"], "reason": str(exc)}
    out["receipts"].append(packet["packet_id"])
    return out


def save(path, data):
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name+".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    temp.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("group"); p.add_argument("queue"); p.add_argument("--settings", required=True)
    p = sub.add_parser("prepare"); p.add_argument("plan"); p.add_argument("--ledger", required=True); p.add_argument("--stage", choices=("campaigns", "groups", "ads", "keywords", "activate"), required=True); p.add_argument("--readback"); p.add_argument("--max-items", type=int, default=40); p.add_argument("--max-bytes", type=int, default=20000)
    p = sub.add_parser("record"); p.add_argument("plan"); p.add_argument("ledger"); p.add_argument("packet"); p.add_argument("receipt")
    for p in sub.choices.values():
        p.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        if args.command == "group":
            result = group(s.read(args.queue), s.read(args.settings))
        else:
            plan = s.read(args.plan)
            ledger = s.read(args.ledger) if Path(args.ledger).exists() else new_ledger(plan)
            if args.command == "prepare":
                result = prepare(plan, ledger, args.stage, args.max_items, args.max_bytes, s.read(args.readback) if args.readback else None)
            else:
                result = record(plan, ledger, s.read(args.packet), s.read(args.receipt))
        save(args.out, result)
        unknown = sum(x.get("status") == "unknown" for x in result.get("entities", {}).values())
        print(json.dumps({"ok": not unknown, "unknown_entities": unknown, "summary": result.get("summary"), "packet_count": result.get("packet_count")}, ensure_ascii=False))
        return 2 if unknown else 0
    except (s.InputError, OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
