"""Validate recorded sample evidence and comparable supplier quotations; offline only."""
from __future__ import annotations
import argparse
import csv
from datetime import date
import json
import math
from pathlib import Path

GATES = ('task_compatibility', 'compliance', 'ip_screening', 'economics')

def finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)

def valid_date(value, as_of):
    try:
        return date.fromisoformat(value) <= as_of
    except (ValueError, TypeError):
        return False

def assess(payload):
    for key in ('project_id', 'spec_revision', 'as_of', 'currency'):
        if not isinstance(payload.get(key), str) or not payload[key].strip():
            raise ValueError('Missing field: ' + key)
    as_of = date.fromisoformat(payload['as_of'])
    revision = payload['spec_revision']
    quantity = payload.get('order_quantity')
    if not finite(quantity) or quantity <= 0 or quantity != int(quantity):
        raise ValueError('order_quantity must be a positive integer')
    requirements = payload.get('requirements', [])
    ids = [r.get('id') for r in requirements]
    if not requirements or any(not i for i in ids) or len(ids) != len(set(ids)):
        raise ValueError('requirements need unique, non-empty IDs')
    observations = payload.get('observations', [])
    issues = []
    for o in observations:
        if o.get('requirement_id') not in ids:
            issues.append('Observation references unknown requirement: ' + str(o.get('requirement_id')))
    results = []
    for r in requirements:
        errors = []
        minimum = r.get('min_samples')
        allowed = r.get('allowed_failures')
        if not finite(minimum) or minimum < 1 or minimum != int(minimum):
            errors.append('min_samples must be a positive integer')
        if not finite(allowed) or allowed < 0 or allowed != int(allowed) or (finite(minimum) and allowed >= minimum):
            errors.append('invalid allowed_failures')
        if not isinstance(r.get('critical'), bool):
            errors.append('critical must be explicit boolean')
        if r.get('critical') and allowed != 0:
            errors.append('critical requirement must allow zero failures')
        bounds = [r[k] for k in ('min', 'max') if k in r]
        if not bounds or not all(finite(v) for v in bounds):
            errors.append('at least one finite acceptance bound required')
        elif 'min' in r and 'max' in r and r['min'] > r['max']:
            errors.append('min exceeds max')
        for k in ('need_evidence_id', 'metric', 'unit', 'method'):
            if not r.get(k):
                errors.append('missing ' + k)
        approval = r.get('approval', {})
        approved = bool(approval.get('by') and approval.get('basis') and valid_date(approval.get('at'), as_of))
        current, ignored = [], 0
        seen = set()
        for o in observations:
            if o.get('requirement_id') != r['id']:
                continue
            if o.get('spec_revision') != revision:
                ignored += 1
                continue
            sample_id = o.get('sample_id')
            if not sample_id or sample_id in seen:
                errors.append('missing or duplicate independent sample ID')
            seen.add(sample_id)
            if (not o.get('lot_id') or not o.get('source') or not finite(o.get('value'))
                    or o.get('unit') != r.get('unit') or not valid_date(o.get('tested_at'), as_of)):
                errors.append('invalid observation evidence/unit/date/value')
            else:
                current.append(o)
        failures = sum(('min' in r and finite(r['min']) and o['value'] < r['min']) or
                       ('max' in r and finite(r['max']) and o['value'] > r['max']) for o in current)
        if errors:
            status = 'invalid'
        elif not approved:
            status = 'unverified'
        elif (r['critical'] and failures) or failures > allowed:
            status = 'fail'
        elif len(current) < minimum:
            status = 'unverified'
        else:
            status = 'pass'
        results.append({'id': r['id'], 'status': status, 'independent_samples': len(current),
                        'failures': failures, 'ignored_old_revision_records': ignored,
                        'criteria_approved': approved, 'errors': errors})
    quotes = []
    normalized_bases = set()
    suppliers = set()
    for q in payload.get('quotes', []):
        errors = []
        for k in ('supplier_id', 'incoterm', 'normalization_basis', 'source'):
            if not q.get(k):
                errors.append('missing ' + k)
        if q.get('supplier_id') in suppliers:
            errors.append('duplicate supplier_id; split quote alternatives into separate comparison groups')
        suppliers.add(q.get('supplier_id'))
        if q.get('spec_revision') != revision or q.get('currency') != payload['currency']:
            errors.append('revision or currency mismatch')
        for k in ('quantity', 'moq', 'unit_price', 'unit_freight', 'unit_duty', 'one_time_tooling', 'one_time_testing', 'lead_days'):
            if not finite(q.get(k)) or q[k] < 0:
                errors.append('invalid number: ' + k)
        if not errors:
            if q['quantity'] != quantity or q['quantity'] < q['moq'] or q['moq'] <= 0:
                errors.append('quantity/MOQ mismatch')
            if any(q[k] != int(q[k]) for k in ('quantity', 'moq', 'lead_days')):
                errors.append('quantity/MOQ/lead_days must be integers')
        if not valid_date(q.get('quoted_at'), as_of):
            errors.append('invalid quoted_at')
        try:
            if date.fromisoformat(q.get('valid_until')) < as_of:
                errors.append('expired quote')
        except (ValueError, TypeError):
            errors.append('missing or invalid valid_until')
        total = None if errors else quantity * (q['unit_price'] + q['unit_freight'] + q['unit_duty']) + q['one_time_tooling'] + q['one_time_testing']
        if not errors:
            normalized_bases.add(q['normalization_basis'])
        quotes.append({'supplier_id': q.get('supplier_id'), 'status': 'invalid' if errors else 'comparable',
                       'batch_cost': total, 'errors': errors, 'input': q})
    if len(normalized_bases) > 1:
        for q in quotes:
            if q['status'] == 'comparable':
                q['status'] = 'invalid'
                q['errors'].append('normalization basis differs across comparison group')
                q['batch_cost'] = None
    gates = {}
    for key in GATES:
        gate = payload.get('manual_gates', {}).get(key, {})
        state = gate.get('status', 'unverified')
        if state not in ('pass', 'fail', 'unverified', 'not_applicable'):
            state = 'unverified'
        verified = (gate.get('source') and gate.get('reviewed_by') and valid_date(gate.get('reviewed_at'), as_of)
                    and gate.get('spec_revision') == revision)
        if state in ('pass', 'not_applicable') and (not verified or (state == 'not_applicable' and not gate.get('reason'))):
            state = 'unverified'
        gates[key] = {'status': state, 'evidence': gate}
    failure = any(r['status'] == 'fail' for r in results) or any(g['status'] == 'fail' for g in gates.values())
    ready = (all(r['status'] == 'pass' for r in results) and
             all(g['status'] in ('pass', 'not_applicable') for g in gates.values()) and
             any(q['status'] == 'comparable' for q in quotes) and not issues)
    return {'schema_version': 1, 'project_id': payload['project_id'], 'spec_revision': revision,
            'as_of': payload['as_of'], 'currency': payload['currency'], 'decision': 'revise' if failure else 'pilot_candidate' if ready else 'hold',
            'requirements': results, 'quotes': quotes, 'manual_gates': gates, 'issues': issues,
            'production_approved': False,
            'limitations': ['Recorded evidence only; no physical testing performed',
                           'Pilot result, inspection and responsible sign-off still required before production']}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--out-dir', required=True, type=Path)
    args = parser.parse_args()
    result = assess(json.loads(args.input.read_text(encoding='utf-8-sig')))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / 'sample_assessment.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    fields = ['id', 'status', 'independent_samples', 'failures', 'ignored_old_revision_records', 'criteria_approved']
    with (args.out_dir / 'requirement_results.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(result['requirements'])
    print(json.dumps({'decision': result['decision'], 'output': str(args.out_dir)}))
    return 0 if result['decision'] == 'pilot_candidate' else 2

if __name__ == '__main__':
    raise SystemExit(main())
