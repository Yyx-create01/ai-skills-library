---
name: listing-optimizer
description: >
  TRIGGER IMMEDIATELY when the user:
  - Says anything about optimizing, improving, rewriting, or fixing an Amazon/亚马逊 listing, product page, title, bullets/bullet points/五点, description/描述, search terms/搜索词/关键词
  - Shares an Amazon URL (amazon.com/.de/.co.jp/.co.uk/.fr/.es/.it 等任意站点，含 dp/, gp/, /ASIN/) or ASIN — assume they want the listing audited or optimized
  - Mentions "listing优化", "改标题", "优化五点", "改描述", "搜索词优化", "Listing打分", "listing review", "Amazon SEO"
  - Pastes listing content (title, bullets, description blocks) even without an explicit optimization request
  - Asks "这个listing怎么样", "帮我看下这个产品", "怎么提升转化", "帮我改一下listing"
  This skill does structured 4-phase analysis (extract → diagnose → confirm → rewrite) across title, item highlights, bullet points, product description, and backend search terms. Output: optimized English copy + Chinese analysis. Supports single product or batch.
---

# Listing 优化工具

## 概述

逐模块优化 Amazon Listing：标题 → 商品亮点（Item Highlights）→ 五点描述（Bullet Points） → 长描述（Product Description）→ 后台搜索词（Search Terms）。以 `rules.md` 四条铁律为底层逻辑，对照检查层规则逐模块诊断，输出完整优化版。文案输出英文，分析说明使用中文。

**2026 亚马逊字符限制：标题 ≤ 75 字符，Item Highlights ≤ 125 字符。** 旧标题超过 75 字符时，核心动作是按买家判断路径将溢出信息重新分配到各模块，而非简单压缩。

## 输入方式

### 输入回退链

按优先级依次尝试：

1. **Bookmarklet 提取（推荐）** — 用户点击书签一键复制 listing 内容到剪贴板，粘贴到聊天框即可。安装和使用说明见 `bookmarklet.html`（打开页面，复制代码，右键书签栏 → 添加页面 → 粘贴保存）。此方式最可靠，不受 Amazon 反爬限制。
2. **直接粘贴文本** — 用户手动提供各模块内容。支持随意格式，skill 会自动解析。

> **URL 自动抓取：** 用户提供 Amazon URL 后，Skill 优先运行 `fetch_listing_v2.py`（webclaw 浏览器指纹反检测，成功率远高于旧版）。如失败降级到 `fetch_listing.py` 重试，仍失败则提示用户使用 bookmarklet 手动提取。

### 部分内容处理

用户可能只提供部分模块的内容（比如只想改标题，或某些模块无法提取）。处理原则：

- **只优化已提供内容的模块**，不强制要求补齐所有五个模块
- **明确标注缺失**：未提供的模块标注"未提供 / 无法判断"，跳过分析
- 用户随时可以追加模块内容，追加后继续该模块的分析

### 不编造原则

- 不凭空编造产品隐藏的信息：认证、材质、尺寸、测试结果、竞品数据
- 优化时如需补充某类信息（如"缺少材质说明"），标注 `[建议补充]` 请用户提供，而非自己猜测
- 不改动品牌名称
- 保留原始产品定位，不创造新产品卖点

支持批量处理：一次可提供多个产品的 URL 或内容，每个产品独立处理。

## 输出语言

分析诊断、改动原因、建议方向始终使用**中文**。优化后的 listing 文案语言按 URL 站点自动判断：

| URL 站点 | 文案输出语言 |
|---|---|
| `amazon.com` | 英文 |
| `amazon.co.uk` | 英文 |
| `amazon.de` | 德语 |
| `amazon.fr` | 法语 |
| `amazon.co.jp` | 日语 |
| `amazon.es` | 西班牙语 |
| `amazon.it` | 意大利语 |
| 粘贴文本（无 URL） | 默认英文，用户可指定其他语言 |

## 处理流程

### 单产品处理（完整四阶段）

