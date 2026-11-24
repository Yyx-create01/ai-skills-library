"""Read a product's two saved VOC ledgers and select evidence for one decision."""
import argparse
import json
from pathlib import Path


def index(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        if not isinstance(value, str) or not value.strip() or value in result:
            raise ValueError(f"Missing or repeated {key}: {value!r}")
        result[value] = row
    return result


def select(evidence, findings, use, selected_ids):
    if not evidence["scope"] or evidence["scope"] != findings["scope"]:
        raise ValueError("The two ledgers must describe the same product and sample revision")
    reviews = index(evidence["reviews"], "evidence_id")
    items = index(findings["findings"], "finding_id")
    unknown = set(selected_ids) - items.keys()
    if unknown:
        raise ValueError(f"Unknown finding IDs: {sorted(unknown)}")
    seen = set()
    for review in reviews.values():
        identity = (review["review_id"], review["text"])
        if not all(isinstance(v, str) and v.strip() for v in identity) or identity in seen:
            raise ValueError("Review identity or deduplication error")
        if not review["source"] or not review["asins"] or review["role"] not in {"own","competitor","unknown"}:
            raise ValueError("Missing review source, ASIN mapping or ownership")
        seen.add(identity)
    selected = []
    for key, finding in items.items():
        support = finding["support"]
        contrary = finding["counterevidence"]
        refs = support + contrary
        if not support or len(refs) != len(set(refs)) or set(refs) - reviews.keys():
            raise ValueError(f"Invalid review references in {key}")
        action = finding.get(use)
        if not action or (selected_ids and key not in selected_ids):
            continue
        if use == "listing" and not all(action.get(k) for k in ("sku","fact","fact_source")):
            raise ValueError(f"Current SKU and fact source required for {key}")
        if use == "development" and not action.get("validation"):
            raise ValueError(f"Development hypothesis requires a validation step in {key}")
        selected.append({"finding_id":key,"observation":finding["observation"],
                         "sample_basis":finding["sample_basis"],"uncertainty":finding["uncertainty"],
                         "action":action,"support":[reviews[i] for i in support],
                         "counterevidence":[reviews[i] for i in contrary]})
    return {"scope":evidence["scope"],"use":use,"findings":selected}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("use", choices=["listing","development"])
    cli.add_argument("--finding", action="append", default=[])
    args = cli.parse_args()
    def load(name):
        return json.loads((args.folder/name).read_text(encoding="utf-8-sig"))
    print(json.dumps(select(load("review_evidence.json"),load("voc_findings_reuse.json"),
                            args.use,args.finding),ensure_ascii=False,indent=2))
