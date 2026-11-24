"""Select source-backed observations from current or historical VOC ledgers."""
import argparse
import json
from pathlib import Path


def unique(rows, field):
    result = {}
    for row in rows:
        key = row[field]
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError(f"Missing or duplicate {field}: {key!r}")
        result[key] = row
    return result


def select(evidence, findings, finding_ids=()):
    if not evidence["scope"] or evidence["scope"] != findings["scope"]:
        raise ValueError("Evidence and findings refer to different samples")
    reviews = unique(evidence["reviews"], "evidence_id")
    items = unique(findings["findings"], "finding_id")
    if set(finding_ids) - items.keys():
        raise ValueError("Unknown finding ID")
    observations = []
    for key, row in items.items():
        if finding_ids and key not in finding_ids:
            continue
        refs = row["support"] + row["counterevidence"]
        if not row["support"] or len(set(refs)) != len(refs) or set(refs) - reviews.keys():
            raise ValueError(f"Invalid review references: {key}")
        record = {k: row[k] for k in ("finding_id", "observation", "sample_basis", "uncertainty")}
        for group in ("support", "counterevidence"):
            record[group] = []
            for ref in row[group]:
                review = reviews[ref]
                if not review["source"] or not review["text"] or not review["review_id"]:
                    raise ValueError(f"Missing original source: {ref}")
                record[group].append({k: review[k] for k in (
                    "evidence_id", "review_id", "asins", "role", "text", "source")})
        observations.append(record)
    return {"scope": evidence["scope"], "findings": observations}


def load_folder(folder, finding_ids=()):
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf-8-sig"))
    return select(load("review_evidence.json"), load("voc_findings_reuse.json"), finding_ids)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--finding", action="append", default=[])
    args = cli.parse_args()
    print(json.dumps(load_folder(args.folder, args.finding), ensure_ascii=False, indent=2))