```
Phase 1 → 提取并展示各模块原文

  用户提供 Amazon URL 或 ASIN 时，并行执行：
  1. 提取 ASIN，判断站点和输出语言
  2. 同时启动三项任务：
     - `python fetch_listing_v2.py {ASIN} {marketplace}` 抓取本品标题、五点、价格、评分、评论数等
     - 扫描 `reviews/本品/` 和 `reviews/竞品/` 目录，读取评论文件
     - 从竞品评论中提取竞品 ASIN，`fetch_listing_v2.py` 抓取竞品内容
  3. 抓取成功 → 展示原文，同步输出 Review 洞察摘要（路径 A）
  4. 抓取失败 → 降级到 `fetch_listing.py` 重试；仍失败 → 提示用户使用 bookmarklet 手动提取

  **fetch_listing_v2.py** 使用 webclaw 浏览器指纹反检测 + safari-ios/chrome/firefox 轮换 + 自动重试，大幅提升抓取成功率。输出比旧版新增 price / rating / review_count / sold_by / breadcrumb / add_to_cart 字段。

  用户直接粘贴文本时：按提供的内容展示。

Phase 2 → 逐模块分析

  **Step 2a: 自动提取（Phase 1 已完成）**

  以下信息已在 Phase 1 自动提取，Phase 2 直接使用：
  - 买家常问问题 → Review 差评排名 + 好评高频词
  - 品牌调性与目标人群 → 价格带 + 文案风格推断，不确定时标注 `[AI推测]`
  - 量化规格 → 现有 listing 提取，缺的标 `[建议补充]`
  - 竞品差异化 → 竞品 listing + 竞品 Review 差评

  静默检测 `reviews/本品/` 目录：
  - 有 `.xlsx` 或 `.csv` → 直接走路径 A，不需要问用户
  - 没有 → 提示用户提供评论文件或走路径 B（口头反馈）

  ---

  ### 🅰 路径 A：用户提供了评论源数据

  **触发条件：** 用户确认有评论文件，且 `reviews/本品/` 下存在 `.xlsx` 或 `.csv` 文件。

  1. **读取评论文件** — 读取 `reviews/本品/` 下所有文件，合并去重。提取：评分、标题、正文、日期、是否 Verified Purchase。
  2. **AI 打标** — 读取 `review-analyzer-skill/references/tag_system.yaml` 获取 22 维度标签定义。如该文件不存在（用户只有 listing-optimizer 项目），使用内置标签体系直接打标，核心关注：
     - `情感_总体评价` → 不推荐 / 强烈不推荐 → 差评原文提取
     - `质量_*` / `功能_*` / `体验_*` → 差/不耐用/难用 → 频次排序，找共同模式
     - `功能_具体功能` → 买家自然用词 → 优先作为关键词和文案表达
     - `市场_竞品对比` → 不如竞品 → 差异化切入点
     - 5★ 差评 / 低★ 好评 → 评分-文本背离 → 隐藏问题 / 隐藏卖点
  3. **输出 Review 洞察摘要：**

  | 挖掘维度 | 发现 | 优化用途 |
  |---|---|---|
  | 高频痛点 | [差评共同主题 Top 3] | 在五点和描述中提前回应 |
  | 买家自然语言 | [买家高频用词] | Search Terms 和文案的自然表达 |
  | 惊喜场景 | [买家提到但 listing 未写的使用方式] | 补入描述，丰富场景化 |
  | 隐藏问题 | [5★ 差评或评分背离信号] | 文案中隐性打消顾虑 |

  4. 如 `reviews/竞品/` 也有文件 → 提取竞品差评主题 → 作为差异化切入点。
  5. 如评论量较大（>50条）且 `review-analyzer-skill` 目录存在，可先跑其 Python 脚本做批量预处理再读打标结果；如目录不存在，AI 分批直接打标。

  ---

  ### 🅱 路径 B：用户暂无评论数据

  **触发条件：** 用户说没有评论源文件。

  追问用户：

  > 好的，你可以：
  >
  > 1. **去评论抓取服务下载** → 我帮你打开 `http://192.168.110.249:3456/`（执行 `cmd /c start` 跳转），录入本品（和竞品）ASIN 后运行抓取，下载 XLSX 文件，放到 `reviews/本品/`（竞品放 `reviews/竞品/`），放好后告诉我，我自动读取分析。
  >
  > 2. **直接告诉我** → 你现在知道多少就说多少，比如买家常见的差评和抱怨、好评里反复夸的点、意外使用场景、买家怎么描述这个产品。我来基于这些做分析。

  用户选 1 → 等待用户放文件后回到路径 A。
  用户选 2 → 一次性收集以下信息：

  | # | 信息 | 用途 |
  |---|---|---|
  | 1 | 买家最常见的差评 / 抱怨 / 痛点是什么？ | 五点和描述中提前回应 |
  | 2 | 买家好评里反复夸的点是什么？ | 标题和商品亮点中强化 |
  | 3 | 买家有没有提到你没想到的使用方式或场景？ | 补入描述，丰富场景化 |
  | 4 | 买家怎么描述这个产品？（用词） | 优先作为 Search Terms 和文案表达 |
  | 5 | 客服/售后/退货中有无其他常见问题？ | 补充 Review 中未暴露的隐患 |

  用户提供的内容优先级高于 AI 推测。如用户只知道部分信息 → 已有的直接用于 Phase 2b，缺的标注 `[建议了解]`。


  **Step 2b: 逐模块分析问题**

  按顺序：标题 → 商品亮点（2026 新规模块）→ Bullet Points → Product Description → Search Terms
  以 `rules.md` 四条铁律为分析框架，对照检查层规则逐条验证：
  - **铁律一**：每个模块的信息是从买家视角出发的，还是从卖家/SEO 视角出发的？
  - **铁律三**：每个模块是否在解决买家判断路径上该它解决的问题？有没有抢别的模块的活？有没有该它答的没答？
  - **铁律四**：文案是在给证据还是在替买家下结论？
  - **铁律五**：每个规格是否明确绑定到它修饰的对象？买家需不需要猜？

  特别注意：如果用户提供的是旧标题（>75 字符），核心分析动作是「如何将旧标题后半段信息按判断路径重新分配到各模块」，而非简单压缩标题。

  **五点描述（Bullet Points）编写规范：**
  - 每条以句子形式编写，结尾不使用标点符号
  - 多个句子之间用分号（;）分隔
  - 每条 ≤500 字符
  - 使用阿拉伯数字，不用大写数字
  - 每条包含功能描述 + 一项优势
  - **Bullet 5 固定三类之一：** What's Included / Before You Buy / Use Boundary。禁止写售后保障、退款承诺

  **竞品参考：** 如果第 3 项收集了竞品 ASIN 或竞品内容，从以下维度对比分析：
  
  1. **标题结构** — 竞品在"买家第一问"放了什么信息？哪些品类区分词竞品用了本品没提？
  2. **亮点布局** — 竞品的门槛信息（规格/兼容）和加分信息（材质/差异/场景）排序是否合理？本品缺失了什么？
  3. **五点策略** — 竞品每条 Bullet 在帮买家做哪个判断？是给证据还是下结论？
  4. **描述角度** — 竞品如何展开场景化叙述？
  5. **关键词提取** — 从竞品标题和五点中提取高频关键词和名词短语。在此处向用户确认：

  > 这个产品的核心关键词 / 出单词有哪些？

  用户提供 → 与竞品提取结果交叉对比（竞品在用你未列、你有竞品未覆盖、竞品都在堆的通用词），Phase 4 据此高亮。用户未提供 → 竞品提取结果作为候选关键词池，在 Phase 3 请用户确认。

  竞品关键词提取结果和交叉对比在逐模块分析前单独呈现。

  输出格式：
    - 如果发现不足 → 问题 + 为什么重要 + 建议优化方向
    - 如果该模块已经很好 → 明确标注 **「建议保持」**，说明为什么不需要改（如"标题已清晰回答买家第一问'这是什么'，品类身份和关键规格完整，无需调整"）
    - 不给完整新版（保留到 Phase 4）

  五个模块全部分析完，一次性呈现给用户。

