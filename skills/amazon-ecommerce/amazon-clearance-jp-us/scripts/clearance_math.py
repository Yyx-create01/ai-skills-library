"""Deterministic verification helpers; no network, Excel authoring, or store writes."""
import argparse
import calendar
from datetime import date, timedelta
import json
import math
from pathlib import Path
import sys
import unittest


def number(value, name, minimum=0, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name}: finite numeric input required')
    if value < minimum or maximum is not None and value > maximum:
        raise ValueError(f'{name}: outside permitted range')
    return float(value)


def positive(value, name):
    x=number(value,name)
    if x == 0:raise ValueError(f'{name}: must be positive')
    return x


def volume_in(value, source, target):
    # All values represent packaged per-unit volume, never whole-stock volume.
    m3={'m3':1,'dm3':0.001,'cm3':0.000001,'ft3':0.028316846592,'in3':0.000016387064}
    if source not in m3 or target not in m3:raise ValueError('Unknown volume unit')
    return number(value,'volume')*m3[source]/m3[target]


def jp_disposal_fee_2025(weight_g, small_standard):
    """User-supplied historical card: verify applicability before reusing."""
    w=positive(weight_g,'weight_g')
    if not isinstance(small_standard,bool):raise ValueError('Official size group must be explicit')
    if small_standard:
        for cap,fee in [(200,60),(500,90),(1000,130)]:
            if w<=cap:return float(fee)
        return 200+(w-1000)*85/1000
    for cap,fee in [(500,170),(1000,220),(2000,310),(5000,520)]:
        if w<=cap:return float(fee)
    return 870+(w-5000)*100/1000


def us_liquidation_processing_fee(weight_lb, standard, *, excess_rule=None):
    """User-supplied US card, recorded 2026-11-20; not an eligibility check.

    Above the base tiers explicitly choose proportional estimate or a verified
    whole-pound rule. The source does not establish excess-weight rounding.
    """
    w=positive(weight_lb,'weight_lb')
    if not isinstance(standard,bool):raise ValueError('Explicit US size group required')
    if excess_rule not in [None,'proportional_estimate','ceil_lb_verified']:
        raise ValueError('Unknown excess weight rule')
    tiers=[(.5,.25),(1,.30),(2,.35)] if standard else [(1,.60),(2,.70),(4,.90),(10,1.45)]
    for cap,fee in tiers:
        if w<=cap:return fee
    if excess_rule is None:raise ValueError('Excess-weight rounding is unverified; specify an estimate or verified rule')
    excess=w-(2 if standard else 10)
    if excess_rule=='ceil_lb_verified':excess=math.ceil(excess)
    return (.40 if standard else 1.90)+.20*excess


def jp_liquidation_processing_fee(standard):
    """User-provided Japan paid-order card: 50/160 JPY, not disposal fees."""
    if not isinstance(standard,bool):raise ValueError('Explicit JP size group required')
    return 50. if standard else 160.


