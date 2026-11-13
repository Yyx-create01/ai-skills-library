"""Review weighting — not all reviews are equally informative.

Amazon reviews come with embedded quality signals that buyers themselves
generate. A review with 200 helpful votes is more representative of market
sentiment than one with 0. This module calculates a per-review weight that
feeds into tag statistics and frequency calculations.

The weight is multiplicative: base 1.0 × signal adjustments.
"""

from typing import Dict, Optional


# ═══════════════════════════════════════════════════════════════
# Signal detection
# ═══════════════════════════════════════════════════════════════

def _safe_float(value) -> float:
    """Safely convert a value to float, returning 0.0 on failure."""
    if value is None:
        return 0.0
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def _safe_int(value) -> int:
    """Safely convert a value to int, returning 0 on failure."""
    if value is None:
        return 0
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def _has_value(value) -> bool:
    """Check if a value is truthy (not None, not empty string, not NaN)."""
    if value is None:
        return False
    if isinstance(value, float) and value != value:  # NaN check
        return False
    if isinstance(value, str) and value.strip() == "":
        return False
    return True


# ═══════════════════════════════════════════════════════════════
# Column sniffing
# ═══════════════════════════════════════════════════════════════

# Standard Amazon export columns + common variants
HELPFUL_VOTES_COLUMNS = [
    "HelpfulnessNumerator", "helpful_votes", "helpful_count",
    "helpful", "votes_helpful", "helpfulness",
]
VERIFIED_COLUMNS = [
    "Verified", "verified_purchase", "VerifiedPurchase",
    "is_verified", "verified",
]
VINE_COLUMNS = [
    "Vine", "vine_voice", "VineVoice", "is_vine",
]
IMAGES_COLUMNS = [
    "Images", "images_count", "has_images", "image_count",
    "num_images", "photos",
]


def detect_review_quality_columns(df_columns: list) -> Dict[str, Optional[str]]:
    """Detect which review quality columns exist in the dataset.

    Returns a dict mapping signal type to the actual column name found.
    Unavailable signals map to None.
    """
    cols_lower = {str(c).lower(): c for c in df_columns}

    def _find(keywords: list) -> Optional[str]:
        for kw in keywords:
            kw_lower = kw.lower()
            # Exact match first
            if kw_lower in cols_lower:
                return cols_lower[kw_lower]
            # Contains match
            for col_lower, col_orig in cols_lower.items():
                if kw_lower in col_lower:
                    return col_orig
        return None

    return {
        "helpful_votes": _find(HELPFUL_VOTES_COLUMNS),
        "helpful_total": "HelpfulnessDenominator",  # Standard Amazon export column name
        "verified": _find(VERIFIED_COLUMNS),
        "vine": _find(VINE_COLUMNS),
        "images": _find(IMAGES_COLUMNS),
    }


# ═══════════════════════════════════════════════════════════════
# Weight calculation
# ═══════════════════════════════════════════════════════════════

def calculate_review_weight(review: Dict, detected_cols: Dict[str, Optional[str]],
                            weight_config: Optional[Dict] = None) -> float:
    """Calculate the trust/quality weight for a single review.

    Base weight = 1.0. Each detected signal multiplies the base.

    Args:
        review: Raw review dict with all original columns.
        detected_cols: Output of detect_review_quality_columns().
        weight_config: Optional overrides for signal multipliers.

    Returns:
        Weight in range [0.1, 3.0] — floored at 0.1 to never fully zero a review.
    """
    cfg = weight_config or DEFAULT_WEIGHTS
    weight = 1.0

    # ── Signal 1: Helpful votes ──
    helpful_col = detected_cols.get("helpful_votes")
    if helpful_col and helpful_col in review:
        helpful = _safe_int(review[helpful_col])
        if helpful >= 200:
            weight *= cfg.get("helpful_200plus", 3.0)
        elif helpful >= 100:
            weight *= cfg.get("helpful_100plus", 2.5)
        elif helpful >= 50:
            weight *= cfg.get("helpful_50plus", 2.0)
        elif helpful >= 10:
            weight *= cfg.get("helpful_10plus", 1.5)
        elif helpful >= 1:
            weight *= cfg.get("helpful_1plus", 1.2)
        # helpful=0: no adjustment (neutral)

    # ── Signal 2: Verified purchase ──
    verified_col = detected_cols.get("verified")
    if verified_col and verified_col in review:
        val = review[verified_col]
        if _has_value(val):
            val_str = str(val).strip().upper()
            if val_str in ("Y", "YES", "TRUE", "1", "VERIFIED", "VERIFIED_PURCHASE"):
                weight *= cfg.get("verified_purchase", 1.5)

    # ── Signal 3: Vine Voice ──
    vine_col = detected_cols.get("vine")
    if vine_col and vine_col in review:
        val = review[vine_col]
        if _has_value(val):
            val_str = str(val).strip().upper()
            if val_str in ("Y", "YES", "TRUE", "1", "VINE"):
                weight *= cfg.get("vine_voice", 1.2)
            elif val_str in ("N", "NO", "FALSE", "0"):
                pass  # Explicitly not Vine — no adjustment

    # ── Signal 4: Has images/video ──
    images_col = detected_cols.get("images")
    if images_col and images_col in review:
        img_count = _safe_int(review[images_col])
        if img_count >= 3:
            weight *= cfg.get("images_3plus", 1.3)
        elif img_count >= 1:
            weight *= cfg.get("images_1plus", 1.2)

    # ── Signal 5: Unverified purchase penalty ──
    # If verified column exists AND review is explicitly NOT verified,
    # apply a penalty (unverified reviews may be fake/competitor)
    if verified_col and verified_col in review:
        val = review[verified_col]
        if _has_value(val):
            val_str = str(val).strip().upper()
            if val_str in ("N", "NO", "FALSE", "0", "UNVERIFIED"):
                weight *= cfg.get("unverified_penalty", 0.3)

    # ── Clamp ──
    return max(cfg.get("floor", 0.1), min(weight, cfg.get("ceiling", 3.0)))