Phase 3 → 确认关键词与优化方向

  用户确认竞品关键词交叉对比结果 + 分析方向，或要求修正某个模块。确认后直接进入 Phase 4。

Phase 4 → 输出优化版

  按买家决策路径逐模块输出，每模块标注其决策角色：
  - **标题（识别）** — 回答"这是什么、是不是我这个规格"
  - **商品亮点（筛选）** — 回答"能不能用、值不值得点进去"
  - **五点描述（说服）** — 回答"为什么选它"
  - **长描述（代入）** — 回答"用起来是什么感觉"
  - **搜索词（补漏）** — 回答"还有什么方式能找到它"

  每模块包括：
    1. 完整新版（可直接复制到 Seller Central 使用）
    2. 关键词标注版：与完整新版内容一致，但用户提供的目标关键词使用 ==高亮== 标注
    3. 中文翻译版：完整新版的中文对照，方便运营同事理解英文文案内容
    4. 预期效果：一段话简述优化对搜索曝光、点击率、转化率的预期提升五点描述须符合 Step 2b 编写规范（无尾标点、分号分隔、≤500字符、数字用阿拉伯、Bullet 5 固定三类之一）。

  最后输出一份**完整版 listing（合辑）**，将标题、五点、描述、搜索词优化后的完整新版汇总在一起，格式与 Seller Central 后台一致，方便直接一次性复制使用。

  最后，生成一个 **HTML 文件**（保存到 `Listing文案优化/output/` 目录），包含分析报告和输出报告双页面：
  - **模块卡片标题带决策角色：** 标题 — 识别 / 商品亮点 — 筛选 / 五点描述 — 说服 / 长描述 — 代入 / 搜索词 — 补漏
  - **每个模块卡片三个 Tab：** 完整新版 / 关键词标注版 / 中文翻译
  - **字符数徽章：** 标题、亮点用 <span class="char-badge ok">71 / 75</span>，每条 Bullet 用 <span class="char-badge info">~xxx chars</span>
  - **复制按钮：** 自动剔除徽章和首行缩进，只复制纯文案
  - **输出报告底部：** 合规自检表（含铁律维度检查项）
  - 关键词标注版用黄色高亮 `<span class="highlight">`
  HTML 结构模板见下方"HTML 输出文件"节。
