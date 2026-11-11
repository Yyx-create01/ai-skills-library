#!/usr/bin/env python3
"""Robust lark-cli wrapper for VOC-table analysis (category/table-agnostic).

Encapsulates the lark-cli gotchas discovered during the grommet run so every VOC
run is reproducible and the anti-hallucination backbone stays trustworthy:
  - strips the proxy WARN line and finds the JSON start
  - handles record-list's nested `data.data` array-of-arrays response shape
  - does recency bucketing locally (data-query datetime/star filters are unreliable
    in this CLI version, so we pull keyword sets and bucket by date in Python)

All COUNTS come from the DB (data-query / record-list). This script never invents
numbers — it only queries and reconciles. Quotes pulled here always carry the
review-id so downstream can trace every claim.

Field names default to the grommet VOC table; override per table via flags.

Examples:
  python3 voc_query.py <base> <table> fields
  python3 voc_query.py <base> <table> group 问题大类
  python3 voc_query.py <base> <table> group2 品牌 问题大类
  python3 voc_query.py <base> <table> kwcount rust
  python3 voc_query.py <base> <table> recency rust          # pulls + buckets by date
  python3 voc_query.py <base> <table> sample 使用体验问题 --limit 30   # quote sampling

Tagging (Phase 0.5 标签回填 — when 问题大类/关键主题 are empty):
  python3 voc_query.py <base> <table> untagged --limit 100 --out untagged.jsonl
  python3 voc_query.py <base> <table> apply-tags --plan plan.json     # dry-run by default
  python3 voc_query.py <base> <table> apply-tags --plan plan.json --commit
  python3 voc_query.py <base> <table> tagcheck --plan plan.json --limit 20   # verify written tags by record
Plan file: {"field":"问题大类","assignments":{"产品质量缺陷":["recXX",...], ...}}
Categories MUST be existing select options of the field (see `fields`); apply-tags rejects unknown ones.
"""
import argparse, json, subprocess, sys, datetime, collections, time

WARN_SKIP = "proxy detected"
AS_IDENTITY = "user"


def _run(args):
    """Run lark-cli, return parsed JSON 'data' (strips proxy warning, finds '{')."""
    full = ["lark-cli"] + args + ["--as", AS_IDENTITY]
    env_prefix = {"LARK_CLI_NO_PROXY": "1"}
    import os
    env = {**os.environ, **env_prefix}
    out = ""
    err = ""
    for attempt in range(3):
        p = subprocess.run(full, capture_output=True, text=True, env=env)
        out, err = p.stdout, p.stderr
        if "{" in out:
            break
        time.sleep(0.8 * (attempt + 1))
    if "{" not in out:
        raise RuntimeError(f"no JSON in output: stdout={out[:200]} stderr={err[:200]}")
    d = json.loads(out[out.index("{"):])
    if not d.get("ok", True) and "data" not in d and "api" not in d:
        raise RuntimeError(f"query failed: {json.dumps(d)[:300]}")
    return d.get("data", d)


def data_query(base, table, dsl):
    d = _run(["base", "+data-query", "--base-token", base, "--dsl", json.dumps(dsl, ensure_ascii=False)])
    return d.get("main_data", d)


def record_list(base, table, filter_json=None, sort_json=None, fields=None, limit=200):
    args = ["base", "+record-list", "--base-token", base, "--table-id", table, "--limit", str(limit), "--format", "json"]
    if filter_json:
        args += ["--filter-json", json.dumps(filter_json, ensure_ascii=False)]
    if sort_json:
        args += ["--sort-json", json.dumps(sort_json, ensure_ascii=False)]
    for f in (fields or []):
        args += ["--field-id", f]
    d = _run(args)
    # record-list returns rows as data.data = list of arrays (column order = fields order)
    return d.get("data", [])


def cmd_fields(a):
    d = _run(["base", "+field-list", "--base-token", a.base, "--table-id", a.table])
    for f in d["fields"]:
        opts = " [" + ", ".join(o["name"] for o in f["options"]) + "]" if f.get("options") else ""
        print(f"- {f['name']}  ({f['type']}){opts}")


def field_options(base, table, field_name):
    """Return the set of select option names for a field (the tagging taxonomy)."""
    d = _run(["base", "+field-list", "--base-token", base, "--table-id", table])
    for f in d["fields"]:
        if f["name"] == field_name:
            return {o["name"] for o in (f.get("options") or [])}
    raise RuntimeError(f"field not found: {field_name}")


def record_pages(base, table, fields, limit=200):
    """Yield (rows, record_ids) pages across the whole table via offset pagination."""
    offset = 0
    while True:
        args = ["base", "+record-list", "--base-token", base, "--table-id", table,
                "--limit", str(limit), "--offset", str(offset), "--format", "json"]
        for f in fields:
            args += ["--field-id", f]
        d = _run(args)
        rows, rids = d.get("data", []), d.get("record_id_list", [])
        if not rows:
            return
        yield rows, rids
        if not d.get("has_more"):
            return
        offset += len(rows)