def liquidation_scenarios(*, market, qty, purchase_cny, freight_local,
                          fx_to_cny, value_basis_local, processing_fee_local,
                          eligibility, eligibility_source, value_basis_source,
                          fee_source, other_cost_local, other_cost_note):
    """Full-lot immediate-acceptance scenarios, not a quote or cash forecast."""
    if market not in ['JP','US']:raise ValueError('Liquidation market must be JP or US')
    currency='JPY' if market=='JP' else 'USD'
    commission_rate=.11 if market=='JP' else .15
    if eligibility not in ['confirmed','unknown','ineligible']:raise ValueError('Invalid eligibility state')
    for label,value in [('eligibility_source',eligibility_source),('value_basis_source',value_basis_source),
                        ('fee_source',fee_source),('other_cost_note',other_cost_note)]:
        if not isinstance(value,str) or not value.strip():raise ValueError(f'{label} required')
    q=number(qty,'qty');p=number(purchase_cny,'purchase_cny');f=number(freight_local,'freight_local')
    fx=positive(fx_to_cny,'fx_to_cny');a=number(value_basis_local,'value_basis_local')
    proc=number(processing_fee_local,'processing_fee_local');other=number(other_cost_local,'other_cost_local')
    if eligibility=='ineligible':
        return dict(available=False,eligibility=eligibility,recovery_cases=[],reason='Not eligible for this route')
    cases=[];landed=q*(p+f*fx)
    for rate in [.05,.075,.10]:
        gross=q*a*rate;commission=gross*commission_rate;processing=q*proc
        net=gross-commission-processing;future=net-other
        case=dict(recovery_rate=rate,gross_recovery_local=gross,commission_local=commission,
                  processing_local=processing,net_recovery_local=net,other_cost_local=other,
                  future_net_local=future,future_net_cny=future*fx,
                  purchase_cny=q*p,freight_cny=q*f*fx,loss_cny=landed-future*fx)
        # Explicit currency aliases make exports unambiguous; never mix USD/JPY.
        case.update({k[:-6]+'_'+currency.lower():v for k,v in case.items() if k.endswith('_local')})
        cases.append(case)
    return dict(available=True,market=market,currency=currency,commission_rate=commission_rate,
                eligibility=eligibility,comparable=eligibility=='confirmed',
                recovery_cases=cases,loss_low_cny=min(c['loss_cny'] for c in cases),
                loss_high_cny=max(c['loss_cny'] for c in cases),
                future_net_low_cny=min(c['future_net_cny'] for c in cases),
                future_net_high_cny=max(c['future_net_cny'] for c in cases),
                value_basis_source=value_basis_source,eligibility_source=eligibility_source,
                fee_source=fee_source,other_cost_note=other_cost_note,
                warning='Assumes full-lot acceptance; 5% is not a guaranteed floor. Model cancellation/unaccepted stock separately; no receipt date predicted')


def us_liquidation_scenarios(*, market, qty, purchase_cny, freight_usd,
                             fx_to_cny, value_basis_usd, processing_fee_usd,
                             eligibility, eligibility_source, value_basis_source,
                             fee_source, other_cost_usd, other_cost_note):
    if market!='US':raise ValueError('USD wrapper is US-only; use Japan helper for JPY')
    return liquidation_scenarios(market=market,qty=qty,purchase_cny=purchase_cny,
        freight_local=freight_usd,fx_to_cny=fx_to_cny,value_basis_local=value_basis_usd,
        processing_fee_local=processing_fee_usd,eligibility=eligibility,
        eligibility_source=eligibility_source,value_basis_source=value_basis_source,
        fee_source=fee_source,other_cost_local=other_cost_usd,other_cost_note=other_cost_note)


def jp_liquidation_scenarios(*, market, qty, purchase_cny, freight_jpy,
                             fx_to_cny, value_basis_jpy, processing_fee_jpy,
                             eligibility, eligibility_source, value_basis_source,
                             fee_source, other_cost_jpy, other_cost_note):
    if market!='JP':raise ValueError('JPY wrapper is Japan-only; use US helper for USD')
    return liquidation_scenarios(market=market,qty=qty,purchase_cny=purchase_cny,
        freight_local=freight_jpy,fx_to_cny=fx_to_cny,value_basis_local=value_basis_jpy,
        processing_fee_local=processing_fee_jpy,eligibility=eligibility,
        eligibility_source=eligibility_source,value_basis_source=value_basis_source,
        fee_source=fee_source,other_cost_local=other_cost_jpy,other_cost_note=other_cost_note)


