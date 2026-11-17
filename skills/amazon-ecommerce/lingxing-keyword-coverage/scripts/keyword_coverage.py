#!/usr/bin/env python3
"""Offline keyword-pool reconciliation and current-Exact performance audit."""
import argparse
import csv
import json
import math
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def norm(text):
    require(isinstance(text, str) and text.strip(), "Empty keyword text")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def ident(value):
    require(isinstance(value, (str, int)) and not isinstance(value, bool), "ID must be a decimal string/integer")
    value = str(value)
    require(re.fullmatch(r"[1-9][0-9]*", value), "Invalid decimal ID")
    return value


def number(value, positive=False):
    if value is None:
        return None
    require(not isinstance(value, bool), "Boolean is not a metric/bid")
    value = float(value)
    require(math.isfinite(value) and (value > 0 if positive else value >= 0), "Invalid nonnegative metric or positive bid")
    return value


def page_rows(bundle, label):
    require(isinstance(bundle, dict), f"{label}: missing page bundle")
    total, pages = bundle.get("total"), bundle.get("pages")
    require(type(total) is int and total >= 0, f"{label}: invalid total")
    require(isinstance(pages, list) and pages, f"{label}: empty pages; use one empty page for zero results")
    rows, seen = [], set()
    for index, page in enumerate(pages, 1):
        require(type(page.get("page")) is int and page["page"] == index, f"{label}: nonconsecutive pages")
        records = page.get("records")
        require(isinstance(records, list), f"{label}: records must be a list")
        for raw in records:
            row = dict(raw)
            key = ident(row.get("keyword_id"))
            require(key not in seen, f"{label}: duplicate keyword_id {key}; verify paging, do not silently deduplicate")
            seen.add(key)
            row["keyword_id"] = key
            rows.append(row)
    require(len(rows) == total, f"{label}: expected {total} detail rows, received {len(rows)}")
    return rows


def state(value):
    require(isinstance(value, str), "Missing entity state")
    value = value.casefold()
    require(value in ("enabled", "paused", "archived", "unknown"), "Unsupported entity state")
    return value


def active(row):
    return all(row[key] == "enabled" for key in ("state", "campaign_state", "ad_group_state"))


def read_snapshot(data, scope):
    snap = data.get("snapshot", {})
    require(ident(snap.get("profile_id")) == scope["profile_id"], "Snapshot account mismatch")
    stamp = datetime.fromisoformat(snap.get("fetched_at", "").replace("Z", "+00:00"))
    require(stamp.tzinfo is not None and stamp.utcoffset() is not None, "Snapshot needs timezone-aware fetched_at")
    groups = {}
    for raw in snap.get("groups", []):
        group = dict(raw)
        gid = ident(group.get("ad_group_id"))
        require(gid not in groups, "Duplicate ad group configuration")
        group["campaign_id"] = ident(group.get("campaign_id"))
        skus = group.get("skus")
        require(isinstance(skus, list) and skus and all(isinstance(x, str) and x for x in skus), "Missing independent group SKU list")
        require(scope["sku"] in skus and group.get("evidence"), "Group must contain target SKU and product-ad evidence")
        group["mixed"] = len(set(skus)) > 1
        groups[gid] = group
    targets = page_rows(snap, "snapshot")
    for row in targets:
        row["ad_group_id"], row["campaign_id"] = ident(row.get("ad_group_id")), ident(row.get("campaign_id"))
        group = groups.get(row["ad_group_id"])
        require(group and group["campaign_id"] == row["campaign_id"], "Target group/campaign identity mismatch")
        row["norm"] = norm(row.get("text"))
        require(isinstance(row.get("match"), str), "Missing match type")
        row["match"] = row["match"].upper()
        require(row["match"] in ("EXACT", "PHRASE", "BROAD"), "Keep keyword-group themes separate; not a supported keyword match")
        for key in ("state", "campaign_state", "ad_group_state"):
            row[key] = state(row.get(key))
        row["bid"] = number(row.get("bid"), positive=True)
        row["mixed_group"] = group["mixed"]
    return targets


def windows(data, scope):
    result = []
    for window in data.get("windows", []):
        require(ident(window.get("profile_id")) == scope["profile_id"], "Window account mismatch")
        start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
        require(start <= end and isinstance(window.get("name"), str) and window["name"], "Invalid window name/dates")
        require(type(window.get("attribution_mature")) is bool, "Set attribution_mature explicitly")
        require(window["name"] not in {w["name"] for w in result}, "Duplicate window name")
        records = page_rows(window, "window " + window["name"])
        mapped = {}
        for row in records:
            for field in ("impressions", "clicks", "spend", "orders", "sales"):
                row[field] = number(row.get(field))
            kind = row.get("product_scope", "unknown")
            require(kind in ("target_only", "mixed", "unknown"), "Invalid product_scope")
            require(kind != "target_only" or row.get("scope_evidence"), "Historical single-SKU evidence missing")
            row["product_scope"] = kind
            mapped[row["keyword_id"]] = row
        result.append({"name": window["name"], "start": start.isoformat(), "end": end.isoformat(),
                       "attribution_mature": window["attribution_mature"], "records": mapped})
    return result