```

**Phase 4 输出前自检（必过）：**

输出每个模块前，以四条铁律为框架逐条自检。

**铁律一 + 铁律三：买家视角 + 判断路径**
- [ ] 每个模块是否在解决买家判断路径上该它解决的问题？（标题=是什么，亮点=能不能用，五点=为什么选它）
- [ ] 信息排序是否对齐买家决策顺序？（门槛→加分→场景）
- [ ] 多组件产品每个组件是否都有体现？
- [ ] 标题已占的信息亮点是否已剔除？（重复没有增加判断价值）

**铁律五：规格绑定对象**
- [ ] 每个规格/尺寸/数量是否明确挂在它修饰的组件上？（多组件产品不能用单一规格概括整体）
- [ ] 买家会不会猜"这个数字指哪个"？（会猜 = 有风险）

**铁律二：念出声**
- [ ] 标题念出来顺吗？（如 "Automatic Ratchet"——是一个东西还是两个？嘴会自动加停顿）
- [ ] 亮点每条念出来像人话吗？（像数据字段就重写，像说的话就过）
- [ ] 规格短语拆开了吗？（如 `AWG 26-10 and 24-10` → `Crimps 26-10 AWG, Strips 24-10 AWG`）

**铁律四：给证据不给结论**
- [ ] 亮点和五点中有无主观承诺词？（Jam-Proof、That Lasts、Never fails 等——全部换成客观描述）
- [ ] 每条卖点是否附了证据？（不是 "high quality"，是 "为什么 high quality"）
- [ ] VOC 里没出现过的属性有没有混进来？（买家没提 = 买家不关心）

**格式合规**
- [ ] 标题 ≤75 字符？亮点 ≤125 字符？五点每条 ≤500 字符？搜索词 ≤250 字节？
- [ ] 五点结尾无标点？多句用分号？数字用阿拉伯数字？
- [ ] 无禁止词：促销词、主观最高级、保证类用语、特殊字符？

**场景词 + HTML（同上）**

### 批量处理

```
产品 1：Phase 1 → Phase 2 → Phase 3 → Phase 4
  ↓ 完成后进入
产品 2：Phase 1 → Phase 2 → Phase 3 → Phase 4
  ↓
产品 N：...
```

产品间串行处理，每个产品完整走完四阶段后再进入下一个产品。

## 输出格式模板

### 逐模块输出（Phase 2 分析）

```markdown
## [产品名] — Phase 2 诊断

### 竞品关键词提取

| 竞品 | 提取的关键词 / 名词短语 |
|---|---|
| Twidec | `heavy duty copper lugs`, `closed end`, `ring terminals connectors`, ... |
| TKDMR | `annealed copper`, `dual wall adhesive heat shrink`, `4:1 heat shrink`, ... |
| ... | ... |

### 关键词交叉对比

| 类型 | 关键词 | 说明 |
|---|---|---|
| ⚠️ 竞品在用、你未列出 | `closed end lug`, `annealed copper` | 建议确认是否补入 |
| ✅ 你有、竞品未覆盖 | `patented toolbox` | 差异化入口，重点保留 |
| 🔄 所有竞品都在堆的通用词 | `heavy duty`, `durable` | 需用差异化角度表达，不宜照搬 |

### 标题 (Title)

**原文：** `[当前标题]`

**问题清单：**
1. **问题：** [问题描述]
   **影响：** [对搜索/转化/理解的影响]
   **方向：** [优化方向]

2. ...
```

### 逐模块输出（Phase 4 优化版）

```markdown
## [产品名] — 标题 优化

### 完整新版

> SinkSpa 3-in-1 Under Sink Organizer Mat, 34" x 22"...

### 关键词标注版