def ad_budget_for_target(qty, days, baseline_daily, baseline_ad_daily,
                         spend, clicks, direct_orders, units_per_order,
                         cpc_factor=1, cvr_factor=1, incrementality=1):
    """Base plus additional-direct-acquisition budget, not a sales guarantee."""
    q=number(qty,'qty');t=positive(days,'days');base=number(baseline_daily,'baseline_daily')
    basead=number(baseline_ad_daily,'baseline_ad_daily')
    cf=positive(cpc_factor,'cpc_factor');vf=positive(cvr_factor,'cvr_factor')
    inc=positive(incrementality,'incrementality')
    if inc>1:raise ValueError('incrementality must be at most 1')
    target=max(base,q/t);held=min(t,math.ceil(q/target-1e-12)) if target else 0
    gap=max(0,q-base*t);kept=basead*held
    if gap==0:
        return dict(available=True,target_daily=target,gap_units=0,base_ad=kept,extra_ad=0,total_ad=kept)
    if any(x is None for x in [spend,clicks,direct_orders,units_per_order]):
        return dict(available=False,target_daily=target,gap_units=gap,reason='Missing direct-ad evidence')
    sp=number(spend,'spend');cl=number(clicks,'clicks');orders=number(direct_orders,'direct_orders')
    units=number(units_per_order,'units_per_order')
    if cl==0 or orders==0 or sp==0 or units==0 or orders>cl:
        return dict(available=False,target_daily=target,gap_units=gap,reason='No valid direct-ad conversion sample')
    cv=orders/cl*vf
    if cv>1:raise ValueError('Adjusted conversion rate exceeds 100%')
    extra=gap/units/cv/inc*(sp/cl)*cf
    return dict(available=True,target_daily=target,gap_units=gap,base_ad=kept,
                extra_ad=extra,total_ad=kept+extra,assumed_incrementality=inc)


def validate_age_bands(bands):
    if not bands:raise ValueError('Missing age fee card')
    previous=-1
    for i,b in enumerate(bands):
        lo=number(b['min_days'],'age min')
        hi=b['max_days']
        if lo!=int(lo) or lo!=previous+1:raise ValueError('Age fee card must continuously cover integer days from 0')
        number(b['volume_rate'],'volume_rate');number(b['min_per_unit'],'min_per_unit')
        if hi is None:
            if i!=len(bands)-1:raise ValueError('Open-ended fee band must be last')
        else:
            hi=number(hi,'age max')
            if hi!=int(hi) or hi<lo:raise ValueError('Invalid age fee interval')
            previous=hi
    if bands[-1]['max_days'] is not None:raise ValueError('Missing open-ended final fee band')


def fee_bounds(lo, hi, vol, bands):
    """Intersect every possible fee band, not merely the two interval endpoints."""
    upper=math.inf if hi is None else hi
    applicable=[max(vol*b['volume_rate'],b['min_per_unit']) for b in bands
                if b['min_days']<=upper and (b['max_days'] is None or b['max_days']>=lo)]
    if not applicable:raise ValueError('Age range not covered by fee card')
    return min(applicable),max(applicable)


def validate_cohorts(cohorts, qty):
    ordered=sorted(cohorts,key=lambda c:c['min_days'])
    previous=-1
    for c in ordered:
        lo=number(c['min_days'],'cohort age min');hi=c['max_days']
        number(c['qty'],'cohort quantity')
        if lo!=int(lo) or lo<=previous:raise ValueError('Age cohorts overlap or are not integer-day intervals')
        if hi is not None:
            hi=number(hi,'cohort age max')
            if hi!=int(hi) or hi<lo:raise ValueError('Invalid cohort age range')
        previous=math.inf if hi is None else hi
    if abs(sum(c['qty'] for c in ordered)-qty)>1e-8:raise ValueError('Age cohorts do not reconcile to current inventory')
    return ordered


def fifo_remaining(cohorts, cumulative_sold):
    remaining=[];deduct=number(cumulative_sold,'cumulative sold')
    for c in reversed(cohorts):
        used=min(c['qty'],deduct);deduct-=used
        remaining.append((c,c['qty']-used))
    return list(reversed(remaining))


