# Grommet Lever Press VOC 主报告（Phase 1-6）

> 生成标识：AI 高推理模型 · 数据拉取日 `2026-06-17` · 状态：**PASS** · 总量 `1680` · 负面(★1-2) `368`。
> tag_source：AI预标 2026-06-17 (高推理模型)，抽查12条 问题大类准确率100%、关键主题约75%；关键主题作次要信号，主用 kwcount 补强

## 降级声明
> 💬 **白话**：这里说明哪些结论能直接用、哪些还只是方向。没有页面图和视频时，运营表达不能当最终定稿。

缺 Q&A、目标 ASIN 完整 Listing 图、A+、视频、竞品页面图；页面表达类结论降级为方向，产品/任务失败结论仍按 PASS 使用。Phase 7（P1/P2/P3 机理细分）已完成，战略读出见 §3.5，逐条拆解见 `p1/p2/p3-analysis` 与 `voc_findings.json` 的 `subthemes`。

## 第一屏判断
> 💬 **白话**：一句话讲清用户花钱到底想买到什么；后面所有结论都从这句展开。

**核心 thesis：用户买的不是钳子，是“一个不可逆的安装结果”。** 用户要的是打干净孔、grommet 压平夹牢，之后不割布、不生锈、不松脱。

机会不是卷 pcs 数，也不是把标题写得更 heavy duty；机会是把买前不可判断的结果证据化：拍出来、测出来、写清边界。`magnet 106` 说明“对位辅助”不是小功能，而是安装任务链里的高频诉求。

## ①任务链
> 💬 **白话**：把用户从“想买”到“用坏换新”切成 6 步，定位每一步在哪里翻车。

| 阶段 | 用户要判断 | 买前看不见 | 失败后果 |
|---|---|---|---|
| 1 买前判断 | 尺寸/英制公制/材料边界/耐候/是否含 washer、孔刀、说明书 | 压合结果、材料边界、户外耐候 | 误买、过度期待、退货 |
| 2 收到核对 | 套装能否完成开孔、放 grommet、压合闭环 | 缺件、错件和说明书质量 | 缺 washer/孔刀/胶垫/说明导致首用阻断 |
| 3 开孔准备 | 是否能在目标材料打干净孔 | 切透边界和是否需要预开孔 | 材料撕裂、孔位返工 |
| 4 压合安装 | 上下模对齐、一次压平且不割布 | 同心度、磁吸强弱、卷边圆滑 | 偏位、割布、工具断裂、grommet 不牢 |
| 5 户外耐久 | 装完长期固定 | 雨淋后锈蚀和松脱 | 锈后污染材料、拆除重做 |
| 6 复购替换 | 补 grommet、换尺寸、换材质是否兼容 | 耗材补充链和售后响应 | 补货不兼容、价值感崩塌 |

## ②2×2象限
> 💬 **白话**：把问题分四格：哪些靠页面讲清就行，哪些必须改产品；决定交给运营还是产品开发。

|  | 结果成功 | 结果失败 |
|---|---|---|
| 买前可判断 | 成功基线：尺寸、配件清单、轻中材料边界清楚，用户按步骤完成 | 边界错配：heavy duty / one-step / rust-resistant 讲太满，用户拿去高风险材料 |
| 买前不可判断 | 表达机会：磁吸、练习步骤、预开孔条件有效，但藏在评论里 | 核心风险：压偏、割布、断裂、生锈、缺件，失败后材料已毁 |

## ③加权痛点榜
> 💬 **白话**：用户骂得最狠、对我们最有机会的差评点，按危害排序；全报告核心清单，每条带 DB 数字和带 ID 原话。

口径：下表 count/share_total/low_star_count/share_low_star 完全来自 `work/grommet-stats.json`；share 是风险浓度，不是市场占比。low-star 本轮按用户给定负面口径 ★1-2。

