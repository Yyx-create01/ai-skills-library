"""A+ Plan Integrity Check — validates the plan itself, not the
rendered A+ content it describes.

v3 produces A+ module plans (execution instructions for content designers),
not rendered A+ pages. This check validates:
- Is every module VOC-anchored?
- Is the two-half structure intact?
- Does the strategy selection have a data-driven rationale?
- Are required fields filled per module?
"""

from datetime import datetime, timezone
from typing import Dict, List


REQUIRED_MODULE_FIELDS = [
    "module_id", "module_type", "strategy_alignment", "half",
    "information_goal", "content_direction",
]

EXPECTED_HALVES = {"top", "bottom"}
VALID_EVIDENCE_LEVELS = {"high", "medium", "narrative_only"}


def run_plan_integrity_check(plan_data: dict) -> dict:
    """Run integrity checks on an A+ content plan.

    Args:
        plan_data: Raw dict parsed from aplus_content_plan.json.

    Returns:
        Dict report with pass/fail and per-module issues.
    """
    issues = []
    module_results = []

    # ── Plan-level checks ──

    # Strategy selection rationale
    strategy = plan_data.get("primary_strategy", "")
    rationale = plan_data.get("strategy_rationale", "")
    scores = plan_data.get("strategy_selection_scores", {})

    if not strategy:
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "strategy_missing",
            "detail": "primary_strategy is empty. Must select one of: "
                      "frontal_surpass | dimension_shift | scene_exclusivity | trust_clarity.",
        })
    if not rationale or len(rationale) < 20:
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "strategy_rationale_missing",
            "detail": "strategy_rationale is missing or too short. "
                      "The strategy choice must be justified with specific VOC data points.",
        })
    if not scores:
        issues.append({
            "level": "plan", "severity": "warning",
            "rule": "strategy_scores_missing",
            "detail": "strategy_selection_scores is empty. "
                      "The 4-strategy scoring should be shown for transparency.",
        })

    # Two-half architecture
    two_half = plan_data.get("two_half_architecture", {})
    if not two_half:
        issues.append({
            "level": "plan", "severity": "warning",
            "rule": "two_half_missing",
            "detail": "two_half_architecture is absent. The plan should explicitly "
                      "state the top-half (emotional capture) and bottom-half "
                      "(rational reassure) goals.",
        })
    else:
        if not two_half.get("top_half_goal"):
            issues.append({
                "level": "plan", "severity": "warning",
                "rule": "top_half_goal_missing",
                "detail": "two_half_architecture.top_half_goal is empty.",
            })
        if not two_half.get("bottom_half_goal"):
            issues.append({
                "level": "plan", "severity": "warning",
                "rule": "bottom_half_goal_missing",
                "detail": "two_half_architecture.bottom_half_goal is empty.",
            })

    # Compliance
    constraints = plan_data.get("global_constraints", {})
    if not constraints:
        issues.append({
            "level": "plan", "severity": "warning",
            "rule": "compliance_constraints_missing",
            "detail": "global_constraints is empty. Must include compliance_red_lines "
                      "(Amazon prohibits superlatives, guarantees, competitor names in A+).",
        })
    elif not constraints.get("compliance_red_lines"):
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "compliance_red_lines_missing",
            "detail": "global_constraints.compliance_red_lines is missing. "
                      "Every A+ plan must state what Amazon prohibits.",
        })

    # ── Module-level checks ──
    modules = plan_data.get("modules", [])
    if len(modules) < 3:
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "too_few_modules",
            "detail": f"Only {len(modules)} module(s). Minimum 3 required "
                      "(at least 1 top-half + 1 bottom-half).",
        })
    elif len(modules) > 7:
        issues.append({
            "level": "plan", "severity": "warning",
            "rule": "too_many_modules",
            "detail": f"{len(modules)} modules. Amazon A+ supports 5-7 modules max. "
                      "More than 7 may be rejected or truncated.",
        })

    # Top/bottom half distribution
    top_count = sum(1 for m in modules if m.get("half") == "top")
    bottom_count = sum(1 for m in modules if m.get("half") == "bottom")
    if top_count < 1:
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "no_top_half_modules",
            "detail": "No modules assigned to top half. "
                      "Need ≥1 photography-forward module for emotional capture.",
        })
    if bottom_count < 1:
        issues.append({
            "level": "plan", "severity": "blocker",
            "rule": "no_bottom_half_modules",
            "detail": "No modules assigned to bottom half. "
                      "Need ≥1 visual FAQ/proof module for rational reassurance.",
        })

    # Check half ordering: all top < all bottom
    top_orders = [m.get("order", 0) for m in modules if m.get("half") == "top"]
    bottom_orders = [m.get("order", 0) for m in modules if m.get("half") == "bottom"]
    if top_orders and bottom_orders:
        if max(top_orders) > min(bottom_orders):
            issues.append({
                "level": "plan", "severity": "warning",
                "rule": "half_ordering_violation",
                "detail": f"Top-half max order {max(top_orders)} > "
                          f"bottom-half min order {min(bottom_orders)}. "
                          f"All top-half modules should precede bottom-half.",
            })

    # Per-module checks
    for m in modules:
        mod_id = m.get("module_id", "?")
        mod_issues = []

        # Required field completeness
        for field in REQUIRED_MODULE_FIELDS:
            value = m.get(field, "")
            if not value or (isinstance(value, str) and not value.strip()):
                mod_issues.append({
                    "severity": "blocker",
                    "rule": f"field_empty:{field}",
                    "detail": f"Required field '{field}' is empty.",
                })

        # Half validity
        half = m.get("half", "")
        if half and half not in EXPECTED_HALVES:
            mod_issues.append({
                "severity": "blocker",
                "rule": "invalid_half",
                "detail": f"half='{half}' is not valid. Use 'top' or 'bottom'.",
            })

        # VOC anchoring
        voc_anchor = m.get("voc_anchor", [])
        if not voc_anchor:
            mod_issues.append({
                "severity": "warning",
                "rule": "voc_anchor_missing",
                "detail": "voc_anchor is empty. Every module should trace to "
                          "at least one review_id. Without it, the content is "
                          "marketing opinion, not VOC-driven.",
            })

        # evidence_required validity
        evidence = m.get("evidence_required", "")
        if evidence and evidence not in VALID_EVIDENCE_LEVELS:
            mod_issues.append({
                "severity": "warning",
                "rule": "invalid_evidence_level",
                "detail": f"evidence_required='{evidence}' is not valid. "
                          f"Use: {VALID_EVIDENCE_LEVELS}.",
            })

        # Alt-text (Rufus compatibility)
        if not m.get("alt_text") or not m["alt_text"].strip():
            mod_issues.append({
                "severity": "warning",
                "rule": "alt_text_missing",
                "detail": "alt_text is empty. Required for Rufus (Amazon AI "
                          "shopping assistant) indexing of A+ images.",
            })

        # Headline uses buyer language? (heuristic)
        headline = m.get("headline_candidate", "")
        if headline and len(headline.split()) < 2:
            mod_issues.append({
                "severity": "warning",
                "rule": "headline_too_short",
                "detail": f"headline_candidate is only {len(headline.split())} word(s). "
                          "Should be a complete thought using buyer language from VOC.",
            })

        result = {
            "module_id": mod_id,
            "passed": len([i for i in mod_issues if i["severity"] == "blocker"]) == 0,
            "issues": mod_issues,
        }
        module_results.append(result)
        issues.extend([{**i, "level": mod_id} for i in mod_issues])

    blockers = [i for i in issues if i["severity"] == "blocker"]
    warnings = [i for i in issues if i["severity"] == "warning"]

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "overall_pass": len(blockers) == 0,
        "total_issues": len(issues),
        "blockers": len(blockers),
        "warnings": len(warnings),
        "module_results": module_results,
        "all_issues": issues,
    }


def print_plan_integrity_report(report: dict) -> None:
    """Print a human-readable plan integrity report."""
    print("\n" + "=" * 60)
    print("  A+ PLAN INTEGRITY CHECK")
    print("=" * 60)
    status = "✅ PASS" if report["overall_pass"] else "❌ FAIL"
    print(f"  Overall: {status}")
    print(f"  Issues: {report['blockers']} blockers, "
          f"{report['warnings']} warnings\n")

    for r in report["module_results"]:
        if not r["issues"]:
            print(f"  {r['module_id']}: ✅")
        else:
            status = "❌" if not r["passed"] else "⚠️"
            print(f"  {r['module_id']}: {status}")
            for issue in r["issues"]:
                icon = "🔴" if issue["severity"] == "blocker" else "🟡"
                print(f"    {icon} [{issue['rule']}] {issue['detail']}")

    # Print plan-level issues not tied to a module
    plan_issues = [i for i in report["all_issues"] if i["level"] == "plan"]
    if plan_issues:
        print("\n  Plan-level issues:")
        for i in plan_issues:
            icon = "🔴" if i["severity"] == "blocker" else "🟡"
            print(f"    {icon} [{i['rule']}] {i['detail']}")

    print("=" * 60 + "\n")