> SinkSpa 3-in-1 ==Under Sink Organizer Mat==, 34" x 22"...

### 预期效果

标题从关键词堆砌式改为自然陈述句，核心品类词和差异化卖点前移至 80 字符内，预期提升移动端点击率；补入场景词后可扩展 `under sink storage` 等相关搜索曝光。
```

### 未埋入关键词（四模块输出后统一追加）

```markdown
## 未埋入关键词

| 目标关键词 | 未埋入原因 |
|---|---|
| `cable lug crimping tool` | 压线钳为工具类产品，非本品（端子套件），埋入会误导买家 |
| ... | ... |
```

### 完整版 listing 合辑（Phase 4 最后输出）

```markdown
## [产品名] — 完整优化版

### 标题

> haisstronica 220PCS Battery Cable Lug Kit with Heat Shrink, AWG 8-1

### 商品亮点

> 99.9% Pure Copper, UL Listed, ABYC Certified, 3:1 Heat Shrink Tubing, Flared Barrel, Quick-Find Storage Toolbox

### 五点描述

- 99.9% Pure Copper Construction: Each wire lug...
- UL Listed and ABYC Certified Safety: Tested to meet...
- Flared Barrel for Quick Installation: AWG 8 to 1...
- 3:1 Heat Shrink Tubing Included: 110 pieces of...
- Quick-Find Storage System: The haisstronica toolbox...

### 长描述

[优化后完整长描述，或标注"未提供"]

### 后台搜索词