| ID | 问题大类 | count | share_total | low_star_count | share_low_star | 任务失败透镜 | 时效/补强 |
|---|---|---:|---:|---:|---:|---|---|
| P1 | 产品质量缺陷 | 266 | 15.8% | 184 | 50.0% | 4 压合安装 / 5 户外耐久：工具自身或压合结果失效。 | broke 总43；近12月30(70%)；近6月17；HAPDEN21 / zonglan10 / Preciva5；[仍活跃]；align 总38；近12月24(63%)；近6月14；zonglan8 / BIZOEPRO8 / HAPDEN7；[仍活跃] |
| P2 | 使用体验问题 | 255 | 15.2% | 49 | 13.3% | 3 开孔准备 / 4 压合安装：magnet 106 说明对位辅助是核心任务诉求。 | magnet 总106；近12月75(71%)；近6月37；HAPDEN24 / Preciva19 / zonglan17；[仍活跃]；cut through 总21；近12月15(71%)；近6月5；HAPDEN7 / BIZOEPRO5；[仍活跃]；instruction 总66；近12月46(70%)；近6月19；HAPDEN21 / SBGGRL14 / zonglan10；[仍活跃] |
| P3 | 材质问题 | 83 | 4.9% | 39 | 10.6% | 5 户外耐久：买前看不见材质真实耐候，失败后材料被锈迹牵连。 | rust 总74；近12月35(47%)；近6月15；HAPDEN33 / zonglan18 / BIZOEPRO12；[仍活跃] |
| P4 | 尺寸/规格偏差 | 50 | 3.0% | 22 | 6.0% | 1 买前判断 / 6 复购替换：买前相对可表达，规格表能直接降低退货。 | washer 总37；近12月16(43%)；近6月6；BIZOEPRO10 / HAPDEN8 / zonglan7；[仍活跃] |
| P5 | Listing描述不符 | 48 | 2.9% | 24 | 6.5% | 1 买前判断：最容易由文案制造差评，尤其 one-step/heavy-duty/rust-resistant。 | punch through 总23；近12月13(57%)；近6月6；HAPDEN7 / BIZOEPRO6 / Preciva5；[仍活跃]；cut through 总21；近12月15(71%)；近6月5；HAPDEN7 / BIZOEPRO5；[仍活跃]；rust 总74；近12月35(47%)；近6月15；HAPDEN33 / zonglan18 / BIZOEPRO12；[仍活跃] |
| P6 | 配件/数量问题 | 39 | 2.3% | 19 | 5.2% | 2 收到核对：不是小包装问题，而是套装能否独立完成任务。 | missing 总33；近12月20(61%)；近6月10；HAPDEN10 / zonglan7 / SBGGRL7；[仍活跃]；instruction 总66；近12月46(70%)；近6月19；HAPDEN21 / SBGGRL14 / zonglan10；[仍活跃]；washer 总37；近12月16(43%)；近6月6；BIZOEPRO10 / HAPDEN8 / zonglan7；[仍活跃] |
| P7 | 价格/性价比 | 19 | 1.1% | 16 | 4.3% | 6 复购替换：性价比不是便宜，是失败风险足够低。 | cheap 总50；近12月未单独分桶；结合 P1/P3/P5 仍视为活跃价值风险 |
| P8 | 包装/物流问题 | 11 | 0.7% | 8 | 2.2% | 2 收到核对：数量多的套件如果散包，用户会先怀疑二手/缺件。 | 样本少，按 L2 包装/QC 边界处理 |
| P9 | 安全性问题 | 10 | 0.6% | 6 | 1.6% | 4 压合安装：锐边/偏位对材料造成不可逆损坏。 | tore 总20；近12月8(40%)；近6月3；HAPDEN5 / zonglan4；[仍活跃] |
| P10 | 客服/售后问题 | 2 | 0.1% | 1 | 0.3% | 6 复购替换：样本很小，只作为说明书和售后闭环提醒。 | 样本小，仅作售后风险提示 |

### 带 ID 引文与边界

**P1 产品质量缺陷**
> “it doesn't hold the two sides of the grommet in alignment”  
> — `R1K6VVYOPRW2JZ` · ★1 · BIZOEPRO · B088TFV44F  
> 边界：只证明该评论的压合对齐失败，不证明所有 BIZOEPRO 批次。
> “The bottom piece snapped right off on its 4th grommet”  
> — `RKPHWMS12YRRB` · ★1 · zonglan · B0F9WFVB1M · 含图  
> 边界：只证明该评论的短期断裂，不证明材料牌号。

**P2 使用体验问题**
> “It works very well on lighter weight materials but will not punch my material”  
> — `RTPF4HSMITMCY` · ★1 · BIZOEPRO · B088TFV44F  
> 边界：只证明该材料边界下无法完成，不证明轻薄材料无效。
> “being magnetic makes it really easy to hold the grommets in place”  
> — `R14AZ152TFVYYA` · ★4 · zonglan · B0CTK984MG  
> 边界：这是正向驱动证据，不证明所有磁吸结构足够强。

**P3 材质问题**
> “the grommet will rust. For us after 1 rainy day”  
> — `R28HG9YR14NK2N` · ★1 · HAPDEN · B0972GJRSC  
> 边界：只证明该评论户外雨后锈蚀，不证明全部材质批次。
> “not even close to rust resistant, photos are from a month outside”  
> — `R3EN80TZJRKQKP` · ★2 · HAPDEN · B0972GJRSC · 含图  
> 边界：图片证据只证明该用户样本，不证明材质牌号。

**P4 尺寸/规格偏差**
> “The 1/2" grommets don't fit between the dies”  
> — `R3HWHSZ8L7OJK7` · ★1 · zonglan · B0F9WFVB1M · 含图  
> 边界：只证明该 ASIN/尺寸组合的适配失败，不证明所有 1/2 in 工具。
> “Giant bag of eyelets, but no washers were included”  
> — `R2PLHFBQYZDEN1` · ★1 · HAPDEN · B0972GJRSC  
> 边界：只证明该评论收到的 washer 缺失，不证明所有包装。

