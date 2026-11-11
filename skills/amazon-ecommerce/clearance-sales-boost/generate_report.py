#!/usr/bin/env python3
"""
Step 5: Generate self-contained HTML liquidation report.
Follows the mega-section pattern established by the NKO generate_report.py.
"""

import json
import os
import sys
import io
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    PRODUCT, DATA_DATE_RANGE, DATA_PERIOD_DAYS,
    CHANNELS, AGE_TIERS, MARGIN_TIERS, ACTION_TIERS, DECISION_WEIGHTS,
    get_output_dir, get_reports_dir,
)


def load_json(filename):
    path = os.path.join(get_output_dir(), filename)
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def format_number(n):
    try:
        n = float(n)
        if abs(n) >= 1000:
            return f"{n:,.0f}"
        return f"{n:.2f}"
    except (ValueError, TypeError):
        return str(n)


def format_currency(n):
    try:
        n = float(n)
        return f"¥{n:,.0f}"
    except (ValueError, TypeError):
        return str(n)


def format_pct(n):
    try:
        return f"{float(n)*100:.1f}%"
    except (ValueError, TypeError):
        return "-"


def escape_html(text):
    if not text:
        return ''
    return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def badge(label, cls):
    return f'<span class="badge badge-{cls}">{escape_html(label)}</span>'


def channel_name(key):
    """Get display name for channel key."""
    name_map = {
        'coupon_discount': 'Coupon+降价',
        'outlet_deal': 'Outlet Deal',
        'lightning_deal': 'Deal秒杀',
        'removal_order_dispose': '移除销毁',
        'removal_order_return': '移除退回',
        'fba_liquidation': 'FBA清货计划',
        'do_nothing': '原价卖（基线）',
    }
    return name_map.get(key, key)


def channel_icon(key):
    icon_map = {
        'coupon_discount': '🏷️',
        'outlet_deal': '📦',
        'lightning_deal': '⚡',
        'removal_order_dispose': '🗑️',
        'removal_order_return': '📤',
        'fba_liquidation': '🏭',
        'do_nothing': '⏳',
    }
    return icon_map.get(key, '📋')


# ============================================================
# Section Builders
# ============================================================

def build_header():
    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H:%M')

    brand = PRODUCT.get('brand', '') or '未设置品牌'
    product = PRODUCT.get('name_cn', '') or PRODUCT.get('name', '') or '未设置产品'

    return f"""
    <div class="header">
        <h1>📊 {escape_html(brand)} — 清货动销分析报告</h1>
        <p style="margin-top:4px;opacity:0.85;">{escape_html(product)}</p>
        <div class="meta">
            <span>📅 生成日期：{date_str} {time_str}</span>
            <span>📆 数据周期：{DATA_DATE_RANGE or '(手动输入)'}</span>
            <span>📋 产品数：待填充</span>
        </div>
    </div>"""


def build_nav():
    return """
    <div class="nav-bar">
        <a href="#sec-overview">📊 概览</a>
        <a href="#sec-channels">💰 通道对比</a>
        <a href="#sec-action-plan">🎯 行动方案</a>
        <a href="#sec-products">📦 产品详情</a>
        <a href="#sec-export">📋 导出</a>
    </div>"""


