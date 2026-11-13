"""Unified policy: budget control is separate from evidence of effectiveness."""
from __future__ import annotations

import math
import re

VERSION = '2026-11-13-unified'


def positive(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} must be a finite positive number')
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{name} must be a finite positive number') from None
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f'{name} must be a finite positive number')
    return result


def validate_policy(policy):
    if not isinstance(policy, dict):
        raise ValueError('decision_policy must be an object')
    allowed = {'currency', 'target_cpa', 'average_order_value', 'warning_multiplier',
               'stop_multiplier', 'warning_spend', 'stop_spend', 'attribution_mature',
               'baseline_reliable', 'zero_order_probability', 'minimum_orders_for_efficiency',
               'per_term', 'scope', 'test_episode'}
    unknown = set(policy)-allowed
    if unknown: raise ValueError(f'Unknown policy fields: {sorted(unknown)}')
    for key in ['target_cpa','average_order_value','warning_multiplier','stop_multiplier',
                'warning_spend','stop_spend','zero_order_probability','minimum_orders_for_efficiency']:
        if key in policy: positive(policy[key], key)
    if policy.get('zero_order_probability', .1) >= 1:
        raise ValueError('zero_order_probability must be below 1')
    if 'minimum_orders_for_efficiency' in policy and float(policy['minimum_orders_for_efficiency']) % 1:
        raise ValueError('minimum_orders_for_efficiency must be an integer')
    for key in ['attribution_mature','baseline_reliable']:
        if key in policy and type(policy[key]) is not bool:
            raise ValueError(f'{key} must be true or false')
    if not isinstance(policy.get('per_term', {}), dict):
        raise ValueError('per_term must be an object keyed by full search term')
    for term, entry in policy.get('per_term', {}).items():
        if not isinstance(entry, dict): raise ValueError(f'Invalid per_term entry: {term}')
        unknown = set(entry)-{'warning_spend','stop_spend','cumulative_spend','cumulative_orders','episode'}
        if unknown: raise ValueError(f'Unknown per_term fields: {sorted(unknown)}')
        for key in ['warning_spend','stop_spend']:
            if key in entry: positive(entry[key], key)
        for key in ['cumulative_spend','cumulative_orders']:
            if key in entry:
                v=entry[key]
                if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0:
                    raise ValueError(f'{key} must be a finite non-negative number')
        if ('cumulative_spend' in entry) != ('cumulative_orders' in entry):
            raise ValueError('Provide cumulative_spend and cumulative_orders together')
        if 'cumulative_spend' in entry and not entry.get('episode'):
            raise ValueError('Cumulative exposure requires an explicit episode identifier')
    return policy


def budget(meta, term):
    p = validate_policy(meta.get('decision_policy') or {})
    target = p.get('target_cpa')
    source = 'explicit_target_cpa' if target is not None else None
    if target is None and p.get('average_order_value') is not None and meta.get('target_acos') is not None:
        target = positive(p['average_order_value'], 'average_order_value') * positive(meta['target_acos'], 'target_acos')
        source = 'declared_average_order_value_x_target_acos'
    if target is not None: target = positive(target,'target_cpa')
    warning = p.get('warning_spend', target * p.get('warning_multiplier',1) if target is not None else None)
    stop = p.get('stop_spend', target * p.get('stop_multiplier',2) if target is not None else None)
    override = p.get('per_term',{}).get(term,{})
    warning,stop = override.get('warning_spend',warning),override.get('stop_spend',stop)
    if warning is not None: warning=positive(warning,'warning_spend')
    if stop is not None: stop=positive(stop,'stop_spend')
    if warning is not None and stop is not None and stop < warning:
        raise ValueError('stop_spend cannot be below warning_spend')
    currency=p.get('currency')
    if (warning is not None or stop is not None) and (not isinstance(currency,str) or not currency.strip()):
        raise ValueError('A currency is required for economic thresholds')
    return p, override, {'target_cpa':target, 'warning_spend':warning, 'stop_spend':stop,
                         'currency':currency, 'source':source or ('explicit_budget' if warning or stop else 'missing'),
                         'scope':p.get('scope','ASIN/search-term aggregate; resolve campaign/group/target IDs before execution'),
                         'test_episode':override.get('episode',p.get('test_episode'))}