`keyword1 keyword2 keyword3 ...`
```

### HTML 输出文件（Phase 4 最后生成）

Phase 4 结束时，除了在聊天中展示 Markdown 格式的优化结果，还需生成一个 HTML 文件保存到 `Listing文案优化/output/[产品名]-listing.html`。

HTML 文件包含两个页面，通过顶部导航切换：

**Part 1 — 分析报告：**
- 产品基本信息（ASIN、站点、品牌调性、目标人群）
- 竞品关键词提取表格
- 关键词交叉对比（竞品在用/你有竞品未覆盖/通用词）
- 逐模块问题清单（原文 → 问题 → 影响 → 优化方向），标注「建议保持」的模块跳过
- 买家痛点与场景洞察（Review 挖掘结果）

**Part 2 — 输出报告：**
- 每个模块一张卡片，右上角"复制"按钮
- "完整新版"和"关键词标注版"两个 Tab 切换
- 关键词标注版中目标关键词黄色底色高亮
- 底部"未埋入关键词"表格

**通用特性：** 纯静态、响应式、浏览器直接打开。

**HTML 结构模板：**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>[产品名] - Listing 优化报告</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; color: #333; line-height: 1.6; }
  .container { max-width: 900px; margin: 0 auto; padding: 20px; }
  .header { background: #232F3E; color: #fff; padding: 24px 28px; border-radius: 8px 8px 0 0; }
  .header h1 { font-size: 20px; margin-bottom: 4px; }
  .header .meta { font-size: 13px; opacity: 0.85; }

  /* 顶部导航 */
  .nav { display: flex; background: #fff; border-bottom: 1px solid #e0e0e0; }
  .nav-btn { flex: 1; padding: 14px; font-size: 15px; cursor: pointer; border: none; background: none; color: #888; font-weight: 500; transition: color 0.2s; }
  .nav-btn:hover { color: #333; }
  .nav-btn.active { color: #232F3E; border-bottom: 3px solid #232F3E; margin-bottom: -1px; }

  /* 页面容器 */
  .page { display: none; }
  .page.active { display: block; }

  /* 分析报告样式 */
  .section { background: #fff; padding: 24px 28px; margin-bottom: 1px; }
  .section:last-of-type { border-radius: 0 0 8px 8px; }
  .section h2 { font-size: 17px; color: #232F3E; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 2px solid #f0f0f0; }
  .section h3 { font-size: 14px; color: #555; margin: 16px 0 8px; }
  .info-row { display: flex; flex-wrap: wrap; gap: 12px 32px; margin-bottom: 8px; }
  .info-item { font-size: 14px; }
  .info-item strong { color: #555; }
  .tag { display: inline-block; padding: 2px 10px; border-radius: 3px; font-size: 12px; margin: 2px; }
  .tag-red { background: #FFF0F0; color: #C00; }
  .tag-green { background: #F0FFF0; color: #070; }
  .tag-blue { background: #F0F0FF; color: #007; }
  .tag-orange { background: #FFF8F0; color: #A60; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 8px 0; }
  th { background: #f8f9fa; padding: 8px 12px; text-align: left; border-bottom: 2px solid #e0e0e0; font-weight: 600; }
  td { padding: 8px 12px; border-bottom: 1px solid #e8e8e8; vertical-align: top; }
  .issue-card { background: #fafafa; border-left: 4px solid #FF9900; padding: 12px 16px; margin: 10px 0; border-radius: 0 4px 4px 0; }
  .issue-card.good { border-left-color: #067D62; }
  .issue-card .issue-title { font-weight: 600; font-size: 14px; margin-bottom: 4px; }
  .issue-card .issue-detail { font-size: 13px; color: #555; }
  .issue-card .issue-detail span { display: inline-block; margin-right: 16px; }
  .insight-box { background: #FFFDE7; border: 1px solid #FFF9C4; padding: 12px 16px; border-radius: 4px; font-size: 13px; margin: 6px 0; }

  /* 输出报告样式 */
  .card { background: #fff; padding: 20px 24px; margin-bottom: 1px; }
  .card:last-of-type { border-radius: 0 0 8px 8px; }
  .card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .card-header h3 { font-size: 15px; color: #232F3E; }
  .copy-btn { padding: 5px 14px; background: #fff; border: 1px solid #ddd; border-radius: 4px; font-size: 12px; cursor: pointer; color: #555; }
  .copy-btn:hover { background: #f0f0f0; }
  .copy-btn.copied { background: #067D62; color: #fff; border-color: #067D62; }
  .sub-tabs { display: flex; border-bottom: 2px solid #e0e0e0; margin-bottom: 12px; }
  .sub-tab { padding: 6px 16px; font-size: 13px; cursor: pointer; color: #666; border: none; background: none; }
  .sub-tab.active { color: #232F3E; border-bottom: 2px solid #232F3E; margin-bottom: -2px; font-weight: 600; }
  .tab-content { display: none; }
  .tab-content.active { display: block; }
  .tab-content p, .tab-content li { font-size: 14px; margin-bottom: 6px; }
  .tab-content ul { padding-left: 20px; }
  .tab-content blockquote { border-left: 3px solid #ddd; padding-left: 12px; color: #555; margin: 6px 0; }
  .highlight { background: #FFEB3B; padding: 1px 2px; border-radius: 2px; }
  .footer { background: #fff; border-radius: 8px; margin-top: 16px; padding: 20px 24px; }
  .footer h3 { font-size: 15px; color: #232F3E; margin-bottom: 12px; }

  @media (max-width: 640px) {
    .container { padding: 10px; }
    .header { padding: 16px; }
    .section, .card { padding: 16px; }
    .info-row { flex-direction: column; gap: 4px; }
  }
</style>
</head>
<body>
<div class="container">

  <!-- 头部 -->
  <div class="header">
    <h1>[产品名] — Listing 优化报告</h1>
    <div class="meta">ASIN: [ASIN] &nbsp;|&nbsp; 生成日期: [YYYY-MM-DD] &nbsp;|&nbsp; 站点: [amazon.com]</div>
  </div>

  <!-- 导航 -->
  <div class="nav">
    <button class="nav-btn active" onclick="switchPage('analysis')">分析报告</button>
    <button class="nav-btn" onclick="switchPage('output')">输出报告</button>
  </div>

  <!-- ============ Part 1: 分析报告 ============ -->
  <div id="page-analysis" class="page active">

    <!-- 基本信息 -->
    <div class="section">
      <h2>基本信息</h2>
      <div class="info-row">
        <div class="info-item"><strong>品牌调性：</strong>[品牌调性]</div>
        <div class="info-item"><strong>目标人群：</strong>[目标人群]</div>
        <div class="info-item"><strong>量化规格：</strong>[关键规格参数]</div>
      </div>
      <div style="margin-top:8px;"><strong>差异化方向：</strong>[差异化描述]</div>
    </div>

    <!-- 竞品关键词提取 -->
    <div class="section">
      <h2>竞品关键词提取</h2>
      <table>
        <tr><th>竞品</th><th>提取的关键词 / 名词短语</th></tr>
        <tr><td>[竞品1]</td><td><code>keyword1</code>, <code>keyword2</code>, ...</td></tr>
        <tr><td>[竞品2]</td><td><code>keyword1</code>, <code>keyword2</code>, ...</td></tr>
      </table>

      <h3>关键词交叉对比</h3>
      <table>
        <tr><th>类型</th><th>关键词</th><th>说明</th></tr>
        <tr>
          <td><span class="tag tag-red">竞品在用、你未列出</span></td>
          <td><code>keyword</code></td>
          <td>建议确认是否补入</td>
        </tr>
        <tr>
          <td><span class="tag tag-green">你有、竞品未覆盖</span></td>
          <td><code>keyword</code></td>
          <td>差异化入口，重点保留</td>
        </tr>
        <tr>
          <td><span class="tag tag-orange">所有竞品都在堆的通用词</span></td>
          <td><code>keyword</code></td>
          <td>需用差异化角度表达，不宜照搬</td>
        </tr>
      </table>
    </div>

    <!-- 买家痛点与场景洞察 -->
    <div class="section">
      <h2>买家痛点与场景洞察</h2>
      <h3>本品 Review 信号</h3>
      <div class="insight-box">
        <strong>痛点：</strong>[从 Review/Customers say 提取的痛点]<br>
        <strong>惊喜场景：</strong>[买家提到但 listing 未写的使用方式]<br>
        <strong>买家自然语言：</strong>[买家常用的描述词汇]
      </div>
      <h3>竞品 Review 信号</h3>
      <div class="insight-box">
        <strong>竞品差评主题：</strong>[竞品买家不满的主题 → 差异化切入点]
      </div>
    </div>

    <!-- 逐模块诊断 -->
    <div class="section">
      <h2>模块诊断</h2>

      <h3>标题 (Title)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始标题]</p>
      <!-- 如有问题 -->
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[对搜索/转化/理解的影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>
      <!-- 如无问题 -->
      <!-- <div class="issue-card good">
        <div class="issue-title">建议保持</div>
        <div class="issue-detail">标题已清晰回答买家第一问"这是什么"，品类身份和关键规格完整，无需调整</div>
      </div> -->

      <h3>五点描述 (Bullet Points)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始五点]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>

      <h3>长描述 (Product Description)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始描述，或"未提供"]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>

      <h3>后台搜索词 (Search Terms)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始搜索词，或"未提供"]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>
    </div>

  </div>

  <!-- ============ Part 2: 输出报告 ============ -->
  <div id="page-output" class="page">

    <!-- 标题 -->
    <div class="card">
      <div class="card-header">
        <h3>标题 (Title)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'title', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'title', 'highlight')">关键词标注版</button>
      </div>
      <div id="title-normal" class="tab-content active">
        <blockquote>[优化后标题]</blockquote>
      </div>
      <div id="title-highlight" class="tab-content">
        <blockquote>[带 <span class="highlight">高亮</span> 关键词的标题]</blockquote>
      </div>
    </div>

    <!-- 商品亮点 -->
    <div class="card">
      <div class="card-header">
        <h3>商品亮点 (Item Highlights)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'highlights', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'highlights', 'highlight')">关键词标注版</button>
      </div>
      <div id="highlights-normal" class="tab-content active">
        <blockquote>[优化后商品亮点内容]</blockquote>
      </div>
      <div id="highlights-highlight" class="tab-content">
        <blockquote>[带 <span class="highlight">高亮</span> 关键词的商品亮点]</blockquote>
      </div>
    </div>

    <!-- 五点 -->
    <div class="card">
      <div class="card-header">
        <h3>五点描述 (Bullet Points)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'bullets', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'bullets', 'highlight')">关键词标注版</button>
      </div>
      <div id="bullets-normal" class="tab-content active">
        <ul>
          <li>[Bullet 1]</li>
          <li>[Bullet 2]</li>
          <li>[Bullet 3]</li>
          <li>[Bullet 4]</li>
          <li>[Bullet 5]</li>
        </ul>
      </div>
      <div id="bullets-highlight" class="tab-content">
        <ul>
          <li>[带高亮的 Bullet 1]</li>
          ...
        </ul>
      </div>
    </div>

    <!-- 长描述 -->
    <div class="card">
      <div class="card-header">
        <h3>长描述 (Product Description)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'description', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'description', 'highlight')">关键词标注版</button>
      </div>
      <div id="description-normal" class="tab-content active">
        <p>[优化后长描述段落]</p>
      </div>
      <div id="description-highlight" class="tab-content">
        <p>[带高亮的长描述]</p>
      </div>
    </div>

    <!-- 搜索词 -->
    <div class="card">
      <div class="card-header">
        <h3>后台搜索词 (Search Terms)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'searchterms', 'normal')">完整新版</button>
      </div>
      <div id="searchterms-normal" class="tab-content active">
        <p><code>[搜索词内容]</code></p>
      </div>
    </div>

    <!-- 未埋入关键词 -->
    <div class="footer" id="unembedded-section">
      <h3>未埋入关键词</h3>
      <table id="unembedded-table">
        <tr><th>目标关键词</th><th>未埋入原因</th></tr>
        <tr><td>[关键词]</td><td>[原因]</td></tr>
      </table>
    </div>

  </div>

</div>

<script>
  // 顶部导航切换
  function switchPage(page) {
    document.querySelectorAll('.nav-btn').forEach(function(b) { b.classList.remove('active'); });
    document.querySelectorAll('.page').forEach(function(p) { p.classList.remove('active'); });
    event.target.classList.add('active');
    document.getElementById('page-' + page).classList.add('active');
  }

  // 输出报告内 Tab 切换
  function switchSubTab(btn, module, mode) {
    var card = btn.closest('.card');
    card.querySelectorAll('.sub-tab').forEach(function(t) { t.classList.remove('active'); });
    btn.classList.add('active');
    card.querySelectorAll('.tab-content').forEach(function(c) { c.classList.remove('active'); });
    card.querySelector('#' + module + '-' + mode).classList.add('active');
  }

  // 复制卡片当前可见内容
  function copyCardText(btn) {
    var card = btn.closest('.card');
    var active = card.querySelector('.tab-content.active');
    var text = active ? active.innerText.trim() : card.querySelector('.tab-content').innerText.trim();
    navigator.clipboard.writeText(text).then(function() {
      btn.textContent = '已复制!';
      btn.classList.add('copied');
      setTimeout(function() {
        btn.textContent = '复制';
        btn.classList.remove('copied');
      }, 1500);
    });
  }
</script>
</body>
</html>
```

