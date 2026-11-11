#!/usr/bin/env python3
"""
Step 2: Classify inventory by age, velocity, margin → urgency & priority scoring.
"""

import json
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    classify_age_tier, classify_margin_tier, classify_velocity_score,
    AGE_TIERS, MARGIN_TIERS, LTSF_RISK_DAYS, DECISION_WEIGHTS,
    get_output_dir,
)

# ============================================================
# Urgency Matrix: Age Tier x Margin Tier x Velocity → Urgency
# ============================================================

# urgency_level: CRITICAL > HIGH > MEDIUM > LOW
URGENCY_MATRIX = {
    # Emergency age (365+ days): always CRITICAL
    ("emergency", "negative"): "CRITICAL",
    ("emergency", "thin"): "CRITICAL",
    ("emergency", "moderate"): "CRITICAL",
    ("emergency", "healthy"): "CRITICAL",

    # Critical age (270-365): always CRITICAL due to impending LTSF
    ("critical", "negative"): "CRITICAL",
    ("critical", "thin"): "CRITICAL",
    ("critical", "moderate"): "CRITICAL",
    ("critical", "healthy"): "HIGH",  # healthy margin + not yet emergency → HIGH not critical

    # High age (180-270):
    ("high", "negative"): "CRITICAL",
    ("high", "thin"): "HIGH",
    ("high", "moderate"): "HIGH",
    ("high", "healthy"): "MEDIUM",

    # Monitor age (90-180):
    ("monitor", "negative"): "HIGH",
    ("monitor", "thin"): "MEDIUM",
    ("monitor", "moderate"): "MEDIUM",
    ("monitor", "healthy"): "LOW",

    # Normal age (0-90):
    ("normal", "negative"): "MEDIUM",
    ("normal", "thin"): "MEDIUM",
    ("normal", "moderate"): "LOW",
    ("normal", "healthy"): "LOW",
}

URGENCY_LABELS = {
    "CRITICAL": ("🔴 危急", "#ef4444", "立即处理"),
    "HIGH": ("🟠 高优先", "#f97316", "本周处理"),
    "MEDIUM": ("🟡 中等", "#f59e0b", "30天内处理"),
    "LOW": ("🟢 低优先", "#22c55e", "监控"),
}


def load_parsed_inventory():
    """Load parsed_inventory.json."""
    path = os.path.join(get_output_dir(), 'parsed_inventory.json')
    if not os.path.exists(path):
        print(f"ERROR: {path} not found. Run parse_reports.py first.")
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def determine_urgency(age_tier, margin_tier, daily_velocity):
    """Determine urgency level from matrix, with velocity adjustment."""
    key = (age_tier, margin_tier)
    urgency = URGENCY_MATRIX.get(key, "MEDIUM")

    # Velocity adjustment: dead stock gets urgency bump
    if daily_velocity == 0 and urgency in ("MEDIUM", "LOW"):
        urgency = "HIGH"
    elif daily_velocity == 0 and urgency == "HIGH":
        urgency = "CRITICAL"

    return urgency


def compute_priority_score(rec):
    """Compute a 0-1 priority score for ranking products."""
    urgency_map = {"CRITICAL": 1.0, "HIGH": 0.7, "MEDIUM": 0.4, "LOW": 0.1}
    urgency_numeric = urgency_map.get(rec.get('urgency_level', 'LOW'), 0.1)

    # Normalize inventory value (0-1 within batch)
    # We'll normalize after we have all scores

    # Velocity: lower = more urgent
    velocity_score = rec.get('velocity_score', 5.0)
    velocity_factor = 1.0 - min(velocity_score / 10.0, 1.0)

    # LTSF risk flag
    ltsf_factor = 1.0 if rec.get('ltsf_risk_flag', False) else 0.0

    # Age days normalized
    age_days = rec.get('age_days', 0)
    age_factor = min(age_days / 365.0, 1.0)

    return {
        'urgency_numeric': urgency_numeric,
        'velocity_factor': velocity_factor,
        'ltsf_factor': ltsf_factor,
        'age_factor': age_factor,
        'inventory_value': rec.get('inventory_value_at_risk', 0),
    }