def classification(term, root, classifications):
    """Identity tags never imply relevance; full-term evidence overrides tags."""
    override = (classifications.get('term_overrides') or {}).get(term.get('search_term'))
    if override:
        return dict(override, source='term_override')
    entry = (classifications.get('roots') or {}).get(term.get('root_id'))
    if entry:
        return dict(entry, source='root')
    tag = term.get('hard_tag') or (root or {}).get('hard_tag')
    if tag:
        return dict(category=tag, relevance='medium', needs_listing_check=True,
                    source='hard_tag', note='Identity only; relevance is unverified')
    raise ValueError(f'No classification for {term.get("search_term")}')


def decide(term, root, cls, meta, basis):
    total = (term.get('metrics') or {}).get('total') or {}
    clicks,spend = float(total.get('clicks') or 0),float(total.get('spend') or 0)
    orders = total.get('orders')
    has_orders = bool(meta.get('has_orders_data',True)) and orders is not None
    orders = float(orders) if has_orders else None
    p,override,limits = budget(meta,term.get('search_term'))
    exposure = override.get('cumulative_spend',spend)
    exposure_orders = override.get('cumulative_orders',orders)
    if exposure < spend or (orders is not None and exposure_orders is not None and exposure_orders < orders):
        raise ValueError('Cumulative episode metrics cannot be below included report metrics')
    mature = p.get('attribution_mature') is True
    category,relevance = cls['category'],cls['relevance']
    flag = 'mature' if mature else 'unconfirmed_or_immature'
    evidence = cls.get('evidence')
    evidence_ok = cls.get('confirmed_mismatch') is True and cls.get('source')=='term_override' and isinstance(evidence,str) and bool(evidence.strip())
    needs_check = bool(cls.get('needs_listing_check')) or category=='asin_term'
    confidence = 'low'
    warning = limits['warning_spend']
    stop = limits['stop_spend']
    budget_state = 'unconfigured' if warning is None and stop is None else 'within_budget'
    # Missing order data is not zero orders. An independent total-spend cap can
    # be supplied in another workflow; the no-order cap must not be fabricated.
    if has_orders and exposure_orders == 0:
        if stop is not None and exposure >= stop: budget_state='stop'
        elif warning is not None and exposure >= warning: budget_state='warning'

    baseline_cvr = (meta.get('baseline') or {}).get('cvr')
    zero_p = None
    if mature and has_orders and orders == 0 and p.get('baseline_reliable') is True and baseline_cvr is not None and 0<float(baseline_cvr)<1:
        zero_p = math.exp(clicks*math.log1p(-float(baseline_cvr)))
    sample_state = 'insufficient_or_unverified'
    min_orders = p.get('minimum_orders_for_efficiency',3)
    if mature and has_orders and orders >= min_orders:
        sample_state='own_term_efficiency_reviewable'  # a review gate, not proof
        confidence='medium'
    elif zero_p is not None and zero_p <= p.get('zero_order_probability',.1):
        sample_state='zero_order_diagnostic_flag'  # not a posterior failure probability
        confidence='medium'

    if evidence_ok and not cls.get('needs_listing_check'):
        decision,reason='negative_candidate','逐词证据确认规格/兼容性/购买任务不匹配；建议最小范围否定，待核对投放位置'
        confidence='high'
    elif budget_state=='stop':
        decision,reason='pause_test','达到无单测试花费上限，暂停本轮测试；不等于证明搜索词无效'
    elif not has_orders:
        decision,reason='manual_review','缺订单字段，不能将缺失当零单或套用无单止损；补数据后复核'
    elif needs_check or category=='irrelevant_term':
        decision,reason='manual_review','需逐词核实商品/语义证据；身份标签或AI推测不足以否定'
    elif budget_state=='warning':
        decision,reason='reduce_bid','达到1个目标CPA预警线，收缩测试并检查归因和页面；未证明无效'
    elif limits['stop_spend'] is None and (orders or 0)==0:
        decision,reason='manual_review','缺目标CPA/测试预算，不能静默套用固定金额或无限续测'
    elif not mature:
        decision,reason='observe','归因成熟状态未确认，保留有上限测试，暂不作效果结论'
    elif sample_state=='zero_order_diagnostic_flag':
        decision,reason='reduce_bid','成熟点击零单偏离可信基准，建议收缩并检查；诊断信号不直接触发否词'
    elif sample_state=='own_term_efficiency_reviewable':
        acos,cvr = total.get('acos'),total.get('cvr')
        target_acos=meta.get('target_acos')
        if acos is not None and target_acos is not None and float(acos)>float(target_acos):
            decision,reason='reduce_bid','词自身有成熟转化但ACoS超目标，渐进控成本并保护已有订单贡献'
        elif (acos is not None and target_acos is not None and cvr is not None
              and baseline_cvr is not None and float(baseline_cvr)>0
              and p.get('baseline_reliable') is True and float(cvr)>=float(baseline_cvr)*1.2
              and category not in {'brand_term','competitor_term'} and relevance=='high'
              and term.get('trend_flag')!='mixed'):
            decision,reason='scale_up','词自身成熟转化、成本达标且高于可信基准；仅建议受限增量实验'
        else:
            decision,reason='hold_test','词自身已有转化，保留并按本次目标继续受限测试'
    else:
        decision,reason='observe','词自身证据不足；词根数据仅作背景，不继承否词或放量结论'
    if not mature: reason+='；归因尚未成熟或未确认，零单为暂定'
    if budget_state=='warning' and decision not in {'reduce_bid','pause_test'}:
        reason+='；已达预警线，收缩测试并复核'
    return dict(term=term.get('search_term'),root=term.get('root_id'),category=category,relevance=relevance,
                classification_source=cls.get('source'),decision=decision,basis=basis,
                confidence=confidence,reason=reason,bucket='brand' if category=='brand_term' else 'competitor' if category=='competitor_term' else None,
                listing_flag=False,negative_match_suggestion=('negative ASIN' if re.fullmatch(r'[A-Za-z0-9]{10}',term.get('search_term') or '') and (term.get('hard_tag')=='asin_term' or category=='asin_term') else 'negative exact') if decision=='negative_candidate' else None,
                trend=term.get('trend_flag'),match_types=list(term.get('match_types') or []),metrics=term.get('metrics') or {},
                budget_state=budget_state,budget=limits,attribution_state=flag,sample_state=sample_state,
                zero_order_probability=zero_p,cumulative_spend=exposure,cumulative_orders=exposure_orders,
                classification_evidence=evidence if evidence_ok else None,
                core_protected=category in {'core_category_term','brand_term'} and relevance=='high' and not evidence_ok)


def phrase_candidates(workbook, classifications, records):
    """Explicit full-scope review is required; member count is never proof."""
    reviews=classifications.get('phrase_reviews') or {}
    result=[]
    for root in workbook.get('roots') or []:
        root_id=root.get('root_id'); review=reviews.get(root_id,{})
        members=[r for r in records if r['root']==root_id]
        if (review.get('scope_checked') is not True or not isinstance(review.get('evidence'),str)
            or not review['evidence'].strip() or not members
            or any(r['decision']!='negative_candidate' or r.get('negative_match_suggestion')=='negative ASIN' for r in members)):
            continue
        metrics=(root.get('metrics') or {}).get('total') or {}
        result.append(dict(root=root_id,match_type='negative phrase',reason='完整命中范围已人工复核：'+review['evidence'],
                           term_count=len(members),spend=float(metrics.get('spend') or 0),clicks=int(metrics.get('clicks') or 0)))
    return sorted(result,key=lambda x:-x['spend'])