def performance(targets, window, sample_clicks):
    records = window["records"]
    selected = [records[t["keyword_id"]] for t in targets if t["keyword_id"] in records]
    totals, partial, known = {}, {}, {}
    for field in ("impressions", "clicks", "spend", "orders", "sales"):
        values = [r[field] for r in selected if r[field] is not None]
        known[field] = len(values)
        partial[field] = sum(values) if values else None
        totals[field] = partial[field] if len(values) == len(targets) and targets else None
    ratios = {}
    for field, numerator, denominator in (("cpc", "spend", "clicks"), ("cvr", "orders", "clicks"),
                                          ("cpa", "spend", "orders"), ("acos", "spend", "sales")):
        n, d = totals[numerator], totals[denominator]
        ratios[field] = n / d if n is not None and d is not None and d > 0 else None
    imp, clicks, orders = totals["impressions"], totals["clicks"], totals["orders"]
    if imp is None or clicks is None:
        label = "unknown"
    elif imp == 0 and clicks == 0:
        label = "zero_impressions"
    elif clicks == 0:
        label = "impressions_no_clicks"
    elif orders is None:
        label = "unknown"
    elif orders == 0:
        label = "clicks_no_orders"
    else:
        label = "attributed_orders"
    flags = []
    if len(selected) != len(targets) or any(v is None for v in totals.values()):
        flags.append("missing_data")
    if not window["attribution_mature"]:
        flags.append("attribution_pending")
    if clicks is not None and clicks < sample_clicks:
        flags.append("small_sample")
    if any(t["mixed_group"] for t in targets) or any(r["product_scope"] != "target_only" for r in selected):
        flags.append("mixed_or_unknown_product_scope")
    if any("OUT_OF_BUDGET" in str(r.get("serving_status", "")).upper() for r in selected + targets):
        flags.append("budget_check")
    return {"window": window["name"], "target_count": len(targets), "returned_targets": len(selected),
            "totals": totals, "known_subtotals": partial, "known_target_counts": known,
            "ratios": ratios, "label": label, "flags": flags,
            "attribution": "reported orders/sales may include indirect attribution"}