**生成要求：**
- 将 `[...]` 占位符替换为实际内容
- 关键词标注版中目标关键词用 `<span class="highlight">关键词</span>` 包裹
- 模块诊断中，标注「建议保持」的模块使用 `class="issue-card good"` 样式，无问题的模块可简化为一行说明
- 文件命名：`[ASIN]-listing.html` 或 `[产品名缩写]-listing.html`
- 如某模块用户未提供，输出报告中该卡片显示"未提供"并隐藏复制按钮
- 未埋入关键词列表为空时，通过 CSS `display:none` 隐藏 `#unembedded-section`
- 竞品关键词提取如无竞品数据，该 section 标注"未提供竞品信息"

## URL 处理说明

当用户提供 Amazon URL：
1. 验证 URL 是否为有效的 Amazon 商品页面（`/dp/`、`/gp/product/` 路径）
2. 如 URL 为搜索结果页、类目页或其他非商品页，提示用户"链接无效，请提供商品详情页链接（包含 /dp/ASIN 的 URL）"
3. 有效 URL 用途：
   - 从中提取 ASIN 作为产品唯一标识
   - 根据 URL 站点（.com / .de / .co.jp 等）自动判断文案输出语言（见上方输出语言表）
4. **自动抓取：** 执行 `python fetch_listing_v2.py {ASIN} {marketplace}`（webclaw 浏览器指纹反检测），降级 `fetch_listing.py`，仍失败回退 bookmarklet 手动提取。
5. 后台 Search Terms 无法从任何方式获取，需用户手动提供

