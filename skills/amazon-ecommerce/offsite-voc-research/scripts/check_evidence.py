"""Verify offsite VOC references and count distinct discussions in a local ledger."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


KINDS = {"youtube": {"video_speech", "video_observation", "comment"},
         "reddit": {"post", "reply"}, "tieba": {"post", "reply"}}


def by_id(rows):
    index = {}
    if not isinstance(rows, list):
        raise ValueError("Expected a list of records")
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in index:
            raise ValueError(f"Missing or repeated ID: {key!r}")
        index[key] = row
    return index


def summarize(data):
    if not data.get("scope") or not data.get("coverage"):
        raise ValueError("Record the question, source coverage and sampling limits")
    evidence = by_id(data["evidence"])
    findings = by_id(data["findings"])
    channels = {}
    origins = set()
    for key, row in evidence.items():
        platform = row["platform"]
        if row["kind"] not in KINDS.get(platform, set()):
            raise ValueError(f"{key}: unsupported platform or content kind")
        for field in ("url", "locator", "origin_id", "excerpt", "voice", "product_scope"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{key}: missing {field}")
        url = urlsplit(row["url"])
        if url.scheme not in ("https", "http") or not url.hostname:
            raise ValueError(f"{key}: provide a source URL")
        bucket = channels.setdefault(platform, {"items": 0, "origins": set()})
        bucket["items"] += 1
        bucket["origins"].add(row["origin_id"])
        origins.add(row["origin_id"])
    counts = {}
    for key, finding in findings.items():
        support, counter = finding["support"], finding["counterevidence"]
        if not isinstance(support, list) or not isinstance(counter, list) or not support:
            raise ValueError(f"{key}: provide evidence lists and at least one supporting item")
        if not finding.get("observation") or not finding.get("limitation"):
            raise ValueError(f"{key}: state the observation and its limits")
        refs = support + counter
        if len(refs) != len(set(refs)) or set(refs) - evidence.keys():
            raise ValueError(f"{key}: repeated, conflicting or unknown evidence IDs")
        counts[key] = {label: len({evidence[i]["origin_id"] for i in group})
                       for label, group in (("support_origins", support), ("counter_origins", counter))}
    return {"channels": {k: {"items": v["items"], "origins": len(v["origins"])}
                         for k, v in channels.items()},
            "distinct_origins": len(origins), "findings": counts}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ledger", type=Path)
    args = cli.parse_args()
    try:
        print(json.dumps(summarize(json.loads(args.ledger.read_text(encoding="utf-8-sig"))),
                         ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        cli.exit(2, f"Invalid evidence ledger: {exc}\n")