**P5 Listing描述不符**
> “It couldn't even go through velvet let alone 3 layers of leather”  
> — `R2LKLBIY64JODH` · ★1 · BIZOEPRO · B088TFV44F · 含图  
> 边界：只证明该宣称场景未达成，不证明所有皮革/velvet 都失败。
> “The next day all the grommets were rusted”  
> — `RVC0PYVFKQ88D` · ★1 · BIZOEPRO · B088TFV44F  
> 边界：只证明该用户由银色联想到不锈并发生锈蚀。

**P6 配件/数量问题**
> “Missing bottom piece of grommets, and no instructions”  
> — `R2IMM9N9M44DQH` · ★2 · HAPDEN · B0972GJRSC  
> 边界：只证明该评论缺件和无说明，不证明全部 SKU。
> “not including the hole punches in the box which are kinda important”  
> — `R3BHGIQVT6PC5J` · ★1 · SBGGRL · B0FCRPRFQT  
> 边界：只证明缺 hole punches 的闭环风险。

## ③.5 Phase 7 机理细分战略读出
> 💬 **白话**：痛点拆到机理后，一句话分清——哪些必须改产品、哪些靠文案/做图就能赢、该打谁。下游做图/Listing 直接照这个路由。

**P1 产品质量缺陷 266 ＝ 两个不同的问题**
- **Q3 压合对齐失效→grommet 松/两片不合：105（39%，低星73）** — 头号主战场，是同心度结构问题（HAPDEN38 / BIZOEPRO23 / zonglan17）。→ 产品修（自对中导向柱+公差）+ 做图正面回应，**最值得抢的硬楔子**。
- **Q6 开箱即坏/批次QC：90（34%，低星71）** — deal-killer，但本质是制造一致性，只能 QC 边界化（quality-tested，不承诺零缺陷），是**及格线不是卖点**。
- Q5 切不透 23（BIZOEPRO 重灾 11）· Q4 割破材料 22 · Q1 力臂断 20（低星16，几乎全差评）：切割边界 + 结构断裂 → 切透 claim 必须绑材料厚度条件。
- **判断**：P1 的 73% 是 Q3+Q6，别混为"质量差"——Q3 能赢、Q6 只能达标。

**P2 使用体验 255 ＝ 几乎全是体验摩擦，不是产品召回**
- U3 对孔繁琐 63（低星仅11）· U5 说明书 52 · U2 费力伤手 47 · **U1 磁吸弱 42（低星仅3）** · U4 需额外工具 29。
- 低星占比极低 → 这些是摩擦不是 deal-killer，靠步骤图+视频+说明书+Rufus QA 就能解，**不用改产品**。
- **U1 磁吸是正向驱动**：用户要磁吸、嫌它弱（zonglan 单面磁吸重灾12）→ **双面强磁吸是进攻型卖点**，不是防御。

**P3 材质 83 ＝ 直指品类老大 HAPDEN**
- **M1 户外生锈 27（33%）：HAPDEN 独占 16** — 印证 HAPDEN 镀铬非不锈钢（多尺寸款官方自写"建议室内用"）。→ **不锈钢耗材是有实证、直插 BSR#2 老大的攻击点**。
- M2 grommet 薄/软 24（29%）· M6 塑料件廉价 16（BIZOEPRO 塑料柄4）· M5 材质与描述不符 8（silver≠stainless）。
- **判断**：材质痛点 61% 在 grommet 本身（锈+薄），且锈的震中是品类老大。

**一句话给下游**
- **产品要真修的只有 3 件**：Q3 自对中、Q1/Q6 力臂强度+QC、M1 不锈钢耗材。
- **靠文案/做图就能赢**：P2 全部（步骤图/视频/磁吸演示）、M1 不锈钢对比图、M5 写清真实材质、Q3 正面演示。
- **打谁**：所有产品痛点的震中都是 **HAPDEN**（Q3:38 / Q6:37 / M1:16 / U5:18）——量最大(555)、正面率最低(47%)、镀铬会锈，**首要攻击目标**。
- 机器可读：已结构化进 `voc_findings.json` 的 `subthemes[].downstream` 路由 + `asin_subclass_matrix`。

## ④三直觉
> 💬 **白话**：跳出数据的三个综合判断；开会只记三句话就记这三句。

1. 这个类目的核心坑不是“不会用”，而是“失败后不可逆”：压偏、割布、断裂、生锈、缺件都会让项目材料已经受损。
2. `magnet 106` 把“对位辅助”推成任务链功能：磁吸不是装饰卖点，必须解释能吸什么、怎么居中、什么时候不适用。
3. 只卷数量会把差评延后到安装现场；更稳的机会是“耐候材质 + 对齐压合 + 材料边界 + 套装闭环 + 尺寸兼容链”。