def classify_all(records):
    """Classify all records and add age_tier, margin_tier, velocity_score, urgency_level."""
    print("\n" + "=" * 50)
    print("Step 2: Classify Inventory")
    print("=" * 50)

    results = []
    stats = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}

    for rec in records:
        # Age classification
        age_tier, age_label, age_color = classify_age_tier(rec.get('age_days', 0))
        rec['age_tier'] = age_tier
        rec['age_label'] = age_label
        rec['age_color'] = age_color

        # Margin classification
        margin_tier, margin_label, margin_color = classify_margin_tier(rec.get('gross_margin_pct', 0))
        rec['margin_tier'] = margin_tier
        rec['margin_label'] = margin_label
        rec['margin_color'] = margin_color

        # Velocity score
        velocity_score = classify_velocity_score(rec.get('daily_velocity', 0))
        rec['velocity_score'] = round(velocity_score, 1)
        rec['velocity_trend'] = determine_velocity_trend(rec)

        # Urgency
        urgency = determine_urgency(age_tier, margin_tier, rec.get('daily_velocity', 0))
        rec['urgency_level'] = urgency
        rec['urgency_label'] = URGENCY_LABELS[urgency][0]
        rec['urgency_color'] = URGENCY_LABELS[urgency][1]
        rec['urgency_action'] = URGENCY_LABELS[urgency][2]
        stats[urgency] += 1

        # LTSF risk flag
        rec['ltsf_risk_flag'] = (
            rec.get('age_days', 0) >= (365 - LTSF_RISK_DAYS) or
            (rec.get('est_ltsf_amount', 0) > 0)
        )

        results.append(rec)

    # Compute priority scores with normalization
    priority_data = [compute_priority_score(r) for r in results]
    max_inv_value = max((p['inventory_value'] for p in priority_data), default=1)

    for i, rec in enumerate(results):
        pd = priority_data[i]
        inv_factor = pd['inventory_value'] / max_inv_value if max_inv_value > 0 else 0

        priority_score = (
            DECISION_WEIGHTS['recovery_weight'] * pd['urgency_numeric'] +
            DECISION_WEIGHTS['speed_weight'] * pd['velocity_factor'] +
            DECISION_WEIGHTS['certainty_weight'] * pd['ltsf_factor'] +
            DECISION_WEIGHTS['roi_weight'] * pd['age_factor']
        )
        rec['priority_score'] = round(priority_score, 4)
        rec['priority_score_details'] = {
            'urgency_numeric': round(pd['urgency_numeric'], 3),
            'velocity_factor': round(pd['velocity_factor'], 3),
            'ltsf_factor': round(pd['ltsf_factor'], 3),
            'age_factor': round(pd['age_factor'], 3),
            'inventory_value_factor': round(inv_factor, 3),
        }

    # Sort by priority score descending
    results.sort(key=lambda r: r['priority_score'], reverse=True)

    # Print summary
    print(f"\n  Total products analyzed: {len(results)}")
    print(f"  🔴 CRITICAL: {stats['CRITICAL']}")
    print(f"  🟠 HIGH:     {stats['HIGH']}")
    print(f"  🟡 MEDIUM:   {stats['MEDIUM']}")
    print(f"  🟢 LOW:      {stats['LOW']}")

    # Save
    output_path = os.path.join(get_output_dir(), 'classification_results.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  → {output_path}")

    return results


def determine_velocity_trend(rec):
    """Determine velocity trend: accelerating / stable / decelerating / dead."""
    dv = rec.get('daily_velocity', 0)
    if dv <= 0:
        return "dead"
    # Use 30d vs 7d ratio if both available
    sold_30d = rec.get('units_sold_30d', 0)
    sold_7d = rec.get('units_sold_7d', 0)
    if sold_30d > 0 and sold_7d > 0:
        daily_30 = sold_30d / 30.0
        daily_7 = sold_7d / 7.0
        ratio = daily_7 / daily_30 if daily_30 > 0 else 1.0
        if ratio > 1.3:
            return "accelerating"
        elif ratio < 0.7:
            return "decelerating"
        else:
            return "stable"
    return "stable"


if __name__ == '__main__':
    records = load_parsed_inventory()
    if records:
        classify_all(records)
    else:
        print("No inventory data to classify. Provide CSV files or manual input to parse_reports.py first.")
