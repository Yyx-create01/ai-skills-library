# VOC HTML 报告设计模板（固化版 · 每次渲染必须遵守）

> 来源：grommet-lever-press v3.1 报告定稿的设计系统。生成 `voc-analysis.html` 时按本模板渲染；
> 不要每次重新发明样式。可参考的完整实现：`outputs/grommet-lever-press/voc-analysis.html`。

## 0. 两条硬规则（md 和 html 都适用）

1. **每个模块必须带"💬 白话"备注**：模块标题下一行，用一句大白话说清 ①这个模块在讲什么 ②看它有什么用（给没接触过 VOC 的同事看的）。html 用 `.plain` 样式块；md 用 `> 💬 **白话**：…` 引用行。白话内容见 §4 的固定文案表，新报告可微调措辞但不可省略。
2. **自包含单文件**：所有 CSS 内联在 `<style>`，零外部依赖（无 CDN 字体/JS），双击即开、可直接发飞书群。
3. **HTML 不得删减或合并报告板块**：HTML 是完整报告的视觉版，不是摘要版。不得为了页面短而把 `任务链+2×2`、`品牌+ASIN+产品定义`、`审计+下游` 等模块合并；也不得从 stickybar 里隐藏标准板块。证据弱时保留板块并写降级/边界，不删板块。

## 1. 设计令牌（直接复制进 `:root`）

```css
:root{
  --ink:#14181f; --ink2:#3d4554; --mut:#6b7280; --faint:#9aa3b2;
  --bg:#eef0f4; --card:#ffffff; --line:#e5e8ee; --line2:#d7dbe3;
  --blue:#2563eb; --blue-bg:#eff4ff; --blue-bd:#c7d7fe;     /* 洞察/框架/ID */
  --green:#16803c; --green-bg:#edfaf1; --green-bd:#b8e6c6;  /* PASS/驱动/正面 */
  --red:#b42318; --red-bg:#fdf1f0; --red-bd:#f5c6c0;        /* 痛点/风险/负面 */
  --amber:#b54708; --amber-bg:#fdf6ec; --amber-bd:#f3d9ad;  /* 降级/边界/新增 */
  --navy:#101828; --navy2:#1d2939;                          /* hero 头图 */
  --r:14px; --shadow:0 1px 2px rgba(16,24,40,.05),0 4px 16px rgba(16,24,40,.06);
}
```

颜色语义（与 SKILL.md 一致）：**红=缺陷/风险，绿=驱动/成功/PASS，琥珀=降级/边界/新增模块，蓝=洞察/框架**。

基础排版：`body` 字体 `-apple-system,"SF Pro SC","Segoe UI","PingFang SC","Microsoft YaHei",sans-serif`，13.5px / line-height 1.62，`.wrap` max-width 1120px 居中。

## 2. 页面骨架（按此顺序，缺一不可）

```
<div class="wrap">
  1. .hero       深色渐变头图：标题 + .ver 版本徽章 + 副标题(给谁看的) + .chip 元数据胶囊
                 (评论数/品牌数/数据源表/拉取与复核日期/防幻觉一句话)
  2. .status     绿色状态卡：.badge "状态：PASS ✓" + 白话一句 + 四行 grid
                 (数据体检 / 新鲜度 / 降级与风险 / 下一步)   ← 对应 SKILL.md 规则14
                 DEGRADED 用琥珀色系、FAIL 用红色系替换绿色
  3. .stickybar  吸顶导航栏(position:sticky;top:0)：报告名缩写 .ttl + 状态徽章 .st + .toc 胶囊目录
                 滚动到任意位置都钉在屏幕顶端，随时可点跳转；内含锚点跳到每个 .sec(#s0…#s12)
                 目录必须完整映射标准模块，不得只保留“判断/任务链/痛点/驱动/产品/审计”等压缩入口
  4. .deg        琥珀色降级声明条
  5. .thesis     第一屏判断：蓝色渐变大卡(含 .plain 白话)
  6. .sec ×N     每个分析模块一张卡片：
                 .sec-hd(.sec-no "§n" 编号章 + h2 标题) → .plain 白话 → 正文(表格/象限/引文卡)
                 🆕模块加 class="sec new"(左侧琥珀竖条, 编号章变琥珀)
  7. .foot       页脚：SSOT 指向 + 证据纪律重申
</div>
```

## 3. 组件样式要点