## ⑤购买驱动
> 💬 **白话**：用户为什么买、好评夸什么＝市场及格线；每条标成立条件。

| 驱动 | Aspect | 成功条件 | 证据 |
|---|---|---|---|
| 现场原位安装，不用拆下大幅材料 | Functionality | 材料在适用厚度内，手持连续压合不会明显偏位 | `R2PAEZ58DSUBR6` |
| 磁吸/定位辅助降低对位难度 | Ease of use | 磁力足以固定上下件，且 brass/steel 材质差异写清 | `R14AZ152TFVYYA` |
| 轻中材料上快速完成，替代锤子/台式工具 | Ease of use | 页面明确轻中材料边界和练习步骤 | `R2B8JZLSZ8BO2D` |
| 说明清楚、配件多，降低第一次上手成本 | Value for money | 说明书和 washer/孔刀/尺寸清单真实齐全 | `R2CG3ZF0C5HT74` |

**D1 现场原位安装，不用拆下大幅材料**
> “This tool wore my hands out, but got the job done without extra labor”  
> — `R2PAEZ58DSUBR6` · ★4 · BIZOEPRO · B0G4HMGHJF  
> 边界：只证明 banner 修复场景可完成，不证明长时间连续作业不疲劳。

**D2 磁吸/定位辅助降低对位难度**
> “being magnetic makes it really easy to hold the grommets in place”  
> — `R14AZ152TFVYYA` · ★4 · zonglan · B0CTK984MG  
> 边界：正向磁吸证据，不证明所有 grommet 材质都能被吸住。

**D3 轻中材料上快速完成，替代锤子/台式工具**
> “The grommets went through easily”  
> — `R2B8JZLSZ8BO2D` · ★4 · HAPDEN · B0972GJRSC · 含图  
> 边界：只证明 shade cloth 场景有效，不证明厚 leather/canvas。

**D4 说明清楚、配件多，降低第一次上手成本**
> “Instructions are clear and easy to follow”  
> — `R2CG3ZF0C5HT74` · ★4 · HAPDEN · B0972GJRSC  
> 边界：好评也包含厚 web belt 边界，不能只摘正面。

## ⑥退货·落差·品牌
> 💬 **白话**：哪些问题严重到退货，竞品广告哪句吹破了，每家竞品弱在哪里。

Deal-killer：P1 产品质量缺陷、P3 生锈/材质、P5 claim 落差、P9 割布/锐边。强宣称全部进入 `pending_substantiation`，不上未证绝对词。

| 竞品宣称 | VOC实际 | review_id |
|---|---|---|
| one step / no need to punch holes | 厚料、shade sail、velvet/leather 场景存在切不透或需预开孔 | `RTPF4HSMITMCY`, `R2LKLBIY64JODH` |
| magnetic seat / any angle | 磁吸是高频驱动，但弱磁或材质不吸会导致偏位 | `R14AZ152TFVYYA`, `R2WTWVQ7FX8IB7`, `R2IRIKLMTJ2S2L` |
| heavy duty / upgraded | 存在短期断裂、弯曲、夹不紧和崩刃反馈 | `RKPHWMS12YRRB`, `R3PVCTJF2LJC4P`, `R18Y3EJOQU56KZ` |
| stainless / rust resistant / silver impression | rust 74，近12月47%，户外锈蚀仍活跃 | `R28HG9YR14NK2N`, `R3EN80TZJRKQKP`, `RVC0PYVFKQ88D` |

| 品牌 | n | 正面率 | 负面 | Top3缺陷 | 判断 |
|---|---:|---:|---:|---|---|
| HAPDEN | 555 | 47% | 155 | 产品质量缺陷 104；使用体验问题 77；材质问题 34 | 低正面率，主攻候选 |
| Preciva | 309 | 69% | 39 | 使用体验问题 40；产品质量缺陷 28；材质问题 14 | 相对正面，慎打 |
| zonglan | 260 | 47% | 67 | 使用体验问题 48；产品质量缺陷 45；尺寸/规格偏差 12 | 低正面率，主攻候选 |
| BIZOEPRO | 254 | 46% | 75 | 产品质量缺陷 59；使用体验问题 33；材质问题 15 | 低正面率，主攻候选 |
| SBGGRL | 134 | 64% | 14 | 使用体验问题 22；产品质量缺陷 12；配件/数量问题 9 | 相对正面，慎打 |
| ZAPSIFOU | 69 | 65% | 10 | 使用体验问题 11；产品质量缺陷 6；材质问题 3 | n<70，小样本谨慎 |
| ppkbbeb | 64 | 55% | 6 | 使用体验问题 17；产品质量缺陷 7；材质问题 3 | n<70，小样本谨慎 |
| VOLNEXLAB | 35 | 49% | 2 | 使用体验问题 7；产品质量缺陷 5；材质问题 3 | n<70，小样本谨慎 |