# ═══════════════════════════════════════════════════════════════
# Default weights
# ═══════════════════════════════════════════════════════════════

DEFAULT_WEIGHTS = {
    # Helpful votes tiers
    "helpful_200plus": 3.0,
    "helpful_100plus": 2.5,
    "helpful_50plus": 2.0,
    "helpful_10plus": 1.5,
    "helpful_1plus": 1.2,

    # Verification
    "verified_purchase": 1.5,
    "vine_voice": 1.2,
    "unverified_penalty": 0.3,

    # Media
    "images_3plus": 1.3,
    "images_1plus": 1.2,

    # Boundaries
    "floor": 0.1,
    "ceiling": 3.0,
}


# ═══════════════════════════════════════════════════════════════
# Batch processing
# ═══════════════════════════════════════════════════════════════

def enrich_reviews_with_weights(reviews: list, detected_cols: dict) -> list:
    """Add review_weight field to each review in place.

    Also adds a _quality_signals dict for auditability.

    Returns the same list (mutated in place).
    """
    for review in reviews:
        weight = calculate_review_weight(review, detected_cols)
        review["review_weight"] = weight

        # Audit trail — which signals contributed
        signals = {"base": 1.0, "weight": weight}
        helpful_col = detected_cols.get("helpful_votes")
        verified_col = detected_cols.get("verified")
        vine_col = detected_cols.get("vine")
        images_col = detected_cols.get("images")

        if helpful_col and helpful_col in review:
            signals["helpful_votes"] = _safe_int(review[helpful_col])
        if verified_col and verified_col in review:
            signals["verified"] = str(review[verified_col])[:50]
        if vine_col and vine_col in review:
            signals["vine"] = str(review[vine_col])[:50]
        if images_col and images_col in review:
            signals["images"] = _safe_int(review[images_col])

        review["_quality_signals"] = signals

    return reviews


def print_weight_summary(reviews: list) -> None:
    """Print a summary of review weight distribution."""
    if not reviews:
        return

    weights = [r.get("review_weight", 1.0) for r in reviews]
    avg = sum(weights) / len(weights)
    min_w = min(weights)
    max_w = max(weights)

    # Distribution buckets
    buckets = {"0.1-0.5": 0, "0.5-1.0": 0, "1.0": 0, "1.0-2.0": 0, "2.0-3.0": 0}
    for w in weights:
        if w <= 0.5:
            buckets["0.1-0.5"] += 1
        elif w < 1.0:
            buckets["0.5-1.0"] += 1
        elif w == 1.0:
            buckets["1.0"] += 1
        elif w <= 2.0:
            buckets["1.0-2.0"] += 1
        else:
            buckets["2.0-3.0"] += 1

    # Signal coverage
    helpful_count = sum(1 for r in reviews
                        if r.get("_quality_signals", {}).get("helpful_votes", 0) > 0)
    verified_count = sum(1 for r in reviews
                         if "verified" in r.get("_quality_signals", {}))
    vine_count = sum(1 for r in reviews
                     if "vine" in r.get("_quality_signals", {}))

    print(f"\n  Review Weight Distribution:")
    print(f"    Average: {avg:.2f}  |  Range: [{min_w:.1f}, {max_w:.1f}]")
    print(f"    Distribution: " +
          ", ".join(f"{k}: {v}" for k, v in buckets.items() if v > 0))
    print(f"    Signal coverage: helpful_votes={helpful_count}, "
          f"verified={verified_count}, vine={vine_count}")
