#!/usr/bin/env python3
"""Offline collection checks and full-denominator search-term/root analysis."""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path


class InputError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise InputError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def norm(text):
    require(isinstance(text, str) and text.strip(), "Empty search term")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def tokens(text):
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", norm(text))


def number(value, label, count=False):
    require(not isinstance(value, bool) and value is not None, f"Missing/invalid {label}")
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise InputError(f"Invalid {label}") from None
    require(math.isfinite(result) and result >= 0, f"Invalid {label}")
    require(not count or result.is_integer(), f"{label} must be integer")
    return int(result) if count else result


def context_check(c):
    for key in ("profile_id", "asin", "sku", "currency", "scope_evidence"):
        require(isinstance(c.get(key), str) and c[key].strip(), f"Missing context.{key}")
    require(c.get("ad_type") == "SP", "This root helper requires a separate SP input")
    start, end = date.fromisoformat(c["start_date"]), date.fromisoformat(c["end_date"])
    require(start <= end, "Reversed report window")
    ids = c.get("allowed_ad_group_ids")
    require(isinstance(ids, list) and ids and all(isinstance(x, str) and x for x in ids), "Verified child ad-group IDs required")
    return (end-start).days+1


def unwrap(payload):
    for _ in range(10):
        if isinstance(payload, list):
            require(all(isinstance(r, dict) for r in payload), "Expected report row objects")
            return payload
        require(isinstance(payload, dict) and not payload.get("isError"), "Invalid MCP response")
        require(payload.get("success") is not False, "MCP success=false")
        if "code" in payload:
            require(payload["code"] in (0, 1, "0", "1"), "MCP failure code")
        require(not payload.get("next_token"), "Unconsumed next_token; finish cursor retrieval before collection")
        if "content" in payload:
            blocks = [x["text"] for x in payload["content"] if x.get("type") == "text"]
            require(len(blocks) == 1, "Expected one JSON MCP text block")
            payload = json.loads(blocks[0])
        elif "data" in payload:
            payload = payload["data"]
        elif "list" in payload:
            payload = payload["list"]
        else:
            raise InputError("Missing report data/list")
    raise InputError("MCP wrapper too deep")


def reported_total(payload):
    totals = {}
    for _ in range(10):
        if not isinstance(payload, dict):
            break
        for field in ("recordsFiltered", "total"):
            if field in payload:
                totals[field] = number(payload[field], field, True)
        if "content" in payload:
            blocks = [x["text"] for x in payload["content"] if x.get("type") == "text"]
            require(len(blocks) == 1, "Expected one JSON MCP text block")
            payload = json.loads(blocks[0])
        else:
            payload = payload.get("data", payload.get("list"))
    return totals.get("recordsFiltered", totals.get("total"))


def collect(manifest, base):
    c = manifest["context"]
    context_check(c)
    keys = manifest.get("key_fields")
    require(isinstance(keys, list) and keys, "key_fields must identify the report grain")
    pages = manifest.get("pages")
    require(isinstance(pages, list) and pages, "No saved pages")
    require(sorted(p["page"] for p in pages) == list(range(1, len(pages)+1)), "Missing/duplicate page")
    field_map = manifest.get("field_map", {})
    summary_field = manifest.get("summary_field")
    require(isinstance(summary_field, str) and summary_field, "Explicit summary_field required")
    result, seen = [], set()
    expected = number(manifest.get("expected_rows"), "expected_rows", True)
    common_params = None
    for page in sorted(pages, key=lambda p:p["page"]):
        params = page["params"]
        comparable = {k:v for k,v in params.items() if k not in ("page", "offset", "next_token")}
        if common_params is None:
            common_params = comparable
        require(comparable == common_params, "Page filters changed during pagination")
        require("page" not in params or params["page"] == page["page"], "Request/manifest page mismatch")
        require(params.get("report_date") == f"{c['start_date']} - {c['end_date']}", "Page window mismatch")
        require([str(x) for x in params.get("profile_ids", [])] == [c["profile_id"]], "Page account mismatch")
        response = read(base/page["file"])
        total = reported_total(response)
        require(total is None or total == expected, "Declared expected_rows differs from platform total")
        for raw in unwrap(response):
            if raw.get(summary_field) in (None, ""):
                continue
            require(all(k in raw for k in keys), "Missing report key field")
            key = json.dumps([raw[k] for k in keys], ensure_ascii=False, separators=(",", ":"))
            require(key not in seen, "Duplicate report record across pages; review grain or repeated export")
            seen.add(key)
            canonical = ("campaign_id", "ad_group_id", "keyword_id", "query", "clicks", "orders", "spend", "sales", "impressions", "direct_orders", "date")
            row = {k:raw[k] for k in canonical if k in raw}
            for dst, src in field_map.items():
                require(src in raw, f"Missing mapped field: {src}")
                row[dst] = raw[src]
            for field in ("campaign_id", "ad_group_id", "keyword_id"):
                if field in row and row[field] is not None:
                    require(not isinstance(row[field], float), "Long IDs must not pass through floats")
                    row[field] = str(row[field])
            row["record_id"] = hashlib.sha256(key.encode()).hexdigest()
            result.append(row)
    require(len(result) == expected, "Incomplete rows: reconcile recordsFiltered and saved pages")
    return {"context": c, "records": result, "collection": {"pages": len(pages), "records": len(result), "key_fields": keys}}