def build_overview_section(data):
    """Section 1: Executive Summary with KPI cards."""
    if not data:
        return '<div class="section"><h2>📊 概览</h2><p class="empty-state">无数据</p></div>'

    ranked = load_json('ranked_recommendations.json')
    summary = ranked.get('summary', {}) if ranked else {}

    total_products = summary.get('total_products', len(data))
    total_value = summary.get('total_inventory_value_at_risk', 0)
    total_ltsf = summary.get('total_est_ltsf', 0)
    recommended_recovery = summary.get('total_recommended_recovery', 0)
    best_case = summary.get('best_case_recovery', 0)
    worst_case = summary.get('worst_case_recovery', 0)

    # Count urgency distribution
    urgency_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for rec in data:
        u = rec.get('urgency_level', 'LOW')
        urgency_counts[u] = urgency_counts.get(u, 0) + 1

    kpi_html = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-value">{total_products}</div>
            <div class="kpi-label">分析产品数</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(total_value)}</div>
            <div class="kpi-label">库存风险总值</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(total_ltsf)}</div>
            <div class="kpi-label">预计LTSF暴露</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(recommended_recovery)}</div>
            <div class="kpi-label">推荐方案回收额</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(best_case)}</div>
            <div class="kpi-label">最优回收</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(worst_case)}</div>
            <div class="kpi-label">最差回收</div>
        </div>
    </div>

    <div class="urgency-bar">
        <div class="urgency-seg" style="flex:{urgency_counts.get('CRITICAL',0)};background:#ef4444;" title="危急">{urgency_counts.get('CRITICAL',0)}</div>
        <div class="urgency-seg" style="flex:{urgency_counts.get('HIGH',0)};background:#f97316;" title="高优先">{urgency_counts.get('HIGH',0)}</div>
        <div class="urgency-seg" style="flex:{urgency_counts.get('MEDIUM',0)};background:#f59e0b;" title="中等">{urgency_counts.get('MEDIUM',0)}</div>
        <div class="urgency-seg" style="flex:{urgency_counts.get('LOW',0)};background:#22c55e;" title="低优先">{urgency_counts.get('LOW',0)}</div>
    </div>
    <div class="urgency-legend">
        <span><span class="dot" style="background:#ef4444;"></span> 🔴 危急: {urgency_counts.get('CRITICAL',0)}</span>
        <span><span class="dot" style="background:#f97316;"></span> 🟠 高优先: {urgency_counts.get('HIGH',0)}</span>
        <span><span class="dot" style="background:#f59e0b;"></span> 🟡 中等: {urgency_counts.get('MEDIUM',0)}</span>
        <span><span class="dot" style="background:#22c55e;"></span> 🟢 低优先: {urgency_counts.get('LOW',0)}</span>
    </div>
    """

    return f"""
    <div class="mega-section" id="sec-overview">
        <div class="mega-section-header"><span class="mega-num">1</span> 分析概览</div>
        <div class="mega-section-body">
            {kpi_html}
            <p style="margin-top:16px;color:#6c757d;font-size:13px;">
                💡 阈值配置：止损LTSF预警窗口 {PRODUCT.get('ltsf_risk_days', 30)}天 |
                权重 — 回收{int(DECISION_WEIGHTS['recovery_weight']*100)}% 速度{int(DECISION_WEIGHTS['speed_weight']*100)}% ROI{int(DECISION_WEIGHTS['roi_weight']*100)}% 确定性{int(DECISION_WEIGHTS['certainty_weight']*100)}%
            </p>
        </div>
    </div>"""


def build_channel_comparison_section(data):
    """Section 2: Channel comparison matrix across all products."""
    if not data:
        return ''

    # Collect all channel keys that actually appear
    all_channel_keys = set()
    for rec in data:
        chs = rec.get('channel_analysis', {})
        all_channel_keys.update(chs.keys())

    # Define display order
    display_order = ['coupon_discount', 'outlet_deal', 'deal_sites', 'bundle_bogo',
                     'lightning_deal', 'removal_order_dispose', 'removal_order_return',
                     'fba_liquidation', 'do_nothing']
    ordered_keys = [k for k in display_order if k in all_channel_keys]

    # Build channel summary row
    channel_summary = {}
    for key in ordered_keys:
        total_recovery = 0
        count = 0
        total_roi = 0
        for rec in data:
            ch = rec.get('channel_analysis', {}).get(key)
            if ch and ch.get('eligible', False):
                total_recovery += ch.get('net_recovery', 0)
                total_roi += ch.get('roi', 0)
                count += 1
        channel_summary[key] = {
            'total_recovery': total_recovery,
            'count': count,
            'avg_roi': total_roi / count if count > 0 else 0,
        }

    # Build rows for top products (first 10)
    top_products = sorted(data, key=lambda r: r.get('priority_score', 0), reverse=True)[:10]

    rows = ''
    for rec in top_products:
        asin = rec.get('asin', '')
        name = rec.get('product_name', asin)[:40]
        rows += f'<tr><td class="term-cell">{escape_html(asin)}</td><td>{escape_html(name)}</td>'

        best_key = rec.get('best_channel', '')
        for key in ordered_keys:
            ch = rec.get('channel_analysis', {}).get(key)
            if not ch or not ch.get('eligible', False):
                rows += '<td class="num" style="color:#ccc;">—</td>'
            else:
                roi = ch.get('roi', -1)
                is_best = (key == best_key)
                cls = 'best-cell' if is_best else ''
                color = '#22c55e' if roi > 0 else ('#f59e0b' if roi > -0.5 else '#ef4444')
                rows += f'<td class="num {cls}" style="color:{color};">{format_pct(roi)}</td>'
        rows += '</tr>\n'

    # Summary row
    summary_row = '<tr style="font-weight:700;background:#f8f9fa;"><td colspan="2">📊 全产品汇总回收额</td>'
    for key in ordered_keys:
        cs = channel_summary.get(key, {})
        recovery = cs.get('total_recovery', 0)
        color = '#22c55e' if recovery > 0 else '#ef4444'
        summary_row += f'<td class="num" style="color:{color};">{format_currency(recovery)}</td>'
    summary_row += '</tr>'

    return f"""
    <div class="mega-section" id="sec-channels">
        <div class="mega-section-header"><span class="mega-num">2</span> 通道投入产出对比（前10产品）</div>
        <div class="mega-section-body">
            <div style="overflow-x:auto;">
                <table class="channel-matrix">
                    <thead>
                        <tr>
                            <th>ASIN</th><th>产品名</th>
                            {''.join(f'<th>{channel_icon(k)} {channel_name(k)}</th>' for k in ordered_keys)}
                        </tr>
                    </thead>
                    <tbody>{rows}{summary_row}</tbody>
                </table>
            </div>
            <p style="margin-top:12px;font-size:12px;color:#6c757d;">
                🟢 ROI正值 = 盈利 | 🟡 ROI 0到-50% = 部分亏损 | 🔴 ROI < -50% = 大幅亏损<br>
                <strong>加粗边框</strong> = 该产品的最佳推荐通道
            </p>
        </div>
    </div>"""


def build_action_plan_section(data):
    """Section 3: Tiered action plan."""
    ranked = load_json('ranked_recommendations.json')
    if not ranked:
        return '<div class="section"><h2>🎯 行动方案</h2><p class="empty-state">无数据</p></div>'

    action_plan = ranked.get('action_plan', {})
    summary = ranked.get('summary', {})

    tier_html = ''
    for tier in ['immediate', 'this_week', 'within_30_days', 'monitor']:
        products = action_plan.get(tier, [])
        if not products:
            continue

        tier_info = ACTION_TIERS[tier]
        tier_label = tier_info[1]
        tier_color = tier_info[2]
        tier_timeframe = tier_info[3]
        tier_value = sum(p.get('inventory_value_at_risk', 0) for p in products)

        rows = ''
        for rec in products:
            asin = rec.get('asin', '')
            name = rec.get('product_name', asin)[:50]
            inventory = rec.get('fba_total', 0)
            age_days = rec.get('age_days', 0)
            age_label = rec.get('age_label', '')
            top = rec.get('top_recommendation')
            urgency = rec.get('urgency_label', '')

            if top:
                ch_name = channel_name(top['channel_key'])
                ch_icon = channel_icon(top['channel_key'])
                action_text = f"{ch_icon} {ch_name}"
                recovery_text = format_currency(top['net_recovery'])
                roi_text = format_pct(top['roi'])
                days_text = f"{top['days_to_liquidate']:.0f}天" if top.get('days_to_liquidate', 0) < float('inf') else 'N/A'
            else:
                action_text = "⚠️ 无可选通道"
                recovery_text = "$0.00"
                roi_text = "—"
                days_text = "—"

            rows += f"""
            <tr>
                <td>{escape_html(asin)}</td>
                <td>{escape_html(name)}</td>
                <td class="num">{inventory}</td>
                <td class="num">{age_days}天</td>
                <td>{escape_html(urgency)}</td>
                <td>{action_text}</td>
                <td class="num">{recovery_text}</td>
                <td class="num">{roi_text}</td>
                <td class="num">{days_text}</td>
            </tr>"""

        tier_html += f"""
        <h3 style="color:{tier_color};margin-top:20px;">{'🔴' if tier == 'immediate' else '🟠' if tier == 'this_week' else '🟡' if tier == 'within_30_days' else '🟢'} {tier_label} — {tier_timeframe}（{len(products)}个产品，库存价值 {format_currency(tier_value)}）</h3>
        <table class="action-table">
            <thead>
                <tr><th>ASIN</th><th>产品名</th><th>库存</th><th>库龄</th><th>紧急度</th><th>推荐通道</th><th>预计回收</th><th>ROI</th><th>清货周期</th></tr>
            </thead>
            <tbody>{rows}</tbody>
        </table>"""

    return f"""
    <div class="mega-section" id="sec-action-plan">
        <div class="mega-section-header"><span class="mega-num">3</span> 分级行动方案</div>
        <div class="mega-section-body">{tier_html}</div>
    </div>"""


def build_product_detail_section(data):
    """Section 4: Per-product detail cards."""
    if not data:
        return ''

    cards = ''
    for rec in data:
        asin = rec.get('asin', '')
        name = rec.get('product_name', asin)
        inventory = rec.get('fba_total', 0)
        price = rec.get('current_price', 0)
        landed_cost = rec.get('landed_cost_per_unit', 0)
        daily_vel = rec.get('daily_velocity', 0)
        margin_pct = rec.get('gross_margin_pct', 0)
        age_days = rec.get('age_days', 0)
        age_label = rec.get('age_label', '')
        age_color = rec.get('age_color', '#6c757d')
        urgency = rec.get('urgency_label', '')
        ltsf = rec.get('est_ltsf_amount', 0)
        priority = rec.get('priority_score', 0)
        value_at_risk = rec.get('inventory_value_at_risk', 0)

        # Channel mini-table
        ch_rows = ''
        chs = rec.get('channel_analysis', {})
        ranked_channels = rec.get('ranked_channels', [])
        best_key = rec.get('best_channel', '')

        display_order = ['coupon_discount', 'outlet_deal', 'deal_sites', 'bundle_bogo',
                         'ad_push', 'removal_order_dispose', 'fba_liquidation', 'do_nothing']
        for key in display_order:
            ch = chs.get(key)
            if not ch:
                continue
            is_best = (key == best_key)
            eligible = ch.get('eligible', False)
            roi = ch.get('roi', -10)
            recovery = ch.get('net_recovery', 0)
            days = ch.get('est_days_to_liquidate', 90)
            cname = channel_name(key)
            cicon = channel_icon(key)

            if not eligible:
                note = ch.get('eligibility_note', '不可用')
                ch_rows += f'<tr style="opacity:0.4;"><td>{cicon} {cname}</td><td colspan="4" style="color:#999;">❌ {escape_html(note)}</td></tr>'
            else:
                best_marker = '⭐ ' if is_best else ''
                roi_color = '#22c55e' if roi > 0 else ('#f59e0b' if roi > -0.5 else '#ef4444')
                note = ch.get('eligibility_note', '')
                note_text = f' <span style="font-size:10px;color:#f59e0b;">{escape_html(note)}</span>' if note else ''
                ch_rows += f"""
                <tr>
                    <td>{best_marker}{cicon} {cname}{note_text}</td>
                    <td class="num">{format_currency(recovery)}</td>
                    <td class="num" style="color:{roi_color};">{format_pct(roi)}</td>
                    <td class="num">{days:.0f}天</td>
                    <td class="num">{ch.get('composite_score', 0):.2f}</td>
                </tr>"""

        recommendation_html = ''
        if rec.get('top_recommendation'):
            top = rec['top_recommendation']
            recommendation_html = f"""
            <div class="rec-card" style="border-left:4px solid #22c55e;padding:12px;background:#f5fff7;margin-top:12px;border-radius:4px;">
                <strong>✅ 推荐方案：</strong>{channel_icon(top['channel_key'])} {channel_name(top['channel_key'])}<br>
                预计回收 <strong>{format_currency(top['net_recovery'])}</strong> | ROI {format_pct(top['roi'])} | 约 {top['days_to_liquidate']:.0f} 天完成
            </div>"""

        cards += f"""
        <div class="product-card">
            <div class="product-card-header">
                <div>
                    <strong>{escape_html(asin)}</strong>
                    <span style="margin-left:12px;color:{age_color};">{age_label} ({age_days}天)</span>
                    <span style="margin-left:8px;">{urgency}</span>
                </div>
                <div style="text-align:right;">
                    <span style="font-size:12px;color:#6c757d;">优先级 {priority:.2f}</span>
                </div>
            </div>
            <div class="product-card-body">
                <div class="product-info-grid">
                    <div><strong>产品：</strong>{escape_html(name)}</div>
                    <div><strong>库存：</strong>{inventory} 件</div>
                    <div><strong>售价：</strong>{format_currency(price)}</div>
                    <div><strong>成本：</strong>{format_currency(landed_cost)}/件</div>
                    <div><strong>日销量：</strong>{daily_vel:.1f} 件</div>
                    <div><strong>毛利：</strong>{format_pct(margin_pct)}</div>
                    <div><strong>LTSF：</strong>{format_currency(ltsf)}</div>
                    <div><strong>风险值：</strong>{format_currency(value_at_risk)}</div>
                </div>
                <table class="mini-channel-table">
                    <thead><tr><th>通道</th><th>净回收</th><th>ROI</th><th>周期</th><th>评分</th></tr></thead>
                    <tbody>{ch_rows}</tbody>
                </table>
                {recommendation_html}
            </div>
        </div>"""

    return f"""
    <div class="mega-section" id="sec-products">
        <div class="mega-section-header"><span class="mega-num">4</span> 产品详细分析</div>
        <div class="mega-section-body">{cards}</div>
    </div>"""


def build_export_section(data):
    """Section 5: Export panels with copyable textareas."""
    if not data:
        return ''

    ranked = load_json('ranked_recommendations.json')
    action_plan = ranked.get('action_plan', {}) if ranked else {}

    # Immediate action products
    immediate = action_plan.get('immediate', [])
    this_week = action_plan.get('this_week', [])

    # Coupon recommendations
    coupon_lines = []
    removal_lines = []
    ad_push_lines = []

    for rec in immediate + this_week:
        asin = rec.get('asin', '')
        top = rec.get('top_recommendation')
        if not top:
            continue
        key = top['channel_key']
        ch = rec.get('channel_analysis', {}).get(key, {})

        if key == 'coupon_discount':
            discount = ch.get('discount_pct', 0)
            new_price = ch.get('new_price', rec.get('current_price', 0))
            coupon_lines.append(f"{asin}: 原价${rec.get('current_price', 0):.2f} → 新价${new_price:.2f} ({discount:.0%} off) + ${new_price*0.1:.2f} Coupon")
        elif key in ('removal_order_dispose', 'removal_order_return'):
            removal_lines.append(f"{asin}: {rec.get('product_name', asin)[:40]} — {rec.get('fba_total', 0)}件")
        elif key == 'ad_push':
            budget = ch.get('ad_budget', 0)
            ad_push_lines.append(f"{asin}: 建议广告预算 ${budget:,.2f} | 目标ACoS {ch.get('est_cpc', 0)*ch.get('est_cvr', 0):.0%}")

    export_groups = []
    if coupon_lines:
        export_groups.append(('🏷️ Coupon + 降价设置', '\n'.join(coupon_lines)))
    if removal_lines:
        export_groups.append(('🗑️ 移除订单 SKU 列表', '\n'.join(removal_lines)))
    if ad_push_lines:
        export_groups.append(('📢 广告预算建议', '\n'.join(ad_push_lines)))

    # Full plan summary
    plan_lines = []
    for tier in ['immediate', 'this_week', 'within_30_days', 'monitor']:
        products = action_plan.get(tier, [])
        if products:
            tier_info = ACTION_TIERS[tier]
            plan_lines.append(f"\n{'='*40}")
            plan_lines.append(f"{tier_info[1]} — {tier_info[3]} ({len(products)}个产品)")
            plan_lines.append(f"{'='*40}")
            for p in products:
                top = p.get('top_recommendation')
                if top:
                    plan_lines.append(f"  {p['asin']}: {channel_name(top['channel_key'])} | 回收 {format_currency(top['net_recovery'])} | ROI {format_pct(top['roi'])}")
                else:
                    plan_lines.append(f"  {p['asin']}: ⚠️ 无可选通道")
    export_groups.append(('📋 完整行动方案', '\n'.join(plan_lines)))

    panels = ''
    for title, content in export_groups:
        safe_id = title.replace(' ', '-').replace('🏷️', 'coupon').replace('🗑️', 'removal').replace('📢', 'ads').replace('📋', 'plan')
        panels += f"""
        <div class="export-group">
            <h4>{title}</h4>
            <textarea id="{safe_id}" readonly rows="8">{escape_html(content)}</textarea>
            <button onclick="copyText('{safe_id}')" class="copy-btn">📋 复制</button>
        </div>"""

    return f"""
    <div class="mega-section" id="sec-export">
        <div class="mega-section-header"><span class="mega-num">5</span> 导出面板</div>
        <div class="mega-section-body">
            <div class="export-grid">{panels}</div>
        </div>
    </div>"""


# ============================================================
# CSS Styles
# ============================================================

CSS = """
/* ============================================================
   CLEAN BUSINESS STYLE — Liquidation Report
   ============================================================ */
