#!/usr/bin/env python3
"""Validate bundle copy and map it to the project's Feishu field names."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


LIMITS = {"title": 75, "item_highlights": 125, "bullet": 255}
END_PUNCTUATION = (".", "!", "?", ";", "。", "！", "？", "；")
FORBIDDEN_TITLE_TERMS = ("Bundle", "Pairing")
BRAND_NAME = "haisstronica"


def char_count(value: str) -> int:
    return len(value)


def normalize_bullets(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise ValueError("bullet_points must be a JSON array")
    bullets: list[str] = []
    for item in value:
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, dict):
            label = str(item.get("decision_label", "")).strip()
            body = str(item.get("body", "")).strip()
            text = f"{label}: {body}" if label and body else body or label
        else:
            raise ValueError("Each bullet must be a string or object")
        bullets.append(re.sub(r"\s+", " ", text).strip())
    return bullets


def normalize_for_match(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def normalize_brand_case(value: str) -> str:
    """Keep the required customer-facing brand spelling consistently lowercase."""
    return re.sub(rf"\b{re.escape(BRAND_NAME)}\b", BRAND_NAME, value, flags=re.IGNORECASE)


def validate_spec_coverage(
    value: Any, title: str, highlights: str
) -> tuple[list[dict[str, Any]], list[str], list[str], list[str]]:
    if value is None:
        return [], [], [], []
    if not isinstance(value, dict):
        return [], [], [], ["spec_validation must be a JSON object"]

    errors: list[str] = []
    results: list[dict[str, Any]] = []
    combined = normalize_for_match(f"{title} {highlights}")
    title_text = normalize_for_match(title)
    required_groups = value.get("required_groups", [])
    forbidden_phrases = value.get("forbidden_phrases", [])
    forbidden_title_phrases = value.get("forbidden_title_phrases", [])

    if not isinstance(required_groups, list):
        errors.append("spec_validation.required_groups must be a JSON array")
        required_groups = []
    for index, group in enumerate(required_groups, 1):
        if not isinstance(group, dict):
            errors.append(f"required spec group {index} must be a JSON object")
            continue
        label = str(group.get("label", "")).strip() or f"group {index}"
        phrases = group.get("phrases", [])
        if not isinstance(phrases, list) or not phrases:
            errors.append(f"required spec group '{label}' must contain phrases")
            continue
        clean_phrases = [str(phrase).strip() for phrase in phrases if str(phrase).strip()]
        if not clean_phrases:
            errors.append(f"required spec group '{label}' must contain non-empty phrases")
            continue
        scope = str(group.get("scope", "title_or_highlights")).strip()
        if scope not in {"title", "title_or_highlights"}:
            errors.append(
                f"required spec group '{label}' scope must be 'title' or 'title_or_highlights'"
            )
            continue
        search_text = title_text if scope == "title" else combined
        matched = [phrase for phrase in clean_phrases if normalize_for_match(phrase) in search_text]
        results.append(
            {"label": label, "scope": scope, "phrases": clean_phrases, "matched": matched}
        )
        if not matched:
            errors.append(
                f"{scope} must include one phrase for '{label}': "
                + " | ".join(clean_phrases)
            )

    if not isinstance(forbidden_phrases, list):
        errors.append("spec_validation.forbidden_phrases must be a JSON array")
        forbidden_phrases = []
    forbidden_hits = [
        str(phrase).strip()
        for phrase in forbidden_phrases
        if str(phrase).strip() and normalize_for_match(str(phrase)) in combined
    ]
    for phrase in forbidden_hits:
        errors.append(f"title + item_highlights must not include forbidden phrase '{phrase}'")

    if not isinstance(forbidden_title_phrases, list):
        errors.append("spec_validation.forbidden_title_phrases must be a JSON array")
        forbidden_title_phrases = []
    forbidden_title_hits = [
        str(phrase).strip()
        for phrase in forbidden_title_phrases
        if str(phrase).strip() and normalize_for_match(str(phrase)) in title_text
    ]
    for phrase in forbidden_title_hits:
        errors.append(f"title must not include forbidden phrase '{phrase}'")

    return results, forbidden_hits, forbidden_title_hits, errors


def validate_listing(data: dict[str, Any]) -> tuple[dict[str, str], dict[str, Any]]:
    title = re.sub(r"\s+", " ", str(data.get("title", ""))).strip()
    title = normalize_brand_case(title)
    highlights = re.sub(r"\s+", " ", str(data.get("item_highlights", ""))).strip()
    bullets = normalize_bullets(data.get("bullet_points"))
    errors: list[str] = []

    spec_results, forbidden_hits, forbidden_title_hits, spec_errors = validate_spec_coverage(
        data.get("spec_validation"), title, highlights
    )
    errors.extend(spec_errors)

    if not title or char_count(title) > LIMITS["title"]:
        errors.append(f"title must be 1-{LIMITS['title']} characters; got {char_count(title)}")
    for term in FORBIDDEN_TITLE_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", title, re.IGNORECASE):
            errors.append(f"title must not include forbidden term '{term}'")
    if not highlights or char_count(highlights) > LIMITS["item_highlights"]:
        errors.append(f"item_highlights must be 1-{LIMITS['item_highlights']} characters; got {char_count(highlights)}")
    if len(bullets) != 5:
        errors.append(f"bullet_points must contain exactly 5 items; got {len(bullets)}")
    for index, bullet in enumerate(bullets, 1):
        if not 10 <= char_count(bullet) <= LIMITS["bullet"]:
            errors.append(f"bullet {index} must be 10-{LIMITS['bullet']} characters; got {char_count(bullet)}")
        if ":" not in bullet:
            errors.append(f"bullet {index} must use DECISION LABEL: body format")
        if bullet.endswith(END_PUNCTUATION):
            errors.append(f"bullet {index} must not end with punctuation")

    if errors:
        raise ValueError("; ".join(errors))

    fields = {
        "Bundle-标题": title,
        "Bundle-亮点": highlights,
        **{f"Bundle-五点{i}": bullet for i, bullet in enumerate(bullets, 1)},
    }
    report = {
        "all_passed": True,
        "char_counts": {
            "title": char_count(title),
            "item_highlights": char_count(highlights),
            "bullet_points": [char_count(value) for value in bullets],
        },
        "limits": LIMITS,
        "spec_validation": {
            "all_required_groups_covered": all(item["matched"] for item in spec_results),
            "required_groups": spec_results,
            "forbidden_phrase_hits": forbidden_hits,
            "forbidden_title_phrase_hits": forbidden_title_hits,
        },
    }
    return fields, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate bundle copy and create Feishu fields JSON")
    parser.add_argument("--listing-json", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report")
    args = parser.parse_args()

    data = json.loads(Path(args.listing_json).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("listing JSON must contain an object")
    try:
        fields, report = validate_listing(data)
    except ValueError as exc:
        raise SystemExit(f"Validation failed: {exc}") from exc

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fields, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output.resolve()), **report}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