METRICS = ("clicks", "orders", "spend", "sales", "impressions", "direct_orders")


def aggregate(rows):
    out = {k: (None if any(r.get(k) is None for r in rows) else sum(r[k] for r in rows)) for k in METRICS}
    for metric, numerator, denominator in (("cvr", "orders", "clicks"), ("direct_cvr", "direct_orders", "clicks"), ("cpc", "spend", "clicks"), ("cpa", "spend", "orders"), ("acos", "spend", "sales"), ("ctr", "clicks", "impressions")):
        a, b = out[numerator], out[denominator]
        out[metric] = a/b if a is not None and b else None
    out["anomaly_rows"] = sum(r.get("anomaly_rows", 0) for r in rows)
    out["needs_attribution_review"] = bool(out["anomaly_rows"] or out["orders"] > out["clicks"] or (out["direct_orders"] is not None and out["direct_orders"] > out["clicks"]))
    return out


def analyze(payload, cfg):
    c = payload["context"]
    window_days = context_check(c)
    threshold = number(cfg["cvr_threshold"], "cvr_threshold")
    require(threshold <= 1, "CVR threshold must be a fraction")
    sample_orders = number(cfg.get("small_sample_orders", 3), "small_sample_orders", True)
    sizes = cfg.get("root_sizes", [2, 3])
    require(sizes and len(sizes) == len(set(sizes)) and set(sizes) <= {2, 3}, "Root sizes must be 2 and/or 3")
    stop = set(cfg.get("edge_stopwords", []))
    approved, approval_keys = {}, set()
    for entry in cfg.get("approvals", []):
        k = (entry["kind"], norm(entry["term"]))
        require(k not in approval_keys, "Duplicate relevance approval")
        approval_keys.add(k)
        require(entry.get("approved") is True or entry.get("approved") is False, "approved must be boolean")
        if entry["approved"]:
            require(entry.get("theme") and entry.get("evidence"), "Approval needs theme and evidence")
            approved[k] = entry
    selected, seen = [], set()
    for raw in payload["records"]:
        rid = raw.get("record_id")
        require(isinstance(rid, str) and rid and rid not in seen, "Missing/duplicate record_id")
        seen.add(rid)
        if str(raw.get("ad_group_id")) not in c["allowed_ad_group_ids"]:
            continue
        require(isinstance(raw.get("campaign_id"), str) and raw["campaign_id"], "Missing campaign_id string")
        for field in ("profile_id", "asin", "sku", "currency", "ad_type"):
            if field in raw:
                require(str(raw[field]) == c[field], f"Row {field} differs from context")
        if raw.get("date"):
            require(c["start_date"] <= raw["date"] <= c["end_date"], "Row outside report window")
        row = {"query": norm(raw["query"]), "raw_query": raw["query"], "record_id": rid, "ad_group_id": str(raw["ad_group_id"])}
        for k in METRICS:
            row[k] = None if k == "direct_orders" and raw.get(k) is None else number(raw.get(k), k, k in ("clicks", "orders", "impressions", "direct_orders"))
        row["anomaly_rows"] = int(row["orders"] > row["clicks"] or (row["direct_orders"] is not None and row["direct_orders"] > row["clicks"]))
        selected.append(row)
    require(selected, "No verified-child records in input")
    grouped = defaultdict(list)
    for row in selected:
        grouped[row["query"]].append(row)
    queries = []
    for term, rows in grouped.items():
        queries.append({"term": term, **aggregate(rows), "source_record_ids": [r["record_id"] for r in rows], "raw_terms": sorted({r["raw_query"] for r in rows}), "ad_group_ids": sorted({r["ad_group_id"] for r in rows})})
    queries.sort(key=lambda r:(-r["clicks"], r["term"]))
    asin_terms = [r for r in queries if re.fullmatch(r"b0[a-z0-9]{8}|[0-9]{9}[0-9x]", r["term"])]
    text = [r for r in queries if r not in asin_terms]
    require(text, "No text queries")
    roots = {}
    for size in sizes:
        grams = {}
        for row in text:
            ts = tokens(row["term"])
            grams[row["term"]] = {" ".join(ts[i:i+size]) for i in range(len(ts)-size+1) if ts[i] not in stop and ts[i+size-1] not in stop and any(x.isalpha() for x in "".join(ts[i:i+size]))}
        seeds = set().union(*(grams[r["term"]] for r in text if r["orders"] > 0))
        members = defaultdict(list)
        for row in text:
            for gram in grams[row["term"]] & seeds:
                members[gram].append(row)
        roots[str(size)] = sorted(({"term": term, **aggregate(rows), "matched_query_count": len(rows), "zero_order_clicks": sum(r["clicks"] for r in rows if r["orders"] == 0), "members": [r["term"] for r in rows]} for term, rows in members.items()), key=lambda r:(-r["clicks"], r["term"]))
    queue, high = [], [r for r in text if r["cvr"] is not None and r["cvr"] >= threshold]
    for kind, rows in [("full", text)]+[("root"+size, rows) for size, rows in roots.items()]:
        for row in rows:
            row["small_sample"] = row["orders"] < sample_orders
            row["threshold_met"] = row["cvr"] is not None and row["cvr"] >= threshold
            approval = approved.get((kind, row["term"]))
            row["relevance_status"] = "approved" if approval else "not_approved"
            if row["threshold_met"] and not row["needs_attribution_review"] and approval:
                queue.append({"kind": kind, "term": row["term"], "match": "EXACT" if kind == "full" else "PHRASE", "source": "historical", "theme": approval["theme"], "evidence": approval["evidence"], "cvr": row["cvr"], "direct_cvr": row["direct_cvr"], "clicks": row["clicks"], "orders": row["orders"], "small_sample": row["small_sample"]})
    return {"context": c, "window_days": window_days, "cvr_threshold": threshold, "counts": {"input_records": len(payload["records"]), "child_records": len(selected), "excluded_records": len(payload["records"])-len(selected), "text_queries": len(text), "asin_queries": len(asin_terms), "queue": len(queue)}, "text_baseline": aggregate(text), "queries": queries, "asin_queries": asin_terms, "roots": roots, "high_cvr_terms": high, "queue": queue, "root_rule": "Contiguous alphanumeric tokens; punctuation split; decimal tokens retained; plurals distinct; edge stopwords from config. Root totals overlap and must not be summed."}