## ⑦Per-ASIN打哪条链接
> 💬 **白话**：竞争是和具体链接抢流量：主攻哪几条、避开哪几条。

| 分组 | ASIN | 品牌 | n | 正面率 | 负面 | 判断 |
|---|---|---|---:|---:|---:|---|
| 主攻/观察 | B0972GJRSC | HAPDEN | 325 | 43% | 125 | 主攻：最大量低正面，产品质量/使用体验/材质三类集中 |
| 主攻/观察 | B088TFV44F | BIZOEPRO | 175 | 44% | 75 | 主攻：压合、切透、材质与 claim 落差明显 |
| 主攻/观察 | B0FL76DTFR | HAPDEN | 60 | 28% | 0 | 观察主攻：低正面率但 stats 负面字段为0，保留口径边界 |
| 主攻/观察 | B0F9WFVB1M | zonglan | 47 | 0% | 47 | 疑似翻车批次，小样本但全负面，单独点名不外推 |
| 避开正面刚 | B0G12NWS95 | Preciva | 154 | 71% | 18 | 避开：正面率最高，别正面硬打 |
| 避开正面刚 | B0DTB4Y165 | ZAPSIFOU | 50 | 70% | 6 | 避开：样本不大但正面较刚 |
| 避开正面刚 | B0FCRPRFQT | SBGGRL | 129 | 67% | 9 | 避开：投诉少，适合作为基线 |

## ⑧算法对齐 Aspect/Rufus 买家问题
> 💬 **白话**：亚马逊算法视角：Customers say 对手在哪失分、Rufus 会替买家问什么，文案要提前答。

| Aspect | 对手失分 | 我方要赢 |
|---|---|---|
| Quality | P1, P3, P8, P9 | D4 |
| Durability | P1, P3, P7 | L2证据型表达 |
| Functionality | P1, P2, P4, P5 | D1, D3 |
| Ease of use | P2, P6, P10 | D2, D4 |
| Value for money | P6, P7 | D4 |

| Rufus 买家问题 | 回答方式 |
|---|---|
| Will these grommets rust outdoors? | P3 材质问题：只在材质证书/盐雾/户外实测后做条件化表达 |
| Can it punch through tarp, canvas, leather, or shade sail? | P2/P5：按材料和厚度列边界，说明是否需要预开孔 |
| Does the magnetic holder actually keep both halves aligned? | P2：展示磁吸对位步骤，说明 brass/non-magnetic 材料边界 |
| Are washers, hole punches, rubber pad, and instructions included? | P6：开箱清单逐项确认 |
| Which size grommets and dies fit this tool? | P4：尺寸兼容表、内径/外径/耗材补充链 |

## ⑨角色画像
> 💬 **白话**：买家是哪几类人，按“拿来干什么”分，不编年龄性别；选图、文案、广告时知道对谁说话。

| 任务角色 | 任务 | 买前不可判断 | 损失 | 证据 |
|---|---|---|---|---|
| 户外篷布/遮阳修复者 | 给 shade cover / gazebo / tarp 补孔加固 | 是否锈、能否切透、是否割布 | 装完生锈或孔边损坏，需要拆除重做 | `R28HG9YR14NK2N`, `R2B8JZLSZ8BO2D`, `RVC0PYVFKQ88D` |
| 船帆/重料使用者 | Sunbrella、Cordura、leather 等重料开孔 | 厚料边界和耐候材质 | 昂贵材料被锈蚀、撕裂或孔位失败 | `R20O1J727EO7GF`, `R2LKLBIY64JODH` |
| 横幅/活动搭建者 | banner、festival tapestries 快速加孔悬挂 | 连续多孔是否费手、是否稳定 | 现场耗时、手部疲劳、展示物撕裂 | `R2PAEZ58DSUBR6`, `R1FP6SVOPQI13H` |
| 皮革/服装/手工制作者 | corset/leather/craft 精确孔位 | 压合是否正、孔边是否干净 | 正式作品被毁或返工成本高 | `R2LKLBIY64JODH`, `R3539711XUPV56` |

## ⑨.5 人群画像（做图人群×场景）
> 💬 **白话**：把“谁在什么活里翻车、真正想要什么结果”讲清楚；做图时按场景和证据拍，不把高频痛点直接当画面。

> 口径：scale 为关键词组命中相对量，不是新的精确 DB 计数；身份/动机均按任务语境标为 [推断]。

### 帆布/重料缝制者