:root {
    --danger: #dc3545; --danger-bg: #fff5f5;
    --warning: #e6a817; --warning-bg: #fffdf5;
    --info: #17a2b8; --info-bg: #f5fcff;
    --success: #28a745; --success-bg: #f5fff7;
    --dark: #1a2332;
    --gray-100: #f8f9fa; --gray-200: #e9ecef; --gray-300: #dee2e6;
    --gray-600: #6c757d; --gray-800: #343a40;
    --white: #ffffff;
    --radius: 8px; --shadow: 0 1px 3px rgba(0,0,0,0.08);
}

* { margin: 0; padding: 0; box-sizing: border-box; }
html { scroll-behavior: smooth; }

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 14px; line-height: 1.6; color: var(--gray-800); background: #f5f6f8;
}

.container { max-width: 1200px; margin: 0 auto; padding: 20px; }

/* Header */
.header {
    background: linear-gradient(135deg, #1a2332 0%, #2c3e50 100%);
    color: var(--white); padding: 32px 40px; border-radius: var(--radius);
    margin-bottom: 24px; box-shadow: var(--shadow);
}
.header h1 { font-size: 24px; font-weight: 600; margin-bottom: 8px; }
.header .meta { font-size: 13px; color: rgba(255,255,255,0.75); display: flex; gap: 24px; flex-wrap: wrap; margin-top: 12px; }

/* Nav Bar */
.nav-bar {
    position: sticky; top: 0; z-index: 100; background: var(--white);
    border-bottom: 2px solid var(--dark); margin-bottom: 24px;
    display: flex; gap: 0; border-radius: 0 0 var(--radius) var(--radius);
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.nav-bar a {
    display: block; padding: 13px 24px; text-decoration: none;
    color: var(--gray-600); font-size: 13px; font-weight: 600;
    border-bottom: 3px solid transparent; transition: all 0.15s;
}
.nav-bar a:hover { color: var(--dark); border-bottom-color: var(--dark); background: var(--gray-100); }

/* Mega Section */
.mega-section { margin-bottom: 32px; box-shadow: var(--shadow); }
.mega-section-header {
    background: var(--dark); color: #fff; padding: 14px 24px;
    font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 10px;
    border-radius: var(--radius) var(--radius) 0 0;
}
.mega-section-header .mega-num {
    background: rgba(255,255,255,0.18); width: 28px; height: 28px;
    border-radius: 50%; display: flex; align-items: center; justify-content: center;
    font-size: 14px; flex-shrink: 0;
}
.mega-section-body {
    border: 2px solid var(--gray-200); border-top: none;
    border-radius: 0 0 var(--radius) var(--radius); padding: 20px 24px;
    background: var(--white);
}

/* KPI Cards */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 16px; margin-bottom: 16px; }
.kpi-card {
    background: var(--white); border: 1px solid var(--gray-200); border-radius: var(--radius);
    padding: 18px 20px; text-align: center; box-shadow: var(--shadow);
}
.kpi-value { font-size: 22px; font-weight: 700; color: var(--dark); }
.kpi-label { font-size: 12px; color: var(--gray-600); margin-top: 4px; }

/* Urgency Bar */
.urgency-bar { display: flex; height: 24px; border-radius: 4px; overflow: hidden; margin: 12px 0; }
.urgency-seg {}
.urgency-legend { display: flex; gap: 16px; font-size: 12px; color: var(--gray-600); flex-wrap: wrap; }
.urgency-legend .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; }

