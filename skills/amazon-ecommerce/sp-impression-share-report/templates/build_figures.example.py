# -*- coding: utf-8 -*-
"""《曝光份额报表看非标品》配图出图脚本 —— HTML+SVG → Chromium 渲染 2x PNG。

视觉系统：**Apollo 白底极简**（白色底 + 细线条 + 极浅色块，无渐变/无光斑/无阴影）。
唯一文案源：改这里 + 重跑即可，不要在 PNG 上修。
用法：/usr/bin/python3 build_figures.py
"""
import os
from playwright.sync_api import sync_playwright

OUT = os.path.join("out", "figures")
SCALE = 2
BRAND = "Apollo · 亚马逊广告方法论"
SERIES = "曝光份额报表 · 非标品读法"
W, H = 1200, 800

# ── 极简白底设计令牌 ───────────────────────────────
TOKENS = {
    "accent": "#12A5BE",         # 主色（白底可读的青）
    "accent-deep": "#0B6B7D",    # 主色文字
    "accent-tint": "#E6F6F9",    # 主色极浅底
    "accent-line": "#9FDCE6",    # 主色浅描边
    "ink": "#0B1220",            # 主文字（近黑）
    "muted": "#6B7280",          # 次文字
    "line": "#E6E9EE",           # 极细分隔线
    "red": "#DC2626",
    "green": "#16A34A",
    "amber": "#D97706",
}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff}
.canvas{position:relative;overflow:hidden;background:#fff;color:var(--ink);
  font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
/* 顶部一条极细主色线：系列识别，不加任何光效 */
.canvas:before{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:var(--accent)}
.inner{position:absolute;inset:0;padding:48px 60px 66px;display:flex;flex-direction:column}

/* 徽标行：细线描边的峰形符号 + 系列名 */
.badge{display:flex;align-items:center;gap:9px;font-size:19px;letter-spacing:.06em;
  color:var(--muted);font-weight:500}
.mark{width:19px;height:16px;flex:0 0 auto;display:block}

.foot{position:absolute;left:60px;right:60px;bottom:20px;display:flex;
  justify-content:space-between;align-items:center;font-size:17px;color:var(--muted);
  letter-spacing:.04em;border-top:1px solid var(--line);padding-top:11px}
.foot .r{font-family:"SF Mono",Menlo,Consolas,monospace;font-size:16px;color:var(--accent-deep)}

.kicker{font-size:20px;font-weight:600;color:var(--accent);letter-spacing:.08em;margin-bottom:12px}
h1{font-size:46px;line-height:1.2;font-weight:700;letter-spacing:-.01em;margin-bottom:22px}
h1 .hl{color:var(--accent)}
.viz{flex:1;display:flex;flex-direction:column;justify-content:center;gap:15px;min-height:0}
.caption{margin-top:16px;font-size:20px;color:var(--muted);line-height:1.5}
.caption b{color:var(--ink);font-weight:600}

/* 卡片：白底 + 1px 细描边，无渐变、无阴影 */
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:22px 24px}
.card.tint{border-color:var(--accent-line);background:var(--accent-tint)}
.row{display:flex;gap:20px;align-items:stretch}
.col{flex:1;display:flex;flex-direction:column;gap:8px}
.lbl{font-size:18px;color:var(--muted);letter-spacing:.03em}
.num{font-family:"SF Mono",Menlo,Consolas,monospace;font-weight:700;letter-spacing:-.02em}
.big{font-size:50px;line-height:1.05}
.mid{font-size:34px;line-height:1.05}
.sm{font-size:23px;line-height:1.25}
.xs{font-size:19px;line-height:1.35;color:var(--muted)}