| 字段 | 内容 |
|---|---|
| scale | 命中112/低星20 [关键词组·相对量] |
| evidence_level | text-supported |
| 场景还原 | 做户外装备、帆布袋、船布/遮阳布、围裙或重料缝纫的人，在厚帆布多层料(canvas/Sunbrella/Cordura/webbing)上先定位、打孔，再压 grommet；评论往往写在孔打不透、压不牢，或昂贵成品装完后出现二次损坏时。 |
| 身份/动机 | [推断]半专业/重度DIY·处理工业级重料；材料贵、工时长，失败不是小瑕疵而是返工或报废。 |
| JTBD job | 厚/多层重料打干净孔、夹牢，不撕裂变形 |
| perfect_picture | 冲头穿透厚帆布剖面特写，能看到材料层数和孔边状态<br>孔口干净不毛边微距，旁边放未处理毛边样对比但不夸张<br>一摞重料成品，如帆布袋、船布小样、围裙或工具包，展示真实量级<br>条件化标注 up to [N] layers，并把材料类型、是否预开孔写成测试条件 |
| boundary | 层数是性能 claim，未实测用 [待PO确认] 占位；不得绝对化所有 canvas/leather/tarp 都能一次压穿。R20 只证明 5 layers Sunbrella 场景存在，不证明切透失败。 |

pain_now：
- P1：冲不透或切不净厚/多层材料，导致孔位返工、grommet 夹不牢。
    - `R2LKLBIY64JODH` · ★1 · BIZOEPRO：“It couldn't even go through velvet let alone 3 layers of leather like it claims to do.”
    - `R2HD80XR2YVCHZ` · ★2 · HAPDEN：“I also needed a good hole puncher and this could not even punch a hole through single layer regular waxed canvas let alone webbing or waterproof canvas.”
- P3：重料项目即使能压过，后续金属质量翻车也会毁掉昂贵成品。
    - `R20O1J727EO7GF` · ★1 · zonglan：“Was able to crimp a grommet through 5 layers of marine grade Sunbrella.”

### 皮具/手工匠人

| 字段 | 内容 |
|---|---|
| scale | 命中64/低星7 [关键词组·相对量] |
| evidence_level | text-supported |
| 场景还原 | 做皮带、包、钱包、束身衣或 cosplay/服装作品的手作者，在正式皮料或成衣上按孔位精确安装 grommet；他们写差评通常发生在工具断裂、皮料进不去、孔打不透或作品被毁之后。 |
| 身份/动机 | [推断]从靠手艺的专业皮匠到认真手作者；做正式作品，失败=毁贵料+返工。 |
| JTBD job | 皮料打位置精准、孔边干净的孔，不毁正在做的作品 |
| perfect_picture | 皮匠工坊桌面，旁边一排做好的皮带、包或皮革小件，用成品量级证明是正式作品场景<br>手在皮料上精准对孔，显示孔位标记、冲孔垫和 grommet 半片<br>孔边干净特写，能看见皮料边缘没有撕裂、毛边或压歪<br>工具结构结实感特写，如铰链、冲头、模具对齐面，不用“永不坏”文案 |
| boundary | 不绝对化 durable 或 professional-grade；用结构事实、材料边界和测试条件表达，避免暗示任何厚度皮料都适用。 |

pain_now：
- P1：工具耐用性和皮料兼容边界不稳，正式作品场景下容错极低。
    - `R2VWNE549VPG2V` · ★1 · zonglan：“I’ve been doing leather work for 15 years, this grommet setter is junk it broke after the 2nd use.”
    - `R2LKLBIY64JODH` · ★1 · BIZOEPRO：“It couldn't even go through velvet let alone 3 layers of leather like it claims to do.”
    - `R2ZGQDUAF0BY9R` · ★1 · zonglan：“Like it says - if the leather is even medium thick and/or it's a deep punch can't get it slid into the jaws.”

### 横幅/活动/标牌搭建者

| 字段 | 内容 |
|---|---|
| scale | 命中63/低星5 [关键词组·相对量] |
| evidence_level | text-supported |
| 场景还原 | 做定制横幅、活动布置、布标牌或工地围挡的人，需要在一大块材料上连续打一排孔，常常还要在现场悬挂；他们关注速度、孔距一致、成品不皱不毁。 |
| 身份/动机 | [推断]活动布置者/小商家；商用、批量、要快、现场。 |
| JTBD job | 横幅/标牌布快速打一排均匀孔，挂起整齐不撕裂 |
| perfect_picture | 横幅或布标牌边缘一排均匀孔，孔距用尺或淡标线说明 even spacing<br>挂起的成品，边缘平整、不撕裂、不皱成团<br>连续作业场景，手持工具沿横幅边缘移动，旁边有已完成孔列<br>条件化显示材料为 banner/fabric sign，避免把厚 tarp/heavy canvas 混作同一承诺 |
| boundary | 省力是相对体验，不夸张成“毫不费力”；R2PAEZ 是完成但费手的正向/边界证据，低星补充只证明个别 sign/backdrop 被毁风险。 |