def holding_cost(qty, daily, volume, cohorts, start, end, snapshot, card):
    q=number(qty,'qty');v=number(volume,'volume');rate=number(daily,'units_per_day')
    if end<start or snapshot>start:raise ValueError('Invalid plan/snapshot dates')
    ordered=validate_cohorts(cohorts,q);validate_age_bands(card['age_bands'])
    ad=card['assessment_day']
    if isinstance(ad,bool) or not isinstance(ad,int) or not 1<=ad<=28:
        raise ValueError('Assessment day must be a valid fixed monthly day, 1..28')
    result=dict(basic=0.,util_low=0.,util_high=0.,age_low=0.,age_high=0.)
    for offset in range((end-start).days+1):
        dt=start+timedelta(days=offset);month=dt.strftime('%Y-%m');mdays=calendar.monthrange(dt.year,dt.month)[1]
        br=number(card['basic_by_month'][month],f'basic rate {month}')
        ur=number(card['util_by_month'][month],f'util rate {month}')
        balances=fifo_remaining(ordered,min(q,rate*offset));stock=max(0,q-rate*offset)
        result['basic']+=stock*v*br/mdays
        delta=(dt-snapshot).days
        eligible_low=eligible_high=0
        for c,remaining in balances:
            lo=c['min_days']+delta;hi=None if c['max_days'] is None else c['max_days']+delta
            if lo>30:eligible_low+=remaining
            if hi is None or hi>30:eligible_high+=remaining
            if dt.day==ad:
                low,high=fee_bounds(lo,hi,v,card['age_bands'])
                result['age_low']+=remaining*low;result['age_high']+=remaining*high
        result['util_low']+=eligible_low*v*ur/mdays
        result['util_high']+=eligible_high*v*ur/mdays
    return result