def audit(data):
    scope = dict(data.get("scope", {}))
    scope["profile_id"] = ident(scope.get("profile_id"))
    for field in ("sku", "asin", "country", "timezone", "product_evidence"):
        require(isinstance(scope.get(field), str) and scope[field].strip(), "Missing scope " + field)
    pools, display = {}, {}
    raw_pools = data.get("pools", {})
    for key in ("competitor", "own", "candidate", "first"):
        values = raw_pools.get(key)
        require(isinstance(values, list), "Missing pool " + key)
        pools[key] = set()
        for text in values:
            word = norm(text)
            pools[key].add(word)
            display.setdefault(word, text.strip())
    require(pools["first"] <= pools["candidate"], "First batch must be a candidate subset")
    universe = pools["competitor"] | pools["candidate"] | pools["first"]
    decisions = {}
    for text, decision in data.get("decisions", {}).items():
        key = norm(text)
        require(key in universe and key not in decisions, "Decision outside pool or duplicate normalized decision")
        require(decision.get("action") in ("add", "reuse", "hold", "exclude") and
                isinstance(decision.get("reason"), str) and decision["reason"].strip(), "Decision needs action/reason")
        decisions[key] = dict(decision)
    targets, periods = read_snapshot(data, scope), windows(data, scope)
    sample_clicks = data.get("small_sample_clicks", 20)
    require(type(sample_clicks) is int and sample_clicks > 0, "Invalid sample click threshold")
    indexed = {}
    for target in targets:
        indexed.setdefault(target["norm"], []).append(target)
    rows, unresolved = [], []
    for word in sorted(universe):
        entries = indexed.get(word, [])
        enabled = [r for r in entries if r["match"] == "EXACT" and active(r)]
        decision = decisions.get(word)
        status, reason = "needs_review", "No reviewed disposition supplied"
        if decision:
            status, reason = decision["action"], decision["reason"]
            if status == "add":
                require(not enabled, "Add overlaps enabled Exact: " + word)
                bid, ceiling = number(decision.get("bid"), True), number(decision.get("bid_ceiling"), True)
                require(bid is not None and ceiling is not None and bid <= ceiling, "Add needs bid <= bid_ceiling")
                require(decision.get("source") in ("historical", "external", "constructed") and
                        isinstance(decision.get("theme"), str) and decision["theme"].strip(), "Add needs source/theme")
                decision["bid"], decision["bid_ceiling"] = bid, ceiling
            if status == "reuse":
                require(enabled, "Reuse has no enabled Exact: " + word)
        else:
            unresolved.append(display[word])
        row = {"text": display[word], "normalized_text": word,
               "pools": [k for k in pools if word in pools[k]],
               "competitor_gap": word in pools["competitor"] - pools["own"],
               "status": status, "reason": reason, "decision": decision,
               "enabled_exact_ids": [r["keyword_id"] for r in enabled],
               "inactive_exact_ids": [r["keyword_id"] for r in entries if r["match"] == "EXACT" and not active(r)],
               "other_match_ids": [r["keyword_id"] for r in entries if r["match"] != "EXACT"],
               "entries": entries,
               "performance": [performance(enabled, w, sample_clicks) for w in periods] if enabled else []}
        rows.append(row)
    gap = pools["competitor"] - pools["own"]
    summary = {"raw_pool_records": {k: len(raw_pools[k]) for k in pools},
               "unique_pool_terms": {k: len(v) for k, v in pools.items()},
               "competitor_gap": len(gap), "candidate_in_gap": len(pools["candidate"] & gap),
               "candidate_outside_gap": len(pools["candidate"] - gap),
               "first_in_gap": len(pools["first"] & gap),
               "gap_outside_candidates": len(gap - pools["candidate"]),
               "review_universe": len(universe), "dispositions": {}}
    for row in rows:
        summary["dispositions"][row["status"]] = summary["dispositions"].get(row["status"], 0) + 1
    overlaps = []
    for i, a in enumerate(periods):
        for b in periods[i + 1:]:
            if max(a["start"], b["start"]) <= min(a["end"], b["end"]):
                overlaps.append([a["name"], b["name"]])
    return {"version": 1, "offline_only": True, "ready": not unresolved, "scope": scope,
            "snapshot_at": data["snapshot"]["fetched_at"], "summary": summary,
            "windows": [{k: v for k, v in w.items() if k != "records"} for w in periods],
            "overlapping_windows": overlaps, "unresolved": unresolved, "rows": rows,
            "notes": ["Coverage does not prove impressions or natural indexing",
                      "No bids, budgets, state, negatives or schedules have been changed",
                      "Current SKU configuration does not establish historical SKU attribution"]}


def queue(result):
    require(result.get("version") == 1 and result.get("offline_only") is True, "Not a supported audit result")
    require(result.get("ready") is True and not result.get("unresolved"), "Unreviewed terms remain; finish dispositions first")
    output, seen = [], set()
    for row in result["rows"]:
        require(row["status"] != "needs_review", "Hidden unresolved row")
        if row["status"] != "add":
            continue
        key = norm(row["text"])
        require(not row["enabled_exact_ids"] and key not in seen, "Duplicate enabled/queued Exact")
        decision = row["decision"]
        bid, ceiling = number(decision["bid"], True), number(decision["bid_ceiling"], True)
        require(bid is not None and ceiling is not None and bid <= ceiling, "Invalid reviewed bid")
        require(decision.get("reason") and decision.get("theme") and decision.get("source") in
                ("historical", "external", "constructed"), "Queue requires reviewed evidence/source/theme")
        seen.add(key)
        output.append({"text": row["text"], "match": "EXACT", "bid": bid, "bid_ceiling": ceiling,
                       "theme": decision["theme"], "source": decision["source"], "evidence": decision["reason"]})
    return output


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["text", "status", "reason", "competitor_gap", "enabled_exact_ids", "inactive_exact_ids", "other_match_ids", "performance"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(row[k], ensure_ascii=False) if isinstance(row[k], list) else row[k] for k in fields})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("audit")
    inspect.add_argument("input")
    inspect.add_argument("--out", required=True)
    inspect.add_argument("--csv")
    inspect.add_argument("--require-reviewed", action="store_true")
    export = sub.add_parser("queue")
    export.add_argument("input")
    export.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
        result = audit(data) if args.command == "audit" else queue(data)
        write(args.out, result)
        if args.command == "audit":
            if args.csv:
                write_csv(args.csv, result["rows"])
            print(json.dumps({"ready": result["ready"], "summary": result["summary"]}, ensure_ascii=False))
            return 2 if args.require_reviewed and not result["ready"] else 0
        print(json.dumps({"queue_count": len(result), "offline_only": True}))
        return 0
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