pain_now：
- D1/P1：连续多孔会费手；薄布/标牌材料如果压坏，现场成品直接报废。
    - `R2PAEZ58DSUBR6` · ★4 · BIZOEPRO：“This tool wore my hands out, but got the job done without extra labor of taking down / rehanging.”
    - `R3OQ18GZKI5HPD` · ★5 · HAPDEN：“I used them for fabric signs and it will pucker when the fabric is so thin but not bad enough to work so great.”
    - `R3VVNJY89UYO0I` · ★1 · Preciva：“Messed up my sign.”

### 户外篷布/遮阳修复者

| 字段 | 内容 |
|---|---|
| scale | 命中229/低星26 [关键词组·相对量] |
| evidence_level | image-supported |
| 场景还原 | 房主或户外用户给 tarp、shade sail、gazebo、patio curtain、pool cover 等材料补孔加固，装好后长期暴露在日晒雨淋中；评论常在雨后锈蚀、锈迹污染或无法拆换时写下。 |
| 身份/动机 | [推断]实用型房主/DIY维修，偶尔修；目标是省下换整块篷布/遮阳布的钱和时间。 |
| JTBD job | 户外遮阳/篷布补孔加固，扛日晒雨淋 |
| perfect_picture | 户外 shade cloth/tarp/gazebo cover 边缘补孔加固现场，能看到绑绳或挂点受力<br>孔边加固特写，展示 grommet 夹住材料、周边没有撕裂<br>雨后/户外使用语境只作为场景背景，不出现 rustproof 承诺<br>如果要拍耐候，必须用测试标签和 [待PO确认] 材质/盐雾/雨淋条件 |
| boundary | 关键边界：我方铁质 grommet 会锈，做图避开 rust 承诺；此人群仅作最大流量背景/长尾，不做户外防锈 hero。VOC 忠实保留它，因为它是最大真实人群，下游做图避开。 |

pain_now：
- P3材质：户外场景下 grommet 生锈，污染或报废 tarp/shade/pool cover，且装上后很难无损替换。
    - `R166OJ3IN2ZJVZ` · ★2 · zonglan：“Have been on an outside banner for a month and are already rusting”
    - `RBZLKSO4L43NO` · ★1 · HAPDEN：“However, this was for a tarp going outside and after only a few days, all 30 grommets have rusted.”
    - `R1483Z03TSMG24` · ★2 · HAPDEN：“I wish they didn’t provide the rustable grommets at all so I wouldn’t have ruined my tarps.”

## ⑩视觉表达/拍图清单
> 💬 **白话**：给美工的拍图清单：拍什么特写、证明什么、不能吹什么（吹过头换差评退货）。

| 场景 | 拍什么 | 必须特写 | 证明什么 | 不要过度承诺 |
|---|---|---|---|---|
| 户外雨水/遮阳布 | 喷淋或户外放置后的 grommet 状态 | 表面、孔边和材料周边 | 材质/表面处理在特定测试条件下的耐候表现 | 不要写永久防锈、完全 rustproof |
| canvas/leather/tarp 厚料 | 标注层数和厚度的一压/预开孔流程 | 孔边、卷边、材料层数 | 适用材料边界和是否需要预开孔 | 不要承诺所有厚料都一压完成 |
| 磁吸对位 | 上下件被固定、居中、压合后不偏 | die、磁吸座、grommet 半片 | 对位辅助是任务链功能，不是装饰 | 不要说所有金属/所有角度都能吸住 |
| 套装开箱闭环 | washer、孔刀、胶垫、说明书、各尺寸 grommet | 组件名称与用途 | 收到即可完成任务 | 不要只堆 pcs 数、不讲用途 |
| 尺寸兼容链 | die 与 grommet 尺寸对照、替换耗材路径 | 尺寸标识、内径/外径 | 不误买、后续可补 | 不要写兼容所有 grommet |

图片证据样本（供做图边界参考）：
- `RHB1L0NB0W1FZ` · HAPDEN · B0972GJRSC · 工具两次后部件脱落/断裂证据 · 边界：单张图只证明该用户样本，不证明全部 HAPDEN。 · https://m.media-amazon.com/images/I/61c1ZjG58wL.jpg
- `R2IRIKLMTJ2S2L` · HAPDEN · B0972GJRSC · 磁吸偏位导致布料/项目损坏 · 边界：只证明偏位损坏结果，不证明全部磁吸方案不可行。 · https://m.media-amazon.com/images/I/81RSu2F9ZVL.jpg
- `R1BGB2V5TI5MBC` · HAPDEN · B0972GJRSC · 上下模不平行/不对齐后的压合失败 · 边界：只证明该工具样本的对齐问题。 · https://m.media-amazon.com/images/I/710JRVtGCZL.jpg
- `R2LKLBIY64JODH` · BIZOEPRO · B088TFV44F · one-step claim 在 velvet/leather 边界下失败 · 边界：只证明该材料/层数场景，不证明轻薄材料。 · https://m.media-amazon.com/images/I/713VGwkOAcL.jpg