def cmd_untagged(a):
    """Export all rows whose catfield is empty as JSONL (rid + review-id + star + body).

    The agent reads these in batches and assigns categories FROM THE EXISTING
    select options only, then writes a plan file for apply-tags.
    """
    out = open(a.out, "w") if a.out else sys.stdout
    total = empty = emitted = 0
    for rows, rids in record_pages(a.base, a.table, [a.idfield, a.starfield, a.catfield, a.bodyfield]):
        for r, rid in zip(rows, rids):
            total += 1
            rev_id, star, cat, body = r
            if cat:                      # fill-empty only: human tags are never touched
                continue
            empty += 1
            if a.limit and emitted >= a.limit:
                continue
            star = star[0] if isinstance(star, list) and star else star
            rec = {"rid": rid, "id": rev_id, "star": star,
                   "body": str(body or "")[: a.bodychars].replace("\n", " ")}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            emitted += 1
    if a.out:
        out.close()
    print(f"total {total} | untagged({a.catfield}) {empty} | emitted {emitted}" +
          (f" -> {a.out}" if a.out else ""), file=sys.stderr)


def cmd_apply_tags(a):
    """Bulk-write tags from a plan file. Same-value batches of <=200 via record-batch-update.

    Safety: categories must be existing select options; this never creates options
    and (by untagged-export design) only fills rows that had no tag.
    """
    plan = json.load(open(a.plan))
    field, assignments = plan["field"], plan["assignments"]
    allowed = field_options(a.base, a.table, field)
    unknown = set(assignments) - allowed
    if unknown:
        raise SystemExit(f"REFUSED: categories not in the field's select options: {sorted(unknown)}\n"
                         f"Allowed: {sorted(allowed)}")
    expect = {rid: cat for cat, rids in assignments.items() for rid in rids}
    current = {}
    for rows, rids in record_pages(a.base, a.table, [field]):
        for r, rid in zip(rows, rids):
            if rid in expect:
                current[rid] = r[0]
    missing = sorted(set(expect) - set(current))
    nonempty = {rid: current[rid] for rid in expect if current.get(rid)}
    if missing:
        raise SystemExit(f"REFUSED: record ids not found in table: {missing[:10]} ({len(missing)} total)")
    if nonempty:
        sample = list(nonempty.items())[:10]
        raise SystemExit(f"REFUSED: would overwrite existing {field} tags: {sample} ({len(nonempty)} total). "
                         "Only fill-empty rows are allowed.")
    done = 0
    for cat, rids in assignments.items():
        for i in range(0, len(rids), 200):
            chunk = rids[i:i + 200]
            body = {"record_id_list": chunk, "patch": {field: cat}}
            args = ["base", "+record-batch-update", "--base-token", a.base, "--table-id", a.table,
                    "--json", json.dumps(body, ensure_ascii=False)]
            if not a.commit:
                args += ["--dry-run"]
            _run(args)
            done += len(chunk)
            mode = "COMMIT" if a.commit else "DRY-RUN"
            print(f"  {mode} {field}={cat}: +{len(chunk)} (cum {done})", file=sys.stderr)
    action = "applied" if a.commit else "validated dry-run for"
    print(f"{action} {done} tags on {field}. " +
          ("Now reconcile: `group {field}` 总和+剩余空值=总行数" if a.commit
           else "Re-run with --commit after pilot review."))


def cmd_tagcheck(a):
    """Spot-check written tags: re-read N random planned records and compare."""
    import random
    def cell_value(v):
        return v[0] if isinstance(v, list) and v else v
    plan = json.load(open(a.plan))
    field, assignments = plan["field"], plan["assignments"]
    expect = {rid: cat for cat, rids in assignments.items() for rid in rids}
    picks = random.sample(sorted(expect), min(a.limit, len(expect)))
    by_rid = {}
    for rows, rids in record_pages(a.base, a.table, [a.idfield, field]):
        for r, rid in zip(rows, rids):
            if rid in expect:
                by_rid[rid] = cell_value(r[1])
    ok = sum(1 for rid in picks if by_rid.get(rid) == expect[rid])
    for rid in picks:
        mark = "✓" if by_rid.get(rid) == expect[rid] else "✗"
        print(f"{mark} {rid} expect={expect[rid]} actual={by_rid.get(rid)}")
    print(f"spot-check {ok}/{len(picks)} match")


def cmd_group(a):
    dsl = {"datasource": {"type": "table", "table": {"tableId": a.table}},
           "dimensions": [{"field_name": a.field, "alias": "d"}],
           "measures": [{"field_name": a.idfield, "aggregation": "count", "alias": "c"}],
           "sort": [{"field_name": "c", "order": "desc"}], "pagination": {"limit": 60},
           "shaper": {"format": "flat"}}
    for r in data_query(a.base, a.table, dsl):
        print(r["d"]["value"], r["c"]["value"])