## Phase 4 后：用户反馈与修正

Phase 4 输出优化版后，主动询问用户是否需要调整：

- 用户无意见 → 该产品优化完成，进入下一个产品（如有）或结束
- 用户提出修改意见 → **先分析用户意见的合理性**：
  - 如果用户意见符合 `rules.md` 规范，直接采纳并更新
  - 如果用户意见与规范冲突（如"多堆几个关键词"），说明冲突原因并建议替代方案
  - 如果用户意见涉及产品事实（如"实际承重是 1500 磅不是 1200"），以用户为准
- 分析后输出修正版，再次确认

## 使用示例

**单个产品：**
> `/listing-optimizer`
> （粘贴 bookmarklet 提取的内容，或手动粘贴标题和五点）

**批量产品：**
> `/listing-optimizer`
> 产品1：（粘贴第一个产品的 listing 内容）
> 产品2：（粘贴第二个产品的 listing 内容）

**带竞品：**
> `/listing-optimizer`
> 本品 ASIN：B0XXX，竞品 ASIN：B0YYY, B0ZZZ
> （然后粘贴本品和竞品的 listing 内容）

## 注意事项

- 不在分析阶段就给出完整改写（保留到 Phase 4）
- 不保证搜索排名/AI 推荐/销量提升
- 不声称亚马逊内部算法权重
- 对不确定的改动，标注 `[建议确认]` 请用户判断
- 区分观察到的事实与建议，直接实用，使用卖家/运营者语言