/* Tables */
table { width: 100%; border-collapse: collapse; font-size: 13px; }
thead th {
    position: sticky; top: 48px; background: #f8f9fa; font-weight: 600;
    color: var(--gray-800); padding: 10px 12px; text-align: left;
    border-bottom: 2px solid var(--gray-300); white-space: nowrap; z-index: 1;
}
tbody td { padding: 8px 12px; border-bottom: 1px solid var(--gray-200); }
tbody tr:hover { background: #e8f0fe; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.term-cell { max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Channel Matrix */
.channel-matrix { font-size: 12px; }
.channel-matrix thead th { font-size: 11px; text-align: center; }
.channel-matrix tbody td { text-align: center; padding: 6px 8px; }
.best-cell { border: 2px solid #22c55e !important; font-weight: 700; background: #f0fff4; }

/* Action Table */
.action-table tbody td { font-size: 13px; }

/* Product Cards */
.product-card { border: 1px solid var(--gray-200); border-radius: var(--radius); margin-bottom: 16px; overflow: hidden; }
.product-card-header {
    background: var(--gray-100); padding: 12px 16px; display: flex;
    justify-content: space-between; align-items: center; border-bottom: 1px solid var(--gray-200);
}
.product-card-body { padding: 16px; }
.product-info-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 8px; margin-bottom: 12px; font-size: 13px;
}
.mini-channel-table { font-size: 12px; margin-top: 8px; }
.mini-channel-table thead th { top: 0; }

/* Export */
.export-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(400px, 1fr)); gap: 16px; }
.export-group { border: 1px solid var(--gray-200); border-radius: var(--radius); padding: 16px; }
.export-group h4 { font-size: 14px; margin-bottom: 8px; color: var(--dark); }
.export-group textarea {
    width: 100%; font-family: monospace; font-size: 12px; border: 1px solid var(--gray-300);
    border-radius: 4px; padding: 8px; resize: vertical; background: var(--gray-100);
}
.copy-btn {
    margin-top: 8px; padding: 6px 16px; background: var(--dark); color: #fff;
    border: none; border-radius: 4px; cursor: pointer; font-size: 12px;
}
.copy-btn:hover { background: #2c3e50; }

/* Badges */
.badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 600; }
.badge-danger { background: var(--danger-bg); color: var(--danger); }
.badge-warning { background: var(--warning-bg); color: var(--warning); }
.badge-success { background: var(--success-bg); color: var(--success); }
.badge-info { background: var(--info-bg); color: var(--info); }

