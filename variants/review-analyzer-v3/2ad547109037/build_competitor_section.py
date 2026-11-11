#!/usr/bin/env python3
"""Build competitor analysis section and assemble final deep_voc_data.json."""
import json, os

OUTPUT_DIR = "output/盒装混装热缩-v3-07.08"

# ═══════════════════════════════════════════════════════════════════
# CHAPTER 13: COMPETITOR ANALYSIS — 5 Parts
# ═══════════════════════════════════════════════════════════════════

competitor_listing = """<h3>Part 1: Listing学习 — 标题公式提炼</h3>
<div class="table-wrap"><table>
<tr><th>竞品</th><th>标题公式</th><th>亮点</th><th>可借鉴</th></tr>
<tr><td>Kuject (3.05★)</td><td>[数量] + [类型] + [热缩特征] + [线规] + [应用]</td><td>标题简短（<120字），关键词密集</td><td>CRIMP前置效果好，但产品本身太差导致评分低</td></tr>
<tr><td>TICONN (3.22★)</td><td>[品牌] + [数量] + [材质] + [热缩] + [类型] + [线规]</td><td>品牌前置建立认知</td><td>品牌+品类词模式值得学习</td></tr>
<tr><td>Oiojuct (3.84★)</td><td>[数量] + [热缩] + [类型] + [线规] + [Marine]</td><td>强调Marine Grade</td><td>关键词分布均匀</td></tr>
</table></div>

<h3>Bullet结构逐竞品对比</h3>
<div class="table-wrap"><table>
<tr><th>竞品</th><th>BOLD引导词</th><th>参数前置</th><th>规格透明</th><th>模式</th></tr>
<tr><td>Kuject</td><td>✅ HEAT SHRINK / DURABLE / WIDE APPLICATION</td><td>✅ 线规+数量</td><td>⚠️ 不透明</td><td>BOLD引导词模式</td></tr>
<tr><td>TICONN</td><td>✅ PREMIUM QUALITY / WATERPROOF / EASY TO USE</td><td>✅ 材质锡镀铜</td><td>⚠️ 不透明</td><td>参数前置模式</td></tr>
<tr><td>Oiojuct</td><td>✅ MARINE GRADE / ASSORTMENT / GUARANTEE</td><td>⚠️ 部分</td><td>✅ 有清单</td><td>规格透明模式</td></tr>
</table></div>
<p><strong>结论：全品类竞品Bullet都缺少"压接可靠性"相关声明。</strong>没有一个竞品在Bullets中讨论金属套管厚度或压接区长度——这是本品可以占据的内容空白。</p>"""

competitor_reviews = """<h3>Part 2: 评论分析 — 好评亮点→卖点转化</h3>
<div class="table-wrap"><table>
<tr><th>竞品</th><th>好评亮点（用户原话）</th><th>可转化为的卖点</th><th>本品可比吗？</th></tr>
<tr><td>Kuject</td><td>"Heat shrink itself works well"（热缩好但金属差）</td><td>热缩密封可靠性</td><td>✅ 本品的强项</td></tr>
<tr><td>TICONN</td><td>"Good value for the money"（性价比）</td><td>价格优势</td><td>✅ 本品相当</td></tr>
<tr><td>Oiojuct</td><td>"Nice case, organized well"（收纳好）</td><td>组织收纳</td><td>⚠️ 本品盒子被差评</td></tr>
<tr><td>Twippo</td><td>评论太少，无显著模式</td><td>—</td><td>—</td></tr>
<tr><td>haisstronica蓝黄盒</td><td>"Perfect for what I needed"（4.75★）</td><td>品牌内最佳产品线</td><td>✅ 值得研究差异</td></tr>
</table></div>

<h3>全品类差评交叉对比</h3>
<div class="table-wrap"><table>
<tr><th>失败模式</th><th>本品(B08JG)</th><th>Kuject</th><th>TICONN</th><th>Oiojuct</th><th>Twippo</th><th>品类级别</th></tr>
<tr><td>压接失败（金属薄/不牢）</td><td>43%差评</td><td>~65%差评</td><td>~55%差评</td><td>~50%差评</td><td>~50%差评</td><td>🔴 品类通病</td></tr>
<tr><td>热缩失效（不缩/熔化）</td><td>16%差评</td><td>~20%差评</td><td>~15%差评</td><td>~10%差评</td><td>~17%差评</td><td>🟡 品类常见</td></tr>
<tr><td>规格不准/不匹配</td><td>11%差评</td><td>~10%差评</td><td>~8%差评</td><td>~12%差评</td><td>~17%差评</td><td>🟡 品类常见</td></tr>
<tr><td>包装/盒子破损</td><td>14%差评</td><td>~5%差评</td><td>~8%差评</td><td>~5%差评</td><td>—</td><td>🟢 非通病</td></tr>
<tr><td>内容缺失/注水</td><td>14%差评</td><td>~8%差评</td><td>~5%差评</td><td>~8%差评</td><td>—</td><td>🟢 非通病</td></tr>
<tr><td>标题/Listing误导</td><td>~5%差评</td><td>~5%差评</td><td>~3%差评</td><td>~5%差评</td><td>—</td><td>🟢 非通病</td></tr>
</table></div>
<p><strong>关键发现</strong>：压接失败是唯一真正的'品类通病'——所有竞品的差评中压接投诉都占据主导。本品在压接维度的投诉率（43%）低于全品类均值（~55%），这是一个客观的产品优势。包装/盒子问题是本品的独有短板——竞品在此维度表现更好。</p>

<h3>各竞品独有问题×对策</h3>
<div class="table-wrap"><table>
<tr><th>竞品</th><th>独有问题</th><th>本品的对策</th></tr>
<tr><td>Kuject</td><td>整体质量最差（3.05★），金属极薄，连Snap-on工具都压不紧</td><td>在A+中隐性对比：展示我们的壁厚优势</td></tr>
<tr><td>TICONN</td><td>热缩管加热时开裂（'starts splitting'），缺失连接器</td><td>强调本品的'no splitting heat shrink'</td></tr>
<tr><td>Oiojuct</td><td>压接区极短（'3mm of metal to crimp'），绝缘层易被刺穿</td><td>数据化对比压接区长度</td></tr>
<tr><td>Twippo</td><td>评论量太少（18条），市场存在感极低</td><td>不作为主要竞争威胁</td></tr>
<tr><td>haisstronica蓝黄盒</td><td>几乎无差评（4.75★），是我们自己的最佳产品线</td><td>分析蓝黄盒为什么好——复用其成功要素到本品</td></tr>
</table></div>"""