## ⑪产品定义表
> 💬 **白话**：给产品开发的问题清单：评论证明了什么失败、产品该怎么定义、哪些必须打样才能拍板。

| 已验证失败 | 产品定义 | 评论能/不能定什么 | 下一步 |
|---|---|---|---|
| 压合偏位/工具断裂/夹不紧 | 同心度、公差、铰链强度、冲头硬度、循环压合寿命 | 评论能定失败结果，不能替代结构图和材料牌号 | 样品做同心度、偏压率、循环压合测试 |
| 户外生锈/廉价材质感 | grommet 材质、表面处理、盐雾/户外暴露测试 | 评论能定耐候风险，不能定 stainless 或 coating 成分 | PO 材质证书 + 盐雾/雨淋对比 |
| 切不透/厚料边界不清 | 适用材料清单、最大厚度、是否需要预开孔 | 不能承诺所有 tarp/canvas/leather | 按 shade cloth、tarp、canvas、leather 分材料测试 |
| 缺 washer/孔刀/说明书/尺寸不兼容 | 套装闭环清单、尺寸体系、耗材补充链 | 评论能证明闭环风险，不能决定最终 SKU 数量 | PO 清单、包装实拍、尺寸兼容表 |
| 锐边割布/毁项目 | 卷边圆滑度、边缘毛刺标准、练习片和说明流程 | 样本不大但后果不可逆 | 孔边显微/特写 + 不同材料破坏性测试 |

L2 pending_substantiation：rustproof/stainless/heavy duty/one-step/magnetic any angle 等强宣称，必须等材质证书、盐雾/户外、材料厚度、循环压合和视频实证。

## ⑫数据审计
> 💬 **白话**：查账区：每个数字怎么来的、账对没对上；证明报告没编数字。

| 校验项 | 结果 |
|---|---|
| 总评论 | 1680（全 US 市场） |
| 星级对账 | ★5 810 / ★4 337 / ★3 165 / ★2 129 / ★1 239 = 1680 ✓ |
| 情感口径 | 正面(★4-5) 1147；中性(★3) 165；负面(★1-2) 368 |
| 图片评论 | 160；负面图评 58 |
| readiness | PASS |
| tag_source | AI预标 2026-06-17 (高推理模型)，抽查12条 问题大类准确率100%、关键主题约75%；关键主题作次要信号，主用 kwcount 补强 |
| 数字来源 | `work/grommet-stats.json` / `work/grommet-backbone.txt` / `work/grommet-kwcount.txt` / `work/grommet-recency.txt` |
| 降级说明 | Q&A、目标 Listing 图、A+、视频未读；页面表达为方向，不是最终上架稿 |

痛点榜对账：

| 问题大类 | count | pct_total | neg_count | pct_neg |
|---|---:|---:|---:|---:|
| 产品质量缺陷 | 266 | 15.8% | 184 | 50.0% |
| 使用体验问题 | 255 | 15.2% | 49 | 13.3% |
| 材质问题 | 83 | 4.9% | 39 | 10.6% |
| 尺寸/规格偏差 | 50 | 3.0% | 22 | 6.0% |
| Listing描述不符 | 48 | 2.9% | 24 | 6.5% |
| 配件/数量问题 | 39 | 2.3% | 19 | 5.2% |
| 价格/性价比 | 19 | 1.1% | 16 | 4.3% |
| 包装/物流问题 | 11 | 0.7% | 8 | 2.2% |
| 安全性问题 | 10 | 0.6% | 6 | 1.6% |
| 客服/售后问题 | 2 | 0.1% | 1 | 0.3% |

## ⑬下游联动
> 💬 **白话**：报告之后给谁用：组套/文案/做图各拿走什么，三方共读 voc_findings.json 数字不打架。

| 下游 | 交接内容 |
|---|---|
| 组套 | 通用低风险硬楔子=耐候材质、压合对齐、开孔边界、套装闭环；主攻 B0972GJRSC / B088TFV44F / B0FL76DTFR，B0F9WFVB1M 单独点名小样本。 |
| Listing | 标题锚 outdoor repair/tarp/canvas；五点答 rust/cut/alignment/complete kit/size fit；所有强 claim 等 L2。 |
| 做图 | 证明型视觉优先：防锈、切透边界、磁吸对位、孔边不割、开箱闭环、尺寸兼容；竞品失败图只作边界参考。 |

## 下一步
> 💬 **白话**：现在能直接讨论产品机会；真正要上页面，还要补样品和 PO 证据。

先打开本轮 `outputs/grommet-lever-press/voc-analysis.html` 做 PM 评审；随后回填 L2：材质/盐雾测试、材料厚度测试、washer/孔刀/胶垫/说明书 PO 清单、尺寸兼容表和补充耗材路径。