/* Utilities */
.empty-state { color: var(--gray-600); font-style: italic; padding: 20px; text-align: center; }

@media print {
    body { background: #fff; }
    .nav-bar { position: static; }
    .mega-section { break-inside: avoid; }
}
"""

JS = """
<script>
function copyText(id) {
    var el = document.getElementById(id);
    el.select();
    el.setSelectionRange(0, 99999);
    navigator.clipboard.writeText(el.value).then(function() {
        var btn = el.nextElementSibling;
        if (btn) { btn.textContent = '✅ 已复制'; setTimeout(function() { btn.textContent = '📋 复制'; }, 2000); }
    });
}
</script>
"""


# ============================================================
# Main Build
# ============================================================

def build_html():
    """Build the complete HTML report."""
    data = load_json('channel_analysis.json')
    ranked_data = load_json('ranked_recommendations.json')

    if not data:
        print("ERROR: No channel analysis data found.")
        return None

    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H%M')

    brand = PRODUCT.get('brand', '') or '未设置'
    report_title = f'{brand} 清货动销分析报告'

    # Build header with correct product count
    header_html = build_header().replace('待填充', str(len(data)))

    sections = [
        build_overview_section(data),
        build_channel_comparison_section(data),
        build_action_plan_section(data),
        build_product_detail_section(data),
        build_export_section(data),
    ]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{report_title} - {date_str}</title>
<style>{CSS}</style>
</head>
<body>
<div class="container">
{header_html}
{build_nav()}
{''.join(sections)}
</div>
{JS}
</body>
</html>"""

    # Save
    reports_dir = get_reports_dir()
    filename = f'liquidation-report-{date_str}-{time_str}.html'
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"\n✅ Report saved: {filepath}")
    return filepath


if __name__ == '__main__':
    filepath = build_html()
    if filepath:
        # Try to open in browser
        import subprocess
        try:
            subprocess.run(['start', '', filepath], shell=True)
            print(f"🌐 Opening in browser...")
        except Exception:
            pass