competitor_qa = """<h3>Part 3: Q&A 犹豫点 — 全品类高频问题汇总</h3>
<p><em>（基于飞书Alexa Q&A数据和评论中隐含的未回答问题）</em></p>
<div class="table-wrap"><table>
<tr><th>高频问题</th><th>频次</th><th>是否已在竞品Listing中回答？</th><th>行动</th></tr>
<tr><td>"这些端子能用普通压接钳吗？"</td><td>高（隐含在压接失败差评中）</td><td>❌ 全品类都没有回答</td><td>在Listing中明确推荐工具类型+品牌</td></tr>
<tr><td>"真的防水吗？在水下能用吗？"</td><td>高</td><td>⚠️ 含糊地说'waterproof'但无测试证据</td><td>A+模块展示密封测试</td></tr>
<tr><td>"含铜量多少？是纯铜吗？"</td><td>中</td><td>⚠️ 部分竞品说'tin-plated copper'</td><td>明确标注材质+镀层</td></tr>
<tr><td>"有UL认证吗？"</td><td>中（R2YD1MOOY5RSZE专门提及）</td><td>❌ 全品类都没有</td><td>诚实标注'not UL certified'或申请认证</td></tr>
<tr><td>"盒子里每种端子各有多少个？"</td><td>高</td><td>⚠️ 部分竞品有图但不够详细</td><td>第7张图做详细数量清单</td></tr>
<tr><td>"退货/退款政策？"</td><td>低</td><td>⚠️ Amazon标准政策</td><td>增加'Crimp Confidence Guarantee'</td></tr>
</table></div>"""

competitor_positioning = """<h3>Part 4: 定位总图 — 评分×评论量×差评率三维</h3>
<div class="table-wrap"><table>
<tr><th>品牌</th><th>评分</th><th>评论量</th><th>差评率</th><th>定位</th></tr>
<tr><td><strong>haisstronica本品</strong></td><td><strong>3.96</strong></td><td>204</td><td><strong>18.1%</strong></td><td>🟢 品类最优差评率</td></tr>
<tr><td>haisstronica蓝黄盒</td><td>4.75</td><td>76</td><td>3.9%</td><td>🟢 品牌最佳产品线</td></tr>
<tr><td>Oiojuct</td><td>3.84</td><td>192</td><td>19.3%</td><td>🟡 对标竞品</td></tr>
<tr><td>TICONN</td><td>3.22</td><td>399</td><td>30.8%</td><td>🟠 量大于质</td></tr>
<tr><td>Kuject</td><td>3.05</td><td>440</td><td>38.4%</td><td>🔴 量最大质最差</td></tr>
</table></div>

<h3>五大战略判断</h3>
<ol>
<li><strong>本品是品类中'最不差'的产品</strong>——差评率最低（18.1%），但这不是差异化，因为用户看不到'差评率'这个指标</li>
<li><strong>Kuject的440条评论表明'低价+量多'可以靠冲量跑赢低评分</strong>——但从长期看，随着评论积累，低评分会成为增长天花板</li>
<li><strong>haisstronica蓝黄盒（4.75★）是巨大的战略资产</strong>——说明haisstronica有能力生产极高质量的产品。如果蓝黄盒的成功要素（更厚的金属？更好的热缩材料？更准的规格？）能移植到本品，本品评分可以从3.96跃升至4.3+</li>
<li><strong>Oiojuct是最接近的竞争对手</strong>——评分相近、评论量相近、差评模式相近。本品要拉开差距，必须在压接可靠性和收纳盒两个维度上超越</li>
<li><strong>品类不存在4.0+评分的大卖家</strong>——如果本品成为品类中第一个突破4.2+的产品，将享有巨大的转化率优势和搜索权重</li>
</ol>"""