- **表格**：`border-collapse:separate` + 圆角 10px overflow hidden；表头浅灰 `#f4f6f9`；斑马纹 `#fafbfd`；只用横向分隔线；重点行 `tr.hl`（浅黄底）。
- **2×2 象限 `.q2`**：CSS grid `110px 1fr 1fr`，四格分别用 green/amber/blue/red 浅底+同系边框，圆角 10px，格内 `<b>` 块级标题。
- **引文卡 `.quotes`/`.qt`**：两列 grid；每卡＝来源行（痛点号 + `.id` 评论 ID 胶囊 + 星级 + 品牌）→ 原话（`em` 强调）→ `.bd` 证据边界（灰斜体小字）。**每条引文必须带 ID 与边界，无 ID 不上卡。**
- **`.id` 评论 ID**：等宽字体 + 蓝色胶囊底，全文统一。
- **ASIN 一律做成可点链接 `.asin`**：HTML 里任何出现 ASIN 号的地方（Per-ASIN 表、品牌缺陷地图、下游联动等）都包成 `<a class="asin" href="https://www.amazon.com/dp/{ASIN}" target="_blank" rel="noopener">{ASIN}</a>`，点开即跳亚马逊前台。站点按表的 `市场` 字段决定域名（US→amazon.com、UK→amazon.co.uk、DE→amazon.de…，默认 com）。样式：`.asin{font-family:ui-monospace,Menlo,monospace;color:var(--blue);text-decoration:none;border-bottom:1px dashed var(--blue-bd)} .asin:hover{border-bottom-style:solid}`。md 报告保持纯文本 ASIN（md 给人读/回表，不强制链接）。
- **标签 `.tag`**：胶囊形；`t-act` 绿=仍活跃，`t-uni` 蓝=通用痛点，`t-new` 琥珀=新增。
- **`.note`**：虚线边框浅底，放方法论备注/L2 清单。
- **吸顶导航 `.stickybar`**：`position:sticky;top:0;z-index:50` + 半透明白底 `rgba(255,255,255,.92)` + `backdrop-filter:blur(8px)`；配套 `html{scroll-behavior:smooth}` 和 `.sec,.thesis{scroll-margin-top:92px}`（锚点落点让出导航栏高度，标题不被挡）。状态徽章颜色随 `meta.status` 变。
- **响应式**：≤760px 时象限、引文卡、状态 grid 全部塌成单列。
- **打印**：`@media print` 去阴影、藏 toc、白底。

## 4. 各模块固定白话文案（可微调措辞，不可省略含义）

| 模块 | 白话备注（讲什么 + 有什么用） |
|---|---|
| 状态头 | 这份报告可不可信、数据新不新鲜，先看这格。PASS=数据量够、账对得上，结论可放心讨论 |
| 第一屏判断 | 一句话讲清用户花钱到底想买到什么；后面所有结论都从这句展开 |
| 任务链 | 把用户从"想买"到"用坏换新"切成 6 步，定位每一步在哪里翻车 |
| 2×2 象限 | 把问题分四格：哪些靠页面讲清就行（蓝）、哪些必须改产品（红）；决定交给运营还是产品开发 |
| 痛点榜 | 用户骂得最狠、对我们最有机会的差评点，按危害排序；全报告核心清单，每条带 DB 数字和带 ID 原话 |
| 三直觉 | 跳出数据的三个综合判断；开会只记三句话就记这三句 |
| 购买驱动 | 用户为什么买、好评夸什么＝市场及格线；每条标成立条件 |
| 退货·落差·品牌 | 哪些问题严重到退货（必须产品修）；竞品哪句广告吹破了；每家竞品弱在哪 |
| Per-ASIN | 竞争是和具体链接抢流量：主攻哪两条、避开哪两条 |
| 算法对齐(Aspect/Rufus) | 亚马逊算法视角：Customers say 对手在哪失分、Rufus 会替买家问什么，文案要提前答 |
| 角色画像 | 买家是哪几类人，按"拿来干什么"分，不编年龄性别；选图/文案/广告时知道对谁说话 |
| 视觉表达 | 给美工的拍图清单：拍什么特写、证明什么、不能吹什么（吹过头换差评退货） |
| 产品定义 | 给产品开发的问题清单：评论证明了什么失败、产品该怎么定义、哪些必须打样才能拍板 |
| 数据审计 | 查账区：每个数字怎么来的、账对没对上；证明报告没编数字 |
| 下游联动 | 报告之后给谁用：组套/文案/做图各拿走什么，三方共读 voc_findings.json 数字不打架 |

## 5. 渲染自检清单（输出 html 前过一遍）

- [ ] hero / status / stickybar / deg / thesis / sec×N / foot 全部在场，顺序正确
- [ ] 标准模块没有被删减或合并：第一屏判断、任务链、2×2、痛点榜、三直觉、购买驱动、退货·落差·品牌、Per-ASIN/打哪条链接、算法对齐(如报告包含)、角色画像/买家画像、视觉表达/拍图清单、产品定义、数据审计、下游联动
- [ ] stickybar 的目录锚点完整对应上述模块；不能只显示压缩后的 5-6 个入口
- [ ] 滚动到页面深处时 stickybar 仍钉在顶部、目录可点；锚点跳转后标题不被导航栏遮挡
- [ ] 每个模块有 💬 白话（html `.plain` + md `> 💬` 双侧一致）
- [ ] status 卡颜色与 `meta.status` 一致（PASS 绿 / DEGRADED 琥珀 / FAIL 红）
- [ ] 所有引文带 `.id` 评论 ID + `.bd` 证据边界
- [ ] 颜色只用令牌，不出现新的 hex 散值；🆕 模块用 `sec new`
- [ ] 单文件无外部依赖；浏览器打开排版无错位（有条件时截图自查）
