"""Build a traceable review ledger and descriptive scene statistics."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from .review_scope import review_asin
from .scene_analyzer import analyze_scenes


def build_ledgers(rows, source, own_asins):
    grouped = {}
    for row in rows:
        text = str(row.get("body") or "").strip()
        if not text:
            continue
        rid = str(row.get("review_id") or "").strip()
        if not rid:
            rid = "local-" + hashlib.sha256(text.encode()).hexdigest()[:20]
        key = (rid, text)
        if key not in grouped:
            grouped[key] = (row, set())
        asin = review_asin(row)
        if asin:
            grouped[key][1].add(asin)
    ids = Counter(key[0] for key in grouped)
    reviews = []
    own_rows = []
    for (rid, text), (row, asins) in grouped.items():
        eid = rid if ids[rid] == 1 else rid + "-" + hashlib.sha256(text.encode()).hexdigest()[:16]
        role = "unknown"
        if own_asins and asins:
            if asins <= own_asins:
                role = "own"
            elif not asins.intersection(own_asins):
                role = "competitor"
        reviews.append(dict(evidence_id=eid, review_id=rid, text=text, source=source,
                            asins=sorted(asins), role=role, stars=row.get("rating"),
                            behavior_evidence=row.get("behavior_evidence", {}), tags=row.get("tags", {})))
        if not own_asins or role == "own":
            own_rows.append(dict(row, review_id=eid))
    # Bind the sample version to the content and ownership mapping, independent of row order.
    members = sorted((r["evidence_id"], r["text"], r["asins"]) for r in reviews)
    revision = hashlib.sha256(json.dumps(members, ensure_ascii=False).encode()).hexdigest()
    scope = dict(source=source, our_asins=sorted(own_asins), revision=revision,
                 raw_rows=len(rows), unique_reviews=len(reviews))
    return {"scope":scope, "reviews":reviews}, analyze_scenes(own_rows)


def export(rows, source, target, own_asins):
    evidence, scenes = build_ledgers(rows, source, own_asins)
    target = Path(target)
    # Preserve analyst-authored findings and reject reuse against a different sample.
    findings_path = target / "voc_findings_reuse.json"
    candidates = []
    for row in evidence["reviews"]:
        behavior = row["behavior_evidence"]
        quote = behavior.get("evidence_quote")
        if not quote or quote not in row["text"]:
            continue
        candidates.append(dict(finding_id="obs-" + row["evidence_id"], observation=quote,
                               sample_basis="单条评论的直接引文；尚待跨评论归纳",
                               uncertainty="需核对语境、反例及样本适用范围",
                               support=[row["evidence_id"]], counterevidence=[]))
    if findings_path.exists():
        existing = json.loads(findings_path.read_text(encoding="utf-8"))
        if existing.get("scope") != evidence["scope"]:
            raise ValueError("This output contains findings for another sample. Select a new output directory.")
    else:
        with findings_path.open("x", encoding="utf-8") as out:
            json.dump({"scope": evidence["scope"], "findings":candidates}, out, ensure_ascii=False, indent=2)
    for filename, data in [("review_evidence.json", evidence), ("review_scenes.json", scenes)]:
        (target / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return evidence["scope"]