def csv_write(path, rows):
    fields = ["term", *METRICS, "cvr", "direct_cvr", "cpc", "cpa", "acos", "ctr", "small_sample", "needs_attribution_review", "relevance_status", "zero_order_clicks", "matched_query_count"]
    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            safe = {k: ("'"+v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v) for k, v in row.items()}
            writer.writerow(safe)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("collect"); a.add_argument("input"); a.add_argument("--out", required=True)
    a = sub.add_parser("analyze"); a.add_argument("input"); a.add_argument("--config", required=True); a.add_argument("--out-dir", required=True)
    args = p.parse_args()
    try:
        if args.command == "collect":
            result = collect(read(args.input), Path(args.input).resolve().parent)
            write(args.out, result)
        else:
            result = analyze(read(args.input), read(args.config))
            out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
            write(out/"analysis.json", result); write(out/"queue.json", result["queue"])
            for name, rows in [("queries", result["queries"]), ("high-cvr", result["high_cvr_terms"])]+[("roots"+s, rows) for s, rows in result["roots"].items()]:
                csv_write(out/(name+".csv"), rows)
        print(json.dumps({"ok": True, "counts": result.get("counts", result.get("collection"))}, ensure_ascii=False))
        return 0
    except (InputError, ValueError, TypeError, KeyError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
