"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.unitSystemCheck = unitSystemCheck;
function unitSystemCheck(pack) {
    const failures = [];
    const evidence = [];
    const modules = [
        { name: 'title', text: pack.title },
        { name: 'item_highlights', text: pack.item_highlights },
        ...pack.bullet_points.map(b => ({ name: `bullet_${b.number}`, text: `${b.decision_label}: ${b.body}` })),
        { name: 'description', text: pack.product_description.html },
    ];
    const allText = modules.map(m => m.text).join(' ');
    const hasMetric = /\b\d+\s*(mm|cm|meter|°C|celsius)\b/i.test(allText);
    const hasImperial = /\b\d+\s*(inch|inches|in\.?|°F|fahrenheit|feet|ft\.?)\b/i.test(allText);
    if (hasMetric && hasImperial) {
        // Check if dual notation is used (e.g. "8mm (0.31 inch)")
        const hasDualNotation = /\(.*?(inch|in\.?|mm|cm).*?\)/i.test(allText);
        if (!hasDualNotation) {
            failures.push({
                check_id: 'C009', module: 'all',
                issue: 'Mixed metric and imperial units without dual notation',
                found: `metric: ${hasMetric}, imperial: ${hasImperial}, dual: false`,
                suggestion: 'Either use a single unit system OR provide dual notation: e.g. "8mm (0.31 inch)".',
            });
        }
        else {
            evidence.push('Mixed units detected but dual notation present ✓');
        }
    }
    else if (hasMetric) {
        evidence.push('Consistent metric units ✓');
    }
    else if (hasImperial) {
        evidence.push('Consistent imperial units ✓');
    }
    else {
        evidence.push('No measurement units detected (may be intentional) ✓');
    }
    // AWG check — is it used consistently?
    const awgCount = (allText.match(/awg/gi) || []).length;
    evidence.push(`AWG references: ${awgCount}`);
    return {
        result: { check_id: 'C009', name: 'Unit System Consistency', description: 'No mixing of metric/imperial without dual notation', passed: failures.length === 0, severity: 'warning', evidence },
        failures,
    };
}
//# sourceMappingURL=unitSystemCheck.js.map