def cmd_group2(a):
    dsl = {"datasource": {"type": "table", "table": {"tableId": a.table}},
           "dimensions": [{"field_name": a.field, "alias": "d1"}, {"field_name": a.field2, "alias": "d2"}],
           "measures": [{"field_name": a.idfield, "aggregation": "count", "alias": "c"}],
           "pagination": {"limit": 200}, "shaper": {"format": "flat"}}
    for r in data_query(a.base, a.table, dsl):
        print(r["d1"]["value"], "|", r["d2"]["value"], "|", r["c"]["value"])


def cmd_kwcount(a):
    """Count rows whose body field contains keyword (DB-grounded, full table)."""
    dsl = {"datasource": {"type": "table", "table": {"tableId": a.table}},
           "measures": [{"field_name": a.idfield, "aggregation": "count", "alias": "c"}],
           "filters": {"type": 1, "conjunction": "and",
                       "conditions": [{"field_name": a.bodyfield, "operator": "contains", "value": [a.keyword]}]},
           "shaper": {"format": "flat"}}
    rows = data_query(a.base, a.table, dsl)
    print(a.keyword, rows[0]["c"]["value"] if rows else 0)


def cmd_recency(a):
    """Pull keyword matches + bucket by review date locally (robust recency)."""
    rows = record_list(a.base, a.table,
                        filter_json={"logic": "and", "conditions": [[a.bodyfield, "contains", a.keyword]]},
                        sort_json=[{"field": a.datefield, "desc": True}],
                        fields=[a.idfield, a.brandfield, a.starfield, a.datefield], limit=200)
    c12 = datetime.date.today() - datetime.timedelta(days=365)
    c6 = datetime.date.today() - datetime.timedelta(days=182)
    n12 = n6 = 0
    bc = collections.Counter()
    for r in rows:
        date = r[3]
        d = datetime.datetime.strptime(str(date)[:10], "%Y-%m-%d").date()
        if d >= c12:
            n12 += 1
        if d >= c6:
            n6 += 1
        bc[r[1]] += 1
    tot = len(rows)
    pct = lambda n: round(n / tot * 100) if tot else 0
    print(f"{a.keyword}: 总{tot} | 近12月{n12}({pct(n12)}%) 近6月{n6} | " +
          " ".join(f"{b}:{n}" for b, n in bc.most_common(5)))


def cmd_sample(a):
    """Pull bounded quote sample for a category, sorted by helpful (ID-traced)."""
    rows = record_list(a.base, a.table,
                        filter_json={"logic": "and", "conditions": [[a.catfield, "intersects", a.values]]},
                        sort_json=[{"field": a.helpfulfield, "desc": True}],
                        fields=[a.idfield, a.brandfield, a.starfield, a.asinfield, a.bodyfield], limit=a.limit)
    print(f"pulled {len(rows)}")
    for r in rows:
        rid, brand, star, asin, body = r
        star = star[0] if isinstance(star, list) and star else star
        print(f"[{rid}|{brand}|{star}|{asin}] {str(body)[:220].replace(chr(10), ' ')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base"); ap.add_argument("table"); ap.add_argument("cmd")
    ap.add_argument("field", nargs="?"); ap.add_argument("field2", nargs="?")
    ap.add_argument("keyword", nargs="?")
    ap.add_argument("--values", nargs="*", default=[])   # for sample: category values
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--out")                              # untagged: output jsonl path
    ap.add_argument("--plan")                             # apply-tags/tagcheck: plan json path
    ap.add_argument("--bodychars", type=int, default=420) # untagged: body truncation
    ap.add_argument("--commit", action="store_true")      # apply-tags: required for real writes
    # field-name overrides (defaults = grommet VOC table schema)
    ap.add_argument("--idfield", default="亚马逊评论ID")
    ap.add_argument("--bodyfield", default="评论正文")
    ap.add_argument("--datefield", default="评论日期")
    ap.add_argument("--starfield", default="星级")
    ap.add_argument("--brandfield", default="品牌")
    ap.add_argument("--asinfield", default="ASIN")
    ap.add_argument("--helpfulfield", default="Helpful数")
    ap.add_argument("--catfield", default="问题大类")   # field that 'sample' filters on
    ap.add_argument("--as-identity", default="user", choices=["user", "bot"])
    a = ap.parse_args()
    global AS_IDENTITY
    AS_IDENTITY = a.as_identity
    # for kwcount/recency, the positional 'field' is actually the keyword
    if a.cmd in ("kwcount", "recency") and a.keyword is None:
        a.keyword = a.field
    if a.cmd == "sample" and a.field and not a.values:
        a.values = [a.field]
    {"fields": cmd_fields, "group": cmd_group, "group2": cmd_group2,
     "kwcount": cmd_kwcount, "recency": cmd_recency, "sample": cmd_sample,
     "untagged": cmd_untagged, "apply-tags": cmd_apply_tags, "tagcheck": cmd_tagcheck}[a.cmd](a)


if __name__ == "__main__":
    main()
