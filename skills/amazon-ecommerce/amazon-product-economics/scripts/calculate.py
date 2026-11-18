"""Deterministic per-ad-order economics. Standard library only; no network."""
from __future__ import annotations
import argparse
import csv
from datetime import date
import json
import math
from pathlib import Path

COSTS = ('procurement', 'packaging', 'inbound_freight', 'inbound_duty', 'fba',
         'referral', 'promotion', 'storage', 'returns', 'other_variable')
UNIT = ('revenue', 'ad_revenue', 'ad_cost', 'retained_profit', 'ad_cvr', 'development_amortization')
INVENTORY = ('quantity', 'moq', 'deposit_rate', 'fixed_tooling', 'fixed_testing',
             'other_fixed', 'launch_ads', 'cash_buffer_rate', 'production_days',
             'shipping_days', 'sell_through_days', 'payout_lag_days')

def calculate_scenario(scenario: dict) -> dict:
    missing, errors, warnings, estimated = [], [], [], []
    def read(section, key):
        path = section + '.' + key
        node = scenario.get(section, {}).get(key)
        if isinstance(node, dict):
            state = node.get('status', 'unknown')
            if state not in ('observed', 'quoted', 'estimated', 'unknown'):
                errors.append(path + ': invalid evidence status')
            value = node.get('value')
            if state == 'unknown':
                missing.append(path)
                return None
            if state == 'estimated' or not node.get('source') or not node.get('as_of'):
                estimated.append(path)
                if state in ('observed', 'quoted'):
                    warnings.append(path + ': missing source/date; treated as estimated')
            if node.get('as_of'):
                try:
                    date.fromisoformat(node['as_of'])
                except (ValueError, TypeError):
                    errors.append(path + ': invalid as_of date')
        else:
            value = node
            if value is not None:
                estimated.append(path)
                warnings.append(path + ': bare value; treated as estimated')
        if value is None:
            missing.append(path)
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(path + ': expected finite number')
            return None
        if value < 0:
            errors.append(path + ': must be non-negative')
        if key in ('ad_cvr', 'deposit_rate', 'cash_buffer_rate') and value > 1:
            errors.append(path + ': ratio must be between 0 and 1')
        if section == 'inventory' and key in ('quantity', 'moq', 'production_days', 'shipping_days', 'sell_through_days', 'payout_lag_days'):
            if value != int(value):
                errors.append(path + ': expected integer')
        if key in ('revenue', 'ad_revenue', 'quantity', 'moq') and value <= 0:
            errors.append(path + ': must be positive')
        return value
    u = {k: read('unit', k) for k in UNIT}
    c = {k: read('costs', k) for k in COSTS}
    inv = {k: read('inventory', k) for k in INVENTORY}
    result = {'name': scenario.get('name', ''), 'status': 'incomplete' if missing else 'invalid' if errors else 'estimated' if estimated else 'sourced',
              'missing': missing, 'errors': errors, 'warnings': warnings, 'estimated_inputs': estimated,
              'inputs': scenario, 'metrics': None, 'decision': 'hold'}
    if missing or errors:
        return result
    pre = u['revenue'] - sum(c.values())
    raw_cpa = pre - u['development_amortization'] - u['retained_profit']
    quantity = inv['quantity']
    goods = quantity * (c['procurement'] + c['packaging'])
    inbound = quantity * (c['inbound_freight'] + c['inbound_duty'])
    fixed = inv['fixed_tooling'] + inv['fixed_testing'] + inv['other_fixed']
    subtotal = goods + inbound + fixed + inv['launch_ads']
    buffer = subtotal * inv['cash_buffer_rate']
    production = inv['production_days']
    arrival = production + inv['shipping_days']
    result['metrics'] = {
        'pre_ad_contribution': pre,
        'pre_ad_margin': pre / u['revenue'],
        'post_ad_contribution': pre - u['ad_cost'],
        'post_ad_after_development': pre - u['ad_cost'] - u['development_amortization'],
        'break_even_acos': pre / u['ad_revenue'],
        'break_even_acos_after_development': (pre - u['development_amortization']) / u['ad_revenue'],
        'target_cpa_raw': raw_cpa,
        'target_cpa': max(0, raw_cpa),
        'allowed_cpc': max(0, raw_cpa) * u['ad_cvr'],
        'quantity_meets_moq': quantity >= inv['moq'],
        'cash_exposure_upper_bound': subtotal + buffer,
        'cash_schedule': [
            {'day': 0, 'purpose': 'goods_deposit', 'amount': goods * inv['deposit_rate']},
            {'day': 0, 'purpose': 'fixed_investment', 'amount': fixed},
            {'day': 0, 'purpose': 'cash_buffer_reserve', 'amount': buffer},
            {'day': production, 'purpose': 'balance_and_inbound', 'amount': goods * (1 - inv['deposit_rate']) + inbound},
            {'day': arrival, 'purpose': 'launch_ads_reserve', 'amount': inv['launch_ads']},
        ],
        'earliest_payout_day_assumed': arrival + inv['payout_lag_days'],
        'batch_sell_through_payout_day_assumed': arrival + inv['sell_through_days'] + inv['payout_lag_days'],
    }
    if quantity < inv['moq']:
        warnings.append('quantity below MOQ; quoted unit cost may not apply')
    if u['ad_revenue'] != u['revenue']:
        warnings.append('ad_revenue differs from transaction revenue; disclose denominator basis')
    result['decision'] = 'financially_feasible_under_assumptions' if pre > 0 and raw_cpa >= 0 and quantity >= inv['moq'] else 'revise'
    return result

def calculate(payload: dict) -> dict:
    for field in ('project_id', 'marketplace', 'currency', 'as_of'):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            raise ValueError('Missing text field: ' + field)
    date.fromisoformat(payload['as_of'])
    scenarios = payload.get('scenarios')
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError('scenarios must be a non-empty list')
    names = [s.get('name') for s in scenarios]
    if any(not isinstance(n, str) or not n.strip() for n in names) or len(set(names)) != len(names):
        raise ValueError('Scenario names must be non-empty and unique')
    return {'schema_version': 1, **{k: payload[k] for k in ('project_id', 'marketplace', 'currency', 'as_of')},
            'basis': 'per_ad_attributed_order_single_currency',
            'limitations': ['No live fee lookup or currency conversion', 'Contribution profit, not accounting net profit',
                           'Cash exposure is a conservative batch reserve, not a daily cash-flow peak',
                           'Financial feasibility does not approve product, IP, compliance or supplier quality'],
            'scenarios': [calculate_scenario(s) for s in scenarios]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--out-dir', required=True, type=Path)
    args = parser.parse_args()
    result = calculate(json.loads(args.input.read_text(encoding='utf-8-sig')))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / 'economics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    fields = ['name', 'status', 'decision', 'pre_ad_contribution', 'post_ad_contribution', 'post_ad_after_development',
              'break_even_acos', 'target_cpa', 'allowed_cpc', 'cash_exposure_upper_bound', 'quantity_meets_moq']
    with (args.out_dir / 'economics.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for s in result['scenarios']:
            writer.writerow({k: s.get(k, (s['metrics'] or {}).get(k)) for k in fields})
    print(json.dumps({'output': str(args.out_dir), 'scenarios': len(result['scenarios'])}))
    return 2 if any(s['status'] in ('incomplete', 'invalid') for s in result['scenarios']) else 0

if __name__ == '__main__':
    raise SystemExit(main())