def calculate_plan(data):
    market=data['market']
    if market not in ['JP','US']:raise ValueError('market must be JP or US')
    start=date.fromisoformat(data['start_date']);end=date.fromisoformat(data['end_date'])
    snap=date.fromisoformat(data['age_snapshot_date']);fx=positive(data['fx_to_cny'],'fx_to_cny')
    if end<start or snap>start:raise ValueError('Invalid plan or snapshot dates')
    terminal=data['terminal_action']
    if terminal not in ['dispose','retain']:raise ValueError('Explicit terminal action required')
    if type(data['include_disposal']) is not bool:raise ValueError('include_disposal must be boolean')
    card=data['rates']
    if card['verified_for_plan'] is not True or not str(card['source']).strip():raise ValueError('Fee card not verified for this plan')
    date.fromisoformat(card['verified_on'])
    rows=[];keys=set()
    for x in data['skus']:
        key=x['sku']
        if key in keys:raise ValueError(f'Duplicate SKU {key}')
        keys.add(key);q=number(x['qty'],'qty');p=number(x['purchase_cny'],'purchase_cny')
        freight=number(x['freight_local'],'freight_local');dis=number(x['disposal_fee_local'],'disposal_fee_local')
        extra=number(x['processing_extra_per_unit_local'],'processing_extra_per_unit_local')
        vol=volume_in(x['volume']['value'],x['volume']['unit'],card['volume_unit'])
        validate_cohorts(x['ages'],q)
        landed=q*(p+freight*fx);warn=[];outcomes=[]
        if x['processing_extra_confirmed'] is not True:warn.append('Processing-period additional fees unconfirmed; configured value is a baseline, not a waiver')
        if x['disposal_quote_confirmed'] is not True:warn.append('Disposal unit quote unconfirmed')
        if data['include_disposal']:
            outcomes.append(dict(name='提前弃置',purchase_cny=q*p,freight_cny=q*freight*fx,
                                 disposal_cny=q*dis*fx,processing_extra_cny=q*extra*fx,
                                 additional_cash_cny=q*(dis+extra)*fx,
                                 loss_low_cny=landed+q*(dis+extra)*fx,loss_high_cny=landed+q*(dis+extra)*fx,
                                 future_net_low_cny=-q*(dis+extra)*fx,future_net_high_cny=-q*(dis+extra)*fx,
                                 sold=0.,remaining=q))
        if 'liquidation' in x:
            l=x['liquidation']
            expected_currency='JPY' if market=='JP' else 'USD'
            if l['market']!=market or l['currency']!=expected_currency:
                raise ValueError('Liquidation market/currency must match plan; do not reuse another marketplace card')
            liquid=liquidation_scenarios(
                market=market,qty=q,purchase_cny=p,freight_local=freight,fx_to_cny=fx,
                value_basis_local=l['value_basis_local'],processing_fee_local=l['processing_fee_per_unit_local'],
                eligibility=l['eligibility'],eligibility_source=l['eligibility_source'],
                value_basis_source=l['value_basis_source'],fee_source=l['fee_source'],
                other_cost_local=l['other_cost_local'],other_cost_note=l['other_cost_note'])
            if liquid['available']:
                outcomes.append(dict(name=('日本' if market=='JP' else '美国')+'FBA批量清货',**liquid))
            else:warn.append('FBA liquidation ineligible: excluded, not modeled as zero-cost clearance')
            if l['eligibility']!='ineligible':warn.append(liquid['warning'])
        names={'提前弃置','美国FBA批量清货','日本FBA批量清货'}
        for s in x['scenarios']:
            if s['name'] in names:raise ValueError('Duplicate or reserved scenario name')
            names.add(s['name']);daily=number(s['units_per_day'],'units_per_day')
            price=number(s['price_local'],'price_local');commission=number(s['commission_rate'],'commission_rate',maximum=1)
            refund=number(s['refund_rate'],'refund_rate',maximum=1)
            fba=number(s['fba_per_unit_local'],'fba_per_unit_local');other=number(s['other_per_unit_local'],'other_per_unit_local')
            ads=number(s['ad_budget_local'],'ad_budget_local')
            sold=min(q,daily*((end-start).days+1));remaining=max(0,q-sold)
            holding=holding_cost(q,daily,vol,x['ages'],start,end,snap,card)
            revenue=sold*(price*(1-commission-refund)-fba-other)
            disposal=remaining*dis if terminal=='dispose' else 0
            processing=remaining*extra if terminal=='dispose' else 0
            holding_low=holding['basic']+holding['util_low']+holding['age_low']
            holding_high=holding['basic']+holding['util_high']+holding['age_high']
            net_high=(revenue-ads-holding_low-disposal-processing)*fx
            net_low=(revenue-ads-holding_high-disposal-processing)*fx
            complete=terminal=='dispose' or remaining<1e-8
            outcomes.append(dict(name=s['name'],sold=sold,remaining=remaining,
                                 purchase_cny=q*p,freight_cny=q*freight*fx,ad_cny=ads*fx,
                                 basic_cny=holding['basic']*fx,util_low_cny=holding['util_low']*fx,
                                 util_high_cny=holding['util_high']*fx,age_low_cny=holding['age_low']*fx,
                                 age_high_cny=holding['age_high']*fx,disposal_cny=disposal*fx,
                                 processing_extra_cny=processing*fx,sales_net_recovery_cny=revenue*fx,
                                 future_net_low_cny=net_low,future_net_high_cny=net_high,
                                 loss_low_cny=landed-net_high if complete else None,
                                 loss_high_cny=landed-net_low if complete else None,
                                 recognized_period_loss_high_cny=sold*(p+freight*fx)-net_low,
                                 remaining_cost_asset_cny=0. if terminal=='dispose' else remaining*(p+freight*fx)))
        candidates=[s for s in outcomes if s.get('comparable',True)]
        closed=all(s['loss_high_cny'] is not None for s in candidates)
        best=min(candidates,key=lambda s:s['loss_high_cny']) if closed and candidates else None
        rows.append(dict(sku=key,name=x['name'],warnings=warn,scenarios=outcomes,
                         lowest_modeled_loss_candidate=best['name'] if best else None,
                         candidate_loss_high_cny=best['loss_high_cny'] if best else None,
                         recommendation_status='Conditional comparison of supplied scenarios only; validate evidence and unmodeled alternatives'))
    closed=all(r['candidate_loss_high_cny'] is not None for r in rows)
    return dict(market=market,start_date=str(start),end_date=str(end),rows=rows,
                conditional_total_loss_cny=sum(r['candidate_loss_high_cny'] for r in rows) if closed else None,
                warning='Mathematical candidate is not an execution instruction or proof that increased advertising achieves the assumed sales')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path);parser.add_argument('--output',type=Path)
    parser.add_argument('--self-test',action='store_true');args=parser.parse_args()
    if args.self_test:
        tests=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_clearance_math.py')
        sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful() else 1)
    if args.input is None:parser.error('--input is required unless --self-test is used')
    result=calculate_plan(json.loads(args.input.read_text(encoding='utf-8')))
    output=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
    if args.output:
        if args.output.resolve()==args.input.resolve():parser.error('Output cannot overwrite input')
        if args.output.exists():parser.error('Output exists; use a new path')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(output,encoding='utf-8')
        print(str(args.output.resolve()))
    else:print(output)


if __name__=='__main__':main()
