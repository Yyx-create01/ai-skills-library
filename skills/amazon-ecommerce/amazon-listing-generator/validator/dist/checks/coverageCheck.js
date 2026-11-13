"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.requiredInfoCoverageCheck = requiredInfoCoverageCheck;
exports.buyerBlockerCoverageCheck = buyerBlockerCoverageCheck;
function requiredInfoCoverageCheck(pack, contract) {
    const failures = [];
    const evidence = [];
    const allText = [
        pack.title,
        pack.item_highlights,
        ...pack.bullet_points.map(b => `${b.decision_label}: ${b.body}`),
        pack.product_description.html,
        pack.product_description.plain_text,
        pack.backend_search_terms,
    ].join(' ').toLowerCase();
    // Check module contracts for required_info_units
    const allContracts = [
        ...(contract.module_contracts.title.required_info_units).map(id => ({ id, module: 'title' })),
        ...(contract.module_contracts.item_highlights.required_info_units).map(id => ({ id, module: 'item_highlights' })),
        ...contract.module_contracts.bullets.flatMap(bc => bc.required_info_units.map(id => ({ id, module: bc.module }))),
        ...contract.module_contracts.image_scripts.flatMap(ic => ic.required_info_units.map(id => ({ id, module: ic.module }))),
        ...contract.module_contracts.aplus.modules.flatMap(am => am.required_info_units.map(id => ({ id, module: am.module }))),
        ...(contract.module_contracts.product_description.required_info_units).map(id => ({ id, module: 'product_description' })),
    ];
    let covered = 0;
    let missing = 0;
    for (const { id, module } of allContracts) {
        const unit = contract.verified_pool.find(u => u.info_unit_id === id);
        if (!unit) {
            failures.push({ check_id: 'C007', module, issue: 'Required info_unit not found in verified_pool', found: `id: ${id}`, suggestion: 'Add to verified_pool or remove from required_info_units.' });
            missing++;
            continue;
        }
        if (allText.includes(unit.content.toLowerCase())) {
            covered++;
        }
        else {
            failures.push({ check_id: 'C007', module, issue: `Required info_unit "${unit.content}" not found in listing`, found: `Expected in ${module}`, suggestion: `Insert "${unit.content}" into ${module} or adjust routing_table.` });
            missing++;
        }
    }
    evidence.push(`${covered}/${allContracts.length} required info units covered, ${missing} missing`);
    if (missing === 0)
        evidence.push('All required info units present ✓');
    return {
        result: { check_id: 'C007', name: 'Required Info Coverage', description: 'Every required_info_unit in module contracts appears in its designated module', passed: missing === 0, severity: 'blocking', evidence },
        failures,
    };
}
function buyerBlockerCoverageCheck(pack, contract) {
    const failures = [];
    const evidence = [];
    // Check that key blocker signals are answered somewhere
    const blockerTopics = [
        { topic: 'crimp|hold|secure|pull', label: 'crimp reliability' },
        { topic: 'compatib|fit|gauge|awg', label: 'compatibility' },
        { topic: 'install|use|strip|crimp tool', label: 'installation ease' },
        { topic: 'corrosion|rust|oxid', label: 'corrosion resistance' },
        { topic: 'heat|melt|fire|safety', label: 'safety/heat resistance' },
    ];
    const bulletText = pack.bullet_points.map(b => `${b.decision_label}: ${b.body}`).join(' ');
    const aplusText = pack.aplus_content.modules.flatMap(m => m.content_blocks).join(' ');
    const descText = pack.product_description.html;
    const allText = bulletText + ' ' + aplusText + ' ' + descText;
    for (const { topic, label } of blockerTopics) {
        if (new RegExp(topic, 'i').test(allText)) {
            evidence.push(`"${label}" covered ✓`);
        }
        else {
            failures.push({
                check_id: 'C008', module: 'bullets/aplus/description',
                issue: `Buyer blocker "${label}" not addressed`,
                found: 'No matching content in bullets, A+, or description',
                suggestion: `Add content addressing "${label}" to at least one of: bullets, image scripts, A+, or product description.`,
            });
        }
    }
    return {
        result: { check_id: 'C008', name: 'Buyer Blocker Coverage', description: 'Key purchase blockers and buyer concerns are addressed in at least one module', passed: failures.length <= 1, severity: 'warning', evidence },
        failures,
    };
}
//# sourceMappingURL=coverageCheck.js.map