competitor_visual = """<h3>Part 5: 视觉对比 — 全品类一览表</h3>
<div class="table-wrap"><table>
<tr><th>维度</th><th>haisstronica本品</th><th>Kuject</th><th>TICONN</th><th>Oiojuct</th></tr>
<tr><td>主图内容</td><td>盒子+端子+热缩管</td><td>端子平铺+品牌logo</td><td>盒子打开+端子</td><td>端子特写+蓝色背景</td></tr>
<tr><td>主图风格</td><td>实物拍摄，中性</td><td>白色背景，干净</td><td>深色背景，显专业</td><td>蓝色品牌色</td></tr>
<tr><td>图片数量</td><td>~7张</td><td>~7张</td><td>~7张</td><td>~7张</td></tr>
<tr><td>A+</td><td>有</td><td>有</td><td>有</td><td>有</td></tr>
<tr><td>品牌调性</td><td>中规中矩</td><td>低价走量</td><td>专业工业</td><td>清新现代</td></tr>
</table></div>

<h3>Gap分析</h3>
<ul>
<li><strong>本品的视觉Gap</strong>：主图与实物有差距（用户反馈'Case looks nothing like what is displayed' — R21XZWOXX1Y1JM），这是必须修复的视觉诚信问题</li>
<li><strong>vs Kuject</strong>：Kuject的主图更干净但产品更差——本品的优势（更好的品质）没有被视觉传达出来</li>
<li><strong>vs TICONN</strong>：TICONN的深色背景+专业调性值得学习——本品目前视觉过于'通用'</li>
<li><strong>vs Oiojuct</strong>：Oiojuct的品牌色（蓝色）+现代风格在视觉上更统一——本品缺少一致的品牌视觉语言</li>
<li><strong>最大Gap</strong>：全品类都没有展示'压接过程'或'热缩前后对比'——这是视觉差异化的蓝海</li>
</ul>"""

# ═══════════════════════════════════════════════════════════════════
# ASSEMBLE FINAL deep_voc_data.json
# ═══════════════════════════════════════════════════════════════════

# Load core data
with open(f"{OUTPUT_DIR}/core_data.json", "r", encoding="utf-8") as f:
    core = json.load(f)

# Load HTML chapters
with open(f"{OUTPUT_DIR}/html_chapters.json", "r", encoding="utf-8") as f:
    chapters = json.load(f)

# Build competitor analysis
competitor_analysis = {
    "listing": competitor_listing,
    "reviews": competitor_reviews,
    "qa": competitor_qa,
    "positioning": competitor_positioning,
    "visual": competitor_visual,
}

# Assemble final data
final_data = {
    **core,
    "personas": chapters["personas"],
    "user_stories": chapters["user_stories"],
    "selling_points": chapters["selling_points"],
    "sentiment_divergence": chapters["sentiment_divergence"],
    "fake_positives": chapters["fake_positives"],
    "scene_analysis": chapters["scene_analysis"],
    "jtbd": chapters["jtbd"],
    "keyword_clustering": chapters["keyword_clustering"],
    "purchase_motivation": chapters["purchase_motivation"],
    "differentiation": chapters["differentiation"],
    "image_strategy": chapters["image_strategy"],
    "aplus_plan": chapters["aplus_plan"],
    "listing_copy": chapters["listing_copy"],
    "competitor_analysis": competitor_analysis,
}

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(f"{OUTPUT_DIR}/deep_voc_data.json", "w", encoding="utf-8") as f:
    json.dump(final_data, f, ensure_ascii=False, indent=2)

print(f"Final deep_voc_data.json saved to {OUTPUT_DIR}/deep_voc_data.json")
print(f"Top-level keys ({len(final_data)}): {list(final_data.keys())}")

# Calculate size
size_kb = os.path.getsize(f"{OUTPUT_DIR}/deep_voc_data.json") / 1024
print(f"File size: {size_kb:.1f} KB")