.pill{display:inline-block;padding:5px 13px;border-radius:999px;font-size:17px;
  border:1px solid var(--line);color:var(--muted);background:#fff}
.pill.a{border-color:var(--accent-line);color:var(--accent-deep);background:var(--accent-tint)}
.pill.r{border-color:#F3B6B6;color:#B91C1C;background:#FDECEC}
.pill.g{border-color:#A8DFC0;color:#15803D;background:#E9F7EF}

/* 堆叠条：极浅填充 + 细描边 + 深色字（不用高饱和实心块） */
.stack{display:flex;height:64px;border-radius:10px;overflow:hidden;border:1px solid var(--line)}
.stack > div{display:flex;align-items:center;padding:0 18px;font-size:21px;font-weight:600;
  white-space:nowrap;overflow:hidden}
.seg-a{background:var(--accent-tint);color:var(--accent-deep);border-right:1px solid #fff}
.seg-b{background:#F4F4F5;color:#52525B;border-right:1px solid #fff}
.seg-r{background:#FDECEC;color:#B91C1C;border-right:1px solid #fff}
.seg-g{background:#E9F7EF;color:#15803D;border-right:1px solid #fff}

/* 图例：窄色块不要把字塞进去（会被裁切），改到色块下方 */
.legend{display:flex;gap:26px;flex-wrap:wrap;margin-top:11px}
.legend > span{display:flex;align-items:center;gap:8px;font-size:19px;color:var(--muted)}
.legend b{color:var(--ink);font-family:"SF Mono",Menlo,Consolas,monospace;font-weight:700}
.legend i{width:13px;height:13px;border-radius:3px;flex:0 0 auto;border:1px solid var(--line)}

.formula{display:flex;align-items:center;justify-content:center;gap:15px;
  border-radius:12px;padding:22px 24px;background:#fff;border:1px dashed #C9CFD8}
.formula .f{font-family:"SF Mono",Menlo,Consolas,monospace;font-size:26px;font-weight:700}
.formula .op{font-size:28px;color:var(--muted)}

.flow{display:flex;align-items:stretch;gap:12px}
.node{flex:1;border-radius:12px;padding:18px 12px;text-align:center;
  border:1px solid var(--line);background:#fff}
.node .t{font-size:24px;font-weight:700;margin-bottom:7px}
.node .d{font-size:18px;color:var(--muted);line-height:1.35}
.node.on{border-color:var(--accent-line);background:var(--accent-tint)}
.node.on .t{color:var(--accent-deep)}
.arrow{color:#C7CCD4;font-size:25px;font-weight:700;flex:0 0 auto;align-self:center}
"""

# 峰形细线标记（呼应阿波罗山形，纯线条，不冒充正式 logo）
MARK = ('<svg class="mark" viewBox="0 0 24 20" fill="none">'
        '<path d="M1 19 L9 2 L15 14" stroke="var(--accent)" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M13.5 19 L19 8 L23 19" stroke="var(--ink)" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def page(body, foot_right):
    root = ":root{" + "".join("--%s:%s;" % (k, v) for k, v in TOKENS.items()) + "}"
    foot = ('<div class="foot"><span>' + BRAND + '</span>'
            '<span class="r">' + foot_right + '</span></div>')
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><style>" + root + CSS +
            "</style></head><body><div class=\"canvas\" style=\"width:" + str(W) +
            "px;height:" + str(H) + "px\"><div class=\"inner\">" + body + "</div>" + foot +
            "</div></body></html>")


def fig(kicker, title, viz, caption, idx):
    badge = '<div class="badge">' + MARK + SERIES + '</div>'
    body = (badge + '<div style="margin-top:24px;display:flex;flex-direction:column;flex:1;min-height:0">'
            '<div class="kicker">' + kicker + '</div><h1>' + title +
            '</h1><div class="viz">' + viz + '</div><div class="caption">' + caption + '</div></div>')
    return page(body, "图 " + ("%02d" % idx))


# SVG 通用：细描边柱 + 极浅填充
def svg_bar(x, y, w, h, strong, tint, rx=6):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="1.6"/>'
            % (x, y, w, h, rx, tint, strong))


JOBS = []

# ── 图01 · 曝光池怎么算 ──────────────────────────────
JOBS.append(("图01_曝光池.png", fig(
    "一 · 场景", '1.39 亿的池子，我们只占 <span class="hl">0.62%</span>',
    '<div class="formula"><span class="f">该词的 SP 广告曝光池</span>'
    '<span class="op">=</span><span class="f">我们的曝光</span>'
    '<span class="op">÷</span><span class="f">曝光份额</span></div>'
    '<div><div class="lbl" style="margin-bottom:9px">5,548 个搜索词的池子分布</div>'
    '<div class="stack"><div class="seg-a" style="flex:997">最大的 1/5 词 · 99.7%</div>'
    '<div class="seg-b" style="flex:3"></div></div></div>'
    '<div class="row" style="gap:16px">'
    '<div class="card col" style="padding:16px 20px"><span class="lbl">搜索词</span>'
    '<span class="num mid">5,548 个</span></div>'
    '<div class="card col" style="padding:16px 20px"><span class="lbl">我们的曝光</span>'
    '<span class="num mid">856,562</span></div>'
    '<div class="card tint col" style="padding:16px 20px"><span class="lbl">整体覆盖率</span>'
    '<span class="num mid">0.62%</span></div></div>',
    "池子是<b>广告曝光量，不是搜索量</b> —— 分母按曝光加权，且只算 SP、只算广告位。", 1)))

# ── 图02 · 池子越大份额越低 ───────────────────────────
bars = [("Q1 最小", 77.77, 209), ("Q2", 34.80, 176), ("Q3", 13.76, 137),
        ("Q4", 5.80, 101), ("Q5 最大", 0.59, 10)]
xs = [70, 240, 410, 580, 750]
svg = ['<svg viewBox="0 0 980 348" style="width:100%;height:auto">']
svg.append('<line x1="40" y1="262" x2="960" y2="262" stroke="#D4D8DE" stroke-width="1"/>')
for (lab, val, hh), x in zip(bars, xs):
    y = 262 - hh
    if val > 50:
        strong, tint = "#16A34A", "#E9F7EF"
    elif val > 10:
        strong, tint = "#12A5BE", "#E6F6F9"
    elif val > 3:
        strong, tint = "#D97706", "#FEF6E7"
    else:
        strong, tint = "#DC2626", "#FDECEC"
    svg.append(svg_bar(x, y, 130, hh, strong, tint))
    svg.append('<text x="%d" y="%d" fill="#0B1220" font-size="24" font-weight="700" '
               'text-anchor="middle">%.2f%%</text>' % (x + 65, y - 13, val))
    svg.append('<text x="%d" y="286" fill="#6B7280" font-size="19" text-anchor="middle">%s</text>'
               % (x + 65, lab))
svg.append('<text x="40" y="330" fill="#6B7280" font-size="17">'
           '池子分位（按市场曝光从大到小）　·　纵轴对数刻度</text>')
svg.append('<text x="676" y="60" fill="#DC2626" font-size="18" font-weight="700">'
           'Q1 占全部池子 99.7%</text>')
svg.append('</svg>')
JOBS.append(("图02_池子分位.png", fig(
    "一 · 场景", '池子越大，份额越低',
    "".join(svg),
    "最大的 1/5 词占了 <b>99.7% 的池子</b>，我们在那里的份额只有 0.59%。", 2)))

# ── 图03 · 钱与位置错配 ────────────────────────────
JOBS.append(("图03_钱与位置错配.png", fig(
    "二 · 痛点", '67.2% 的钱，投在 <span class="hl">0.55%</span> 的份额上',
    '<div><div class="lbl" style="margin-bottom:9px">花费去向（合计 $19,858）</div>'
    '<div class="stack"><div class="seg-r" style="flex:672"></div>'
    '<div class="seg-a" style="flex:143"></div>'
    '<div class="seg-b" style="flex:185"></div></div>'
    '<div class="legend">'
    '<span><i class="seg-r"></i>池子大 · 份额低 <b>67.2%</b></span>'
    '<span><i class="seg-a"></i>份额 ≥50% <b>14.3%</b></span>'
    '<span><i class="seg-b"></i>其他 <b>18.5%</b></span></div></div>'
    '<div class="row" style="gap:16px">'
    '<div class="card col" style="padding:16px 20px"><span class="lbl">那 67.2% 的地方</span>'
    '<span class="num mid">份额 0.55%</span><span class="xs">1,323 个词 · 池子占 99.7%</span></div>'
    '<div class="card tint col" style="padding:16px 20px"><span class="lbl">那 14.3% 的地方</span>'
    '<span class="num mid">份额 51–54%</span><span class="xs">1,487 个词 · 销售额占 20.7%</span></div></div>',
    "一边是钱，一边是位置，<b>两者没有对上</b> —— 这是全文最该带走的一组数字。", 3)))

# ── 图05 · 非标品没有统一名字 ────────────────────────
nodes = [("长度", "叫法 A"), ("版型", "叫法 B"), ("材质", "叫法 C"), ("件数", "叫法 D"), ("尺码", "叫法 E")]
nd = "".join('<div class="node" style="padding:15px 8px">'
             '<div class="t" style="font-size:23px">%s</div>'
             '<div class="d" style="font-size:17px">%s<br>→ 独立池子</div></div>' % (a, b)
             for a, b in nodes)
JOBS.append(("图04_非标品词表.png", fig(
    "三 · 类目特点", '没有统一名字，就没有统一的池子',
    '<div class="card tint" style="text-align:center;padding:15px 20px">'
    '<span class="sm">同一个物件</span>'
    '<span style="color:#9AA1AC;margin:0 12px">→</span>'
    '<span class="sm">消费者按 <b>5 个维度</b> 分别去搜</span></div>'
    '<div class="row" style="gap:12px">' + nd + '</div>'
    '<div class="row" style="gap:16px;margin-top:4px">'
    '<div class="card col" style="padding:15px 20px"><span class="lbl">搜索词</span>'
    '<span class="num mid">5,548 个</span></div>'
    '<div class="card col" style="padding:15px 20px"><span class="lbl">有出单的</span>'
    '<span class="num mid">880 个</span></div>'
    '<div class="card col" style="padding:15px 20px"><span class="lbl">零订单占比</span>'
    '<span class="num mid" style="color:#DC2626">84%</span></div></div>',
    '你在「叫法 A」上的份额，<b>不会自动带到「叫法 B」</b>。', 4)))

# ── 图06 · 赢家通吃断崖 ────────────────────────────
rk = [("第 1 名", 79.96, 185, "8.5%"), ("2–3 名", 17.79, 154, "9.3%"), ("4–10 名", 3.75, 122, "29.1%"),
      ("11–20 名", 0.67, 87, "26.8%"), ("21–50 名", 0.133, 53, "24.5%"), (">50 名", 0.013, 6, "1.8%")]
xs2 = [48, 200, 352, 504, 656, 808]
s2 = ['<svg viewBox="0 0 960 320" style="width:100%;height:auto">']
s2.append('<line x1="30" y1="252" x2="950" y2="252" stroke="#D4D8DE" stroke-width="1"/>')
for (lab, val, hh, share), x in zip(rk, xs2):
    y = 252 - hh
    if val > 50:
        strong, tint = "#16A34A", "#E9F7EF"
    elif val > 10:
        strong, tint = "#12A5BE", "#E6F6F9"
    elif val > 1:
        strong, tint = "#D97706", "#FEF6E7"
    else:
        strong, tint = "#DC2626", "#FDECEC"
    s2.append(svg_bar(x, y, 116, hh, strong, tint))
    vtxt = ("%.3f%%" % val) if val < 1 else ("%.2f%%" % val)
    s2.append('<text x="%d" y="%d" fill="#0B1220" font-size="22" font-weight="700" '
              'text-anchor="middle">%s</text>' % (x + 58, y - 12, vtxt))
    s2.append('<text x="%d" y="276" fill="#6B7280" font-size="18" text-anchor="middle">%s</text>'
              % (x + 58, lab))
    s2.append('<text x="%d" y="298" fill="#9AA1AC" font-size="16" text-anchor="middle">占曝光 %s</text>'
              % (x + 58, share))
# 标注移到右侧空白区，避免与数值连读
s2.append('<text x="600" y="60" fill="#D97706" font-size="20" font-weight="700">'
          '第 1 名是第 4–10 名的 21 倍</text>')
s2.append('</svg>')
JOBS.append(("图05_排名断崖.png", fig(
    "四 · 底层原因", '第一名 79.96%，第 4–10 名只剩 <span class="hl">3.75%</span>',
    "".join(s2),
    "断崖式衰减，而且 <b>80.4% 的曝光来自排名第 4 名之外</b>。", 5)))

# ── 图07 · 四层框架 ───────────────────────────────
lay = [("第 1 层", "市场池", "你的曝光 ÷ 份额", "唯一需推导", "a"),
       ("第 2 层", "占用", "份额 / 排名 直接读", "原始读数", "b"),
       ("第 3 层", "投入", "花了多少、花在哪", "原始读数", "b"),
       ("第 4 层", "表现", "CTR / CVR / ROAS", "原始读数", "b")]
lc = []
for i, (n, t, d, tag, kind) in enumerate(lay):
    cls = "card tint" if kind == "a" else "card"
    pcls = "pill a" if kind == "a" else "pill"
    wgt = "flex:%d" % (10 + i * 3)
    lc.append('<div class="row" style="gap:14px;' + wgt + '">' +
              '<div class="' + cls + '" style="display:flex;align-items:center;gap:18px;flex:1;padding:14px 22px">' +
              '<span class="num" style="font-size:22px;color:' +
              ("#0B6B7D" if kind == "a" else "#6B7280") + ';min-width:76px">' + n + '</span>' +
              '<span style="font-size:26px;font-weight:700;min-width:104px">' + t + '</span>' +
              '<span class="xs" style="flex:1">' + d + '</span>' +
              '<span class="' + pcls + '">' + tag + '</span></div></div>')
JOBS.append(("图06_四层框架.png", fig(
    "六 · 正确判断", '四层：池子 → 位置 → 钱 → 表现',
    "".join(lc),
    "只有第 1 层需要推导，<b>后三层全是原始读数</b> —— 这是这套框架站得住的原因。", 6)))

# ── 图08 · 五个动作 + 收口 ──────────────────────────
st = [("①", "三步透视", "先聚合 → 再算比率"), ("②", "算四个读数", "份额结构 / 覆盖率"),
      ("③", "四原型分组", "护城河 / 打不进 / …"), ("④", "回收零单词预算", "不需等毛利率")]
nd2 = "".join(('<div class="node%s"><div class="t">%s %s</div><div class="d">%s</div></div>' % (" on" if i == 3 else "", c, t, d))
              + ('<div class="arrow">→</div>' if i < 3 else "")
              for i, (c, t, d) in enumerate(st))
JOBS.append(("图07_五步动作.png", fig(
    "七 · 怎么做", '今天就能做的一件事：回收零单词的预算',
    '<div class="flow">' + nd2 + '</div>'
    '<div class="row" style="gap:16px;margin-top:6px">'
    '<div class="card col" style="padding:16px 20px"><span class="lbl">零单词</span>'
    '<span class="num mid">4,668 个</span></div>'
    '<div class="card col" style="padding:16px 20px"><span class="lbl">占预算</span>'
    '<span class="num mid" style="color:#D97706">30.9%</span></div>'
    '<div class="card tint col" style="padding:16px 20px"><span class="lbl">金额</span>'
    '<span class="num mid">$6,138</span></div></div>',
    "这部分<b>不需要毛利率、不需要 SQP</b>，是唯一可以立刻回收的预算。", 7)))

JOBS_QA = [(rel, html, W, H, "P1") for rel, html in JOBS]


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
        for rel, html in JOBS:
            pg.set_viewport_size({"width": W, "height": H})
            pg.set_content(html)
            pg.wait_for_timeout(160)
            pg.screenshot(path=os.path.join(OUT, rel),
                          clip={"x": 0, "y": 0, "width": W, "height": H})
            print("OK", rel)
        b.close()
    print("共 %d 张 -> %s" % (len(JOBS), OUT))


if __name__ == "__main__":
    main()
