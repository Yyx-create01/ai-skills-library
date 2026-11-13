# Hanna 亚马逊广告课程：整体理解与蒸馏骨架

日期：2026-11-12。来源：用户已登录并授权处理的 Hanna 学院基础、中阶、高阶 44 节课程，约 17.5 小时。使用目的：接入日常亚马逊运营，形成可调用 Skills。

本骨架已由用户于2026-11-12明确确认“按这个骨架继续”。44节语音转写及阶段0逐段阅读均已完成，详见 READING_STATE.json 和各模块来源笔记；这不等于逐字人工校正或全画面转写。本文件保留阶段0理解，实际交付范围与验收状态见 coverage-audit.md 和 test-results.md。

## 内容元信息

- 类型：多讲者的亚马逊站内广告培训，包含概念、操作演示、经验规则和匿名客户故事。
- 讲者：页面明确标注高阶 Part 2 为 lingfei；基础第2课画面显示陈敏艳；部分中阶讲者自述 Stella。不能推断全套课程只有一个作者。
- 发布时间：未核实；资源路径中的日期不等于发布日期。基础第2课屏幕显示 2025-08-04，仅作为画面时间线索。
- 目录与来源：`COURSE_CATALOG.md`、`catalog.tsv`；原稿为 `transcripts/<课号>-sensevoice/transcript.md`，对应 JSON 保存精确时间戳。

## 一句话主旨

先以产品阶段、利润和市场空间确定广告目标，再依流量结构搭建测试架构，把测试产生的有效关键词与 ASIN 沉淀到可控的核心投放，并持续用报表调整成本、预算和增量。

## 六层骨架及关系

1. **目标与经营约束**：区分利润、订单增长、自然流量、份额、断货和促销等目标；先明确要优化什么。高阶 Part2 反复强调目标优先于广告技巧。
2. **流量与竞争判断**：从入口数、集中度、购买意向、基数判断市场；同时看产品差异、竞争位置和生命周期。它决定该集中抢核心词，还是广泛覆盖属性和中长尾。
3. **词库与投放架构**：正查/反查关键词、筛相关性、区分高低流量、匹配方式与广告位置；SKAG 用于需要单独控制预算和位置的核心词，而非所有词。
4. **RES → PER 闭环**：用受控预算探索，再把表现得到验证的词和 ASIN 迁移到核心投放；保护已有订单来源，保留后续探索。缩写已核对 advanced-2-01 30:40 画面：Research → Performance。
5. **报表诊断与成本优化**：统一周期和粒度，先加总原始量再计算比率；辨别无单浪费、样本不足、高贡献高成本和低成本增量，分别选择否词、竞价、预算迁移或补充投放。
6. **增长与异常复盘**：老品增量、新品推不动、自然单不增、转化下降、断货和大促使用不同分支；动作之后复核经营结果，不能只看 ACoS 单一指标。

前两层约束后三层，第六层将结果反馈到目标和架构。

## 核心命题与证据性质

- 同样的 ACoS 对不同毛利、阶段和增长目标含义不同；总利润不能仅由 ACoS 判断。
- 广告能否展现不仅取决于出价，课程也承认平台未公开全部公式；不输出竞价必胜或排名保证。
- 高低流量词混投可能使大词占用测试预算；分组的价值是可观测、可控制，而非追求活动数量。
- 高贡献的出单投放需要保护，迁移后先确认新投放有效，再逐步调整原来源。
- 无单不自动证明无效；点击样本、归因成熟度、相关性和测试成本都影响动作。
- 汇总报表必须保留分母；有单词频不能替代全量词根 CVR。
- 自然排名、广告位置与展示份额是不同指标；广告订单增长不保证自然订单或总利润增长。
- 课程案例主要是匿名转述或演示，缺少完整原始数据与对照组，适合说明方法，不足以承诺效果。

## 原书关键任务清单

| task_id | 任务及预期交付物 | 核心出处 | 重要性及依据 |
|---|---|---|---|
| T01 | 明确广告目标、阶段和约束，输出目标卡 | intermediate-08/09/14；advanced-2-02/03 | critical：目标错误会使所有优化方向失真 |
| T02 | 判断流量结构和同赛道竞争，输出条件化策略 | intermediate-06/07/11；advanced-1-04 | high：决定集中或分散投放 |
| T03 | 建词库并筛相关性、流量层级和属性，输出测试词池 | intermediate-10/19；advanced-3-01 | high：架构的输入来源 |
| T04 | 为新品搭建可控广告测试架构，输出活动、匹配、预算和观察计划 | basic-04/05；advanced-1-01；advanced-3-02/03 | high：从概念转为能执行的测试 |
| T05 | 实施 RES→PER 迁移并保护有效流量，输出迁移队列 | advanced-2-01 30:29–32:01；intermediate-19 | critical：贯穿测试与表现沉淀的主闭环 |
| T06 | 选择报告、周期和粒度并正确汇总，输出指标表与数据缺口 | basic-07/08/10；intermediate-12/13；advanced-1-03 | critical：避免平均比率、混口径和未成熟归因 |
| T07 | 按花费结构诊断并降低无效成本，输出优先级动作表 | intermediate-16/17；basic-09；advanced-4-02 | critical：日常高频运营任务 |
| T08 | 调整竞价、位置和预算，输出受约束实验及回滚条件 | basic-05；intermediate-18；advanced-1-03 | high：防止单位错误和伤及高贡献流量 |
| T09 | 估计合理目标和预算，输出假设、情景范围及盈利约束 | intermediate-15；advanced-1-01 22:40–24:43；advanced-4-01 | high：不能把情景估计当盈亏线或订单承诺 |
| T10 | 老品扩量和胜出词再投，输出增量优先级及观察指标 | intermediate-19；advanced-4-01 | high：增长必须与已有流量保护一起评估 |
| T11 | 评估自然排名/自然单目标，输出关键词试验和经营复盘 | intermediate-20；advanced-2-01 22:51–24:53；advanced-4-03 | high：避免将份额比或广告单视为增量因果 |
| T12 | 诊断断货、大促、CVR暴跌及新品推不动，输出分支处置清单 | intermediate-09；advanced-4-03 | high：异常场景不能照搬常规优化 |
| T13 | 基于流量相关性和产品事实改进 Listing，输出事实核验与内容建议 | basic-03；advanced-1-02 | medium：广告外竞争力会约束转化 |
| T14 | 区分关键词投放、商品定向、品牌防御与广告类型，输出选择理由 | basic-02；advanced-1-01；advanced-2-01 24:54–29:50 | medium：避免 SP/SB/SD 与计费/目标混淆 |

## 术语边界

- RES：课程定义的调研测试阶段，不等于所有广泛投放永远只能探索。
- PER：课程定义的性能优化阶段，核心是对有效流量加强控制；精确匹配本身不保证盈利。
- SKAG：课内指单词、单组、单活动；只用于需要独立预算和位置控制的核心词。
- HT/LT：相对高/低流量词；先导片 09:02–11:26 明确没有统一绝对分界。
- IDR：课程的反向泛化度概念，用于描述词下产品相似性；本次材料未给可重复计算的完整公式，不能由常识制造一个。
- PI：课内用购买份额/曝光份额衡量相对表现；它不是单用户购买概率、真实 CVR 或广告增量估计。
- TOS/PP/ROS：广告位置；不能与关键词自然排名混用。
- ACoS/TACoS/CVR/CPA：需保留分子、分母、归因和单位，各报告口径以实际列为准。

## 批判与适用限制

1. 课程将部分经验阈值（点击倍数、订单数、竞价步长、CTR、天数等）作为教学捷径，实际执行需结合目标、样本和归因；不编成平台标准。
2. 不同讲者对新品自动广告、SB/SD、中长尾优先级有差异；保留条件化路线和证据，不消除冲突制造唯一打法。
3. 已核对 intermediate-18 03:10 画面确写“新预算=过去7天广告花费×0.75”，但单位不完备；不把7天总花费直接当日预算。
4. basic-09 的混合 ACoS 口述算例存在数学疑问；advanced-1-03 的历史 CPC 分布拐点不能证明最优出价。这些单独进入待核查/不采纳清单。
5. “合理ACoS”用出单投放 CVR 和建议竞价推算，存在选择偏差；只能保留显式假设的情景估计，不能替代盈利边界。
6. 促销规则、字段、字符/字节限制、竞价上限和资格随站点和时间变化，本次不声称已独立核实为当前 Amazon 政策。
7. 自动转写可能误识英文缩写、数字和同音词；已抽查关键画面，但不声称已逐帧校对全课。

## 应用潜力和暂定产物

用户已于2026-11-13确认以 pack 方式交付：一个 Hanna 来源入口，六个按独立运营意图发现的技能，共15张能力卡。实际路径、评测及安装状态分别记录在 coverage-audit.md、test-results.md 和 installation-manifest.json。

优先级：报表/成本诊断 → 目标与测试架构 → RES/PER迁移和老品增量 → 词库与流量结构 → 异常场景；公式和专业词典按需作为能力卡或参考保留。不按44节课机械生成44个技能。

纯概念、匿名结果故事和缺乏可执行前提的阈值保留为参考。重要但不确定的公式单列待核查，不进入可自动执行的规则。


## 已确认交付范围

2026-11-13用户确认15张能力卡、六个独立亚马逊广告运营技能与一个总入口。以下参考不作为默认账户动作；原始音视频、整份ASR和审计表留在本地来源工程，不随技能安装。

## 参考候选逐项归档


### p009 · 匹配方式支持近似变体

summary：讲者称标点、介词和单复数一般不影响匹配，不必按每一单复数机械重复投。

参考记录（非自动执行指令）：

```yaml
id: p009
title: 匹配方式支持近似变体
type: rule
source_chapter: basic-04
source_time:
- 567.206
- 586.336
source_quote: 这里是三个匹配方式它的一个区别那这里的话需要注意的是这三个匹配方式它都会有一个标题啊标点符号介词数量单复数这些都是不会有它大的影响的这是什么意思呢比如说你是
  TABLE TABLE LAAPP 那它可能跑出来 TABLES LAP 或者是 TABLE LAPS
summary: 讲者称标点、介词和单复数一般不影响匹配，不必按每一单复数机械重复投。
tags:
- amazon-ads
- rule
task_ids:
- T03
- T14
inputs: 关键词,匹配模式,实际搜索词
formula: 无
units: 文本
output: 合并建议与例外
missing_conditions: 当时解释不等于当前所有广告类型的完整近似匹配规范
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p013 · Ad Rank公式未公开

summary：以链接权重和出价共同考虑展现，承认官方未公布全部公式。

参考记录（非自动执行指令）：

```yaml
id: p013
title: Ad Rank公式未公开
type: principle
source_chapter: basic-06
source_time:
- 345.248
- 360.0
source_quote: 官方这边也没有公布只能说你的链接整体的安 RACK 它的广告传重评分越高越有机会去获得这个广告展现的一个机会所在所以并不是说你出价越高就能够获得广告展现二是一个卖家如果说是
summary: 以链接权重和出价共同考虑展现，承认官方未公布全部公式。
tags:
- amazon-ads
- principle
task_ids:
- T08
inputs: 词下历史表现,出价,竞品
formula: 无
units: 混合指标
output: 证据与未知因素
missing_conditions: 不得制造固定系数或按评分预测展现
additional_sources:
- source_chapter: intermediate-03
  source_time:
  - 152.464
  - 160.416
  source_quote: 具体亚马逊有并没有进行公布只能说广告的质量分越高越有几率去赢得广告的
  note: Repeated statement merged into prior basic candidate; full lesson scanned.
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p035 · 入口数量经验分档

summary：500以上偏非标、300–500过渡、150/200以内偏标是原课参考。

参考记录（非自动执行指令）：

```yaml
id: p035
title: 入口数量经验分档
type: rule
source_chapter: intermediate-06
source_time:
- 224.528
- 240.0
source_quote: 我们如果说是高于五百个的那基本上这个类目是属于偏非标系的类目是属于磁入口比较多的如果说是处于三百到五百个那么它基本上处于标和非标之间的它可能是标品比较差异化
summary: 500以上偏非标、300–500过渡、150/200以内偏标是原课参考。
tags:
- amazon-ads
- rule
task_ids:
- T02
inputs: ABA核心词检索结果数
formula: 数量阈值分档
units: 关键词个数
output: 候选产品类型
missing_conditions: 不同章节150–500/300等边界不同，数据来源和周期决定数量
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p036 · 关键词排名断层比值

summary：原课后3词排名之和/前3词排名之和>3.5提示大词集中；亦可扩大到各5词。

参考记录（非自动执行指令）：

```yaml
id: p036
title: 关键词排名断层比值
type: calculation
source_chapter: intermediate-06
source_time:
- 314.95
- 317.946
source_quote: 你可以拿后面三个词的排名和
summary: 原课后3词排名之和/前3词排名之和>3.5提示大词集中；亦可扩大到各5词。
tags:
- amazon-ads
- calculation
task_ids:
- T02
inputs: 有序相关词排名
formula: sum(rank[4:6])/sum(rank[1:3])
units: 无量纲排名比
output: 集中度经验提示
missing_conditions: 排名不是流量，3.5非份额倍数；词集合/排序需明确
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p037 · 实际搜索量断层提示

summary：另以头部3词搜索量是后面词约3倍提示断层。

参考记录（非自动执行指令）：

```yaml
id: p037
title: 实际搜索量断层提示
type: calculation
source_chapter: intermediate-06
source_time:
- 371.046
- 390.65
source_quote: 此外的话呢你也可以用流量去除那通过一些插件其实能够看到目前内幕的一些流量或者是你用商机探测器也能够看到前面关键词的大概的一些搜索流量你用搜索流量去除前面三个词的搜索流量如果说是后面几个词的搜索流量的三倍以上那基本上说明了产品其实有明显的一个流量断层了
summary: 另以头部3词搜索量是后面词约3倍提示断层。
tags:
- amazon-ads
- calculation
task_ids:
- T02
inputs: 头部/后段搜索量
formula: sum(head_volume)/sum(next_volume)>3（例）
units: 搜索量比
output: 搜索量集中提示
missing_conditions: 后面几个词数量及覆盖需统一，不能与排名比混用
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p038 · 购买份额与壁垒阈值

summary：点击前三ASIN购买份额合计35%以上被称垄断，投放前看自身机会。

参考记录（非自动执行指令）：

```yaml
id: p038
title: 购买份额与壁垒阈值
type: rule
source_chapter: intermediate-07
source_time:
- 300.0
- 309.018
source_quote: 转化份额如果说是高于百分之三十五以上的基本上这个词已经是相对来说比较垄断的这个类目了那你去投的时候你会发现
summary: 点击前三ASIN购买份额合计35%以上被称垄断，投放前看自身机会。
tags:
- amazon-ads
- rule
task_ids:
- T02
- T03
inputs: ABA点击前三ASIN购买份额
formula: sum(top3_purchase_share)>35%（经验）
units: 比率
output: 竞争壁垒提示
missing_conditions: 不证明真实类目CVR或禁止投放，后课高份额意图强的观点需并存
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p042 · 位置CTR经验基线

summary：TOS约3–3.5%、PP约0.4%以上是原课经验正常值。

参考记录（非自动执行指令）：

```yaml
id: p042
title: 位置CTR经验基线
type: rule
source_chapter: intermediate-08
source_time:
- 278.086
- 291.546
source_quote: 点击率如果说首页首位我们一般的话是如果说首页首位加完一价啊或者是首页首位整体的话点击率一般是相对来说比较高的啊基本上会在百分之三及以上百分之三点五及以上
summary: TOS约3–3.5%、PP约0.4%以上是原课经验正常值。
tags:
- amazon-ads
- rule
task_ids:
- T04
- T06
inputs: 位置曝光点击
formula: CTR=clicks/impressions
units: 百分比
output: 比较提示
missing_conditions: 非所有类目/设备/广告类型通用标准
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p067 · vCPM可见曝光与成本口径

summary：课内图片至少50%展示1秒、视频50%展示2秒计可见曝光，按千次可见曝光计费。

参考记录（非自动执行指令）：

```yaml
id: p067
title: vCPM可见曝光与成本口径
type: calculation
source_chapter: advanced-1-01
source_time:
- 2261.03
- 2280.0
source_quote: 然后 V C P M 的话这里面基本上 S D 它其实也有 VC P M 然后这个 V C P M 的话官方的给了一个解释它就是一个亲字曝光收费啊亲字曝光收费但是呢它这个曝光是属于就是如果是普遍的话它至少也是要要至少百分之五十展现在用户面
summary: 课内图片至少50%展示1秒、视频50%展示2秒计可见曝光，按千次可见曝光计费。
tags:
- amazon-ads
- calculation
task_ids:
- T06
- T14
inputs: vCPM、可见曝光数v
formula: cost=vCPM×v/1000
units: 货币/千次可见曝光；货币
output: 可见曝光成本估算
missing_conditions: 资格/可见标准以当前站点规则为准；不能用普通展示次数替代
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p083 · 购买商品报告比较推广与其他SKU

summary：按广告ASIN与购买ASIN汇总其他SKU订单/销量/销售；课称其他订单超70%可替换、超30%可补投。

参考记录（非自动执行指令）：

```yaml
id: p083
title: 购买商品报告比较推广与其他SKU
type: calculation
source_chapter: advanced-1-03
source_time:
- 3962.566
- 3975.856
source_quote: 然后我们做透视的话行选择广告 AN 和已购买的 AEN 列的话去选择对应的其他 S Q 订单量其他 S Q 销量和其他有销售额那我们这个呃分析的点是
summary: 按广告ASIN与购买ASIN汇总其他SKU订单/销量/销售；课称其他订单超70%可替换、超30%可补投。
tags:
- amazon-ads
- calculation
task_ids:
- T14
- T06
inputs: 推广ASIN订单、其他ASIN订单、销量、销售额
formula: 原课阈值70%/30%分母不清
units: 订单与件数须区分
output: 交叉购买与变体测试候选
missing_conditions: 不能直接替换功劳来源；阈值相对推广订单还是总归因订单需核实
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p084 · 商机探测器估算关键词CVR

summary：词订单≈搜索量×搜索转化率；市场点击≈商品点击合计/商品点击份额合计；词点击≈市场点击×词点击份额；两者相除。

参考记录（非自动执行指令）：

```yaml
id: p084
title: 商机探测器估算关键词CVR
type: calculation
source_chapter: advanced-1-04
source_time:
- 667.782
- 687.376
source_quote: 那首先是对于关键词的单量来进行计算那关键词的单量呢这里提供两个数据一个是这个关键词的整体的搜索量然后以及第二个点是这个关键词整体的搜索转化率那我们对它进行一定的乘啊相乘那么就可以大概得到一个这个关键词下面的单量是多少
summary: 词订单≈搜索量×搜索转化率；市场点击≈商品点击合计/商品点击份额合计；词点击≈市场点击×词点击份额；两者相除。
tags:
- amazon-ads
- calculation
task_ids:
- T06
- T09
inputs: 同周期同细分市场搜索量Q、搜索转化率r、商品点击c和份额s、词点击份额k
formula: CVR_est=(Q×r)/[(Σc/Σs)×k]
units: 订单/点击；份额小数
output: 市场CVR情景估计
missing_conditions: 页面定义与抽样分母须一致；搜索转化率不直接等于点击CVR，估值非真实基准
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p087 · 购买意向结合头部点击购买份额

summary：头部点击与购买份额集中是较标/意向明确线索；点击高购买低需看用户比较/跳转链路。

参考记录（非自动执行指令）：

```yaml
id: p087
title: 购买意向结合头部点击购买份额
type: rule
source_chapter: advanced-1-04
source_time:
- 2160.0
- 2171.344
source_quote: 判断因素吧可能叫做就是首先第一个点就是我们去聊的点就是在于说呃观察某一个关键词整体的点击跟转化的份额那
summary: 头部点击与购买份额集中是较标/意向明确线索；点击高购买低需看用户比较/跳转链路。
tags:
- amazon-ads
- rule
task_ids:
- T02
inputs: 同词头部点击份额、购买份额、可比产品
formula: 无
units: 比例
output: 词级意向与架构提示
missing_conditions: 份额高不直接等于个体CVR；品牌词和流量污染例外，不能机械卡位
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p090 · TP与LR竞品三项对比筛法

summary：价格/rating/review三项至少两项优或劣，标TP/LR；结合高低客单价调整关注权重。

参考记录（非自动执行指令）：

```yaml
id: p090
title: TP与LR竞品三项对比筛法
type: checklist
source_chapter: advanced-2-01
source_time:
- 1633.088
- 1651.28
source_quote: AEN 同话的话我们会有个指标叫 T P 和 L R T P 的话它是 TOP PERFORMER 的它的一个一个缩写它的意思是表现比我们好的
  AEN 表现比我好是哪方面比较好呢指的是 RATING REVIEW 或者 PRICE 或者价格它的三者有其码比我们好的 AENT
summary: 价格/rating/review三项至少两项优或劣，标TP/LR；结合高低客单价调整关注权重。
tags:
- amazon-ads
- checklist
task_ids:
- T02
- T14
inputs: 同赛道ASIN价格、评分、评论
formula: 至少2/3项相对优劣
units: 货币、星级、评论数
output: ASIN分层测试池
missing_conditions: 价格高低对买家并非线性优势；±20%与2/3经验需保留条件
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p091 · 类目进攻防守与自投

summary：进攻测试价格更高评分更低的同赛道；防守可筛自品牌/近价位，但需计成本。

参考记录（非自动执行指令）：

```yaml
id: p091
title: 类目进攻防守与自投
type: rule
source_chapter: advanced-2-01
source_time:
- 1740.0
- 1751.504
source_quote: 那进攻型的话呢就是价格比我高的心级比我低的了类目里面的一些劣势的一些 AEN那就是因为我们比他们表现比较好所以的话我们就是进攻他们直接去投放他们
summary: 进攻测试价格更高评分更低的同赛道；防守可筛自品牌/近价位，但需计成本。
tags:
- amazon-ads
- rule
task_ids:
- T14
inputs: 品牌、价格、rating、实际广告表现
formula: 无
units: 无
output: 商品定向理由和预算
missing_conditions: 自投并非必有增量；“老品一定要自投”强断言保留参考
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p095 · 按词界定标与非标

summary：购买型关键词产品形态较固定，浏览词产品类型较泛；同一类目可能两者并存，精准/SKAG只用于匹配目标。

参考记录（非自动执行指令）：

```yaml
id: p095
title: 按词界定标与非标
type: rule
source_chapter: advanced-2-02
source_time:
- 1314.086
- 1320.0
source_quote: 我是按照怎么分类呢我是按照关键词的流量分类的就是关键词它有标和非标性流量
summary: 购买型关键词产品形态较固定，浏览词产品类型较泛；同一类目可能两者并存，精准/SKAG只用于匹配目标。
tags:
- amazon-ads
- rule
task_ids:
- T02
inputs: 关键词下实际产品类型与相关性、IDR如可得
formula: IDR无完整公开可复算公式
units: 无
output: 词级流量分类
missing_conditions: 不能自行编IDR数值；高IDR并不保证自然单增长或广告可完全撤掉
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p099 · 黄金类目先核回本周期和先发优势

summary：高意向、少入口、断层市场可能有头部效应；已形成优势时，中尾部挑战需算回本，不能盲目砸广告。

参考记录（非自动执行指令）：

```yaml
id: p099
title: 黄金类目先核回本周期和先发优势
type: rule
source_chapter: advanced-2-03
source_time:
- 928.806
- 936.058
source_quote: 那我再问一个问题就是不是不可以从战略的角度来说从策略的角度来说我们是可以的
summary: 高意向、少入口、断层市场可能有头部效应；已形成优势时，中尾部挑战需算回本，不能盲目砸广告。
tags:
- amazon-ads
- rule
task_ids:
- T01
- T02
inputs: 核心词相关性、流量结构、份额、价格评论、资源和回本期
formula: 课内IDR65–70、份额15–20%为经验
units: 无量纲；比例
output: 经营可行性与投放上限
missing_conditions: 匿名案例无法证明垄断/必可撤广告；长期竞争和产品革新会改变结构
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p100 · 广告管理投入与目标量级平衡

summary：小单量目标保守少活动、低向高测试，更多精力放产品；稳量试探增加RES/PER；头部额外保护核心自然关联词。

参考记录（非自动执行指令）：

```yaml
id: p100
title: 广告管理投入与目标量级平衡
type: rule
source_chapter: advanced-2-03
source_time:
- 2355.552
- 2371.216
source_quote: 那对于这样的卖家呢来说的话他最终要求的广告订单量的诉求并不是很大或者在产品本身的一个基因并不能够去做那么浅那这类卖家可能的话月广告单量就大概是在十单或者十单以下
summary: 小单量目标保守少活动、低向高测试，更多精力放产品；稳量试探增加RES/PER；头部额外保护核心自然关联词。
tags:
- amazon-ads
- rule
task_ids:
- T01
- T04
inputs: 目标日广告订单、现有位置、预算、管理成本
formula: 课内A≤10/B10–25/C≥25与小类30–50为示意
units: 订单/日
output: 简/中/精细架构和管理节奏
missing_conditions: 口述一处月订单与后文日订单冲突；自然贡献不能只按日单阈值推断
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p105 · IDR和属性相关性随季节变化

summary：同词在冬季可能偏向加绒属性，购买习惯改变影响泛化度；需定期重新核词与产品的属性关系。

参考记录（非自动执行指令）：

```yaml
id: p105
title: IDR和属性相关性随季节变化
type: rule
source_chapter: advanced-2-04
source_time:
- 1490.406
- 1500.0
source_quote: 注意了 I D安 分数的话它是会随着一个关键词流量的一个波动性包括他用户的购买习惯跟季节所产生变化的
summary: 同词在冬季可能偏向加绒属性，购买习惯改变影响泛化度；需定期重新核词与产品的属性关系。
tags:
- amazon-ads
- rule
task_ids:
- T02
- T03
inputs: 季节、前台属性、实际词表现、同周期数据
formula: 无
units: 无
output: 词池更新与复核记录
missing_conditions: 课程未提供IDR公式，不能从一次截图断言永久高低
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p110 · 前台相关性与集中阈值

summary：首10或首页至少一半同形态近价可作相关性线索；单ASIN购买份额20%或前三35%提示头部集中。

参考记录（非自动执行指令）：

```yaml
id: p110
title: 前台相关性与集中阈值
type: rule
source_chapter: advanced-3-01
source_time:
- 671.488
- 688.602
source_quote: 跑去亚马逊前台搜索在搜索结果界面如果在前是个自然位或者在第一页的自然位里面有一半都是跟你长得差不多的产品那我们会定义为它是同赛道产品那这个词就是我的相关的关念词
summary: 首10或首页至少一半同形态近价可作相关性线索；单ASIN购买份额20%或前三35%提示头部集中。
tags:
- amazon-ads
- rule
task_ids:
- T02
- T03
inputs: 同词前台可比产品、购买份额
formula: 课内单≥20%或Top3≥35%
units: 比例
output: 相关性/集中度标记
missing_conditions: 经验阈值；头部集中不等于禁投，必需大词可受控测试
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p117 · 预算优先级和架构比例仅参考

summary：新品课列SP Exact10/Phrase7/Sub8/Category6、SBV Exact7/Phrase5；标品关键词/ASIN7:3，非标关键词/ASIN/自动4:3:3。

参考记录（非自动执行指令）：

```yaml
id: p117
title: 预算优先级和架构比例仅参考
type: rule
source_chapter: advanced-3-03
source_time:
- 219.59
- 235.002
source_quote: 后再到预算优先级别的一个建议这里面的话就是新品预算分配建议参考可以参考一下我们呢可以按照我们打所打的广告的一个类型去做一个预算优先分配的一个级别然后十级的话是为最优先的
summary: 新品课列SP Exact10/Phrase7/Sub8/Category6、SBV Exact7/Phrase5；标品关键词/ASIN7:3，非标关键词/ASIN/自动4:3:3。
tags:
- amazon-ads
- rule
task_ids:
- T04
- T14
inputs: 相关词/ASIN、可用类型、预算、目标
formula: 课内比例优先级为示意
units: 比例
output: 可解释的类型分配
missing_conditions: 讲者路线不同，不能硬套；$50分界、3–5词和匹配优先均应适应样本
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### p123 · 预算比例模板需识别分母

summary：课内SP核心30–40%、TOS型30%、词组20–30%、长尾10–20%；另有SB/SD内部分配表。

参考记录（非自动执行指令）：

```yaml
id: p123
title: 预算比例模板需识别分母
type: calculation
source_chapter: advanced-4-01
source_time:
- 1313.894
- 1320.0
source_quote: 然后预算比例的话如果说流量入口偏少的话你这个预算的比例可以比较高一点
summary: 课内SP核心30–40%、TOS型30%、词组20–30%、长尾10–20%；另有SB/SD内部分配表。
tags:
- amazon-ads
- calculation
task_ids:
- T09
- T10
inputs: SP内部预算、非SP内部预算、总预算
formula: 不直接将跨表百分比相加
units: 比例；货币/日
output: 分母明确且合计100%的预算情景
missing_conditions: 原课多个模板分母可能不同/比例合计可超100，必须先核表头；1.2bid等经验非固定规则
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c01 · 新品$2与老品$1.8的竞价比较

summary：两个卖家投同词同匹配；A新品无销量评价出$2，B老品有积累出$1.8。讲者用此说明更高出价不保证获展现。

outcome：假设B更可能获展现；没有真实拍卖日志或实测结果。

参考记录（非自动执行指令）：

```yaml
id: c01
title: 新品$2与老品$1.8的竞价比较
type: case
example_kind: worked_example
source_chapter: basic-01 00:04:42–00:06:02
source_url: https://app.hannalink.com/academy/20250806/亚马逊流量的认识.mp4
source_quote: 有很多个卖家他都卖这个产品他可能都在后台创建了对于这个关键词的一个投放比如说 A 卖家他投了这个词他们俩他投他给的进价是两美金但是呢 A
  卖家它是一个新品他没有任何的销量
source_quote_timestamp: 00:05:00–00:05:17
chunk_id: ck-c3e58429ac27
summary: 两个卖家投同词同匹配；A新品无销量评价出$2，B老品有积累出$1.8。讲者用此说明更高出价不保证获展现。
bound_to:
- 竞价与产品竞争力共同影响展现
outcome: 假设B更可能获展现；没有真实拍卖日志或实测结果。
limitations: 不能据此预测Ad Rank、真实扣费或胜率；平台公式未公开。
task_ids:
- T04
- T08
tags:
- case
- basic
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c02 · 底价与广告位溢价的演算

summary：底价$1；已复核画面TOS+50%、商品页+25%。在课内给定动态上限下，TOS示例最高$3，商品页约$1.875，其余约$1.5。

outcome：给出理论竞价上界演算，未给真实CPC/销售结果。

参考记录（非自动执行指令）：

```yaml
id: c02
title: 底价与广告位溢价的演算
type: case
example_kind: worked_example
source_chapter: basic-05 00:04:34–00:05:53
source_url: https://app.hannalink.com/academy/20250806/竞价策略及广告位置.mp4
source_quote: 比如说你的基本出价是一美金
source_quote_timestamp: 00:04:44–00:04:47
chunk_id: ck-5161055b242b
summary: 底价$1；已复核画面TOS+50%、商品页+25%。在课内给定动态上限下，TOS示例最高$3，商品页约$1.875，其余约$1.5。
bound_to:
- 底价、位置溢价和动态竞价联合核算
outcome: 给出理论竞价上界演算，未给真实CPC/销售结果。
limitations: ASR把50%写为1.5%，画面核查见SOURCE_REVIEW_NOTES；课程时点的动态上限不保证当前适用。这里只是上界，非实际扣费。
task_ids:
- T08
tags:
- case
- basic
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c04 · 目标25%的四象限表格示例

summary：以目标ACoS25%和平均出单点击约10为界，将无单高/低点击、有单高/低ACoS分成四类。表中某些点击/花费ASR不清，不能逐格复算。

outcome：演示如何分类并确定优化先后；未给实施后的经营结果。

参考记录（非自动执行指令）：

```yaml
id: c04
title: 目标25%的四象限表格示例
type: case
example_kind: worked_example
source_chapter: intermediate-16 00:10:18–00:12:28
source_url: https://app.hannalink.com/academy/20250806/投放层级的花费结构优化方法.mp4
source_quote: 然后呢我们给大家举几个具体的例子比如说我们目前的广告目标一 COLOSE 是百分之二十五那平均出单点击数是百分之十对应的下面有这几个广告活动那他们划分成高点击不出单就是广
source_quote_timestamp: 00:10:18–00:10:36
chunk_id: ck-43796eefcd09
summary: 以目标ACoS25%和平均出单点击约10为界，将无单高/低点击、有单高/低ACoS分成四类。表中某些点击/花费ASR不清，不能逐格复算。
bound_to:
- 有单按ACoS、无单按点击测试量分流
outcome: 演示如何分类并确定优化先后；未给实施后的经营结果。
limitations: 1/CVR只是期望出单点击；等于边界如何分类及部分数值需核图。不能宣称超10点击无单即无效。
task_ids:
- T07
tags:
- case
- intermediate
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c05 · STRINGLIGHT词根扩展与OUTDOOR 210单

summary：STRINGLIGHT作为产品词根；从正查/反查去重词池选相关属性，再从搜索词报告找到OUTDOOR词根过去30天贡献210单，作为再投/组合线索。

outcome：得到词根候选与人造组合路径；没有后续投放效果。

参考记录（非自动执行指令）：

```yaml
id: c05
title: STRINGLIGHT词根扩展与OUTDOOR 210单
type: case
example_kind: worked_example
source_chapter: intermediate-19 00:08:00–00:13:39
source_url: https://app.hannalink.com/academy/20250806/常见的广告优化目标-增加订单.mp4
source_quote: 那我们就可以看到这个带 OUTDOR 的这个词根在过去三十天里面因为我这个下的是过去三十天的客户数报告在过去三十天中一共给我们贡献了二百一十单的这个一个单量那相对来说这个词根的话我们肯定是要保留下来的因为带这个属性的词根的词
source_quote_timestamp: 00:12:36–00:12:56
chunk_id: ck-a12dafe73a83
summary: STRINGLIGHT作为产品词根；从正查/反查去重词池选相关属性，再从搜索词报告找到OUTDOOR词根过去30天贡献210单，作为再投/组合线索。
bound_to:
- 必要词根、市场词根与自有表现词根组合
outcome: 得到词根候选与人造组合路径；没有后续投放效果。
limitations: 订单多不等于CVR高。原流程先删零单词做词频，不能用幸存词频取代全量点击分母或词根转化验证。
task_ids:
- T03
- T10
tags:
- case
- intermediate
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c06 · 不粘锅核心词自然排名试验

summary：以不粘锅及NONSTICK PAN词为例，先比较购买意向/竞争优势，再用独立精准与TOS试验；观察自然单和广告占比是否改善，之后再扩广告类型与同词竞品。

outcome：描述条件化测试步骤，未报告实际提升量。

参考记录（非自动执行指令）：

```yaml
id: c06
title: 不粘锅核心词自然排名试验
type: case
example_kind: worked_example
source_chapter: intermediate-20 00:06:17–00:08:40
source_url: https://app.hannalink.com/academy/20250806/常见的广告优化目标-提升自然订单关键词自然排名.mp4
source_quote: 操作的步骤首先是如果说我们想要去推广一款不沾锅的产品的话可能我们需要推广这个 NNTICK PAN 这个词下面的个自然排名希望提成这个词的自然排名来看看是否能够增加我们的个自然订单这里的话就是我们刚刚给大家解释到
source_quote_timestamp: 00:06:22–00:06:42
chunk_id: ck-245e5ce50d2f
summary: 以不粘锅及NONSTICK PAN词为例，先比较购买意向/竞争优势，再用独立精准与TOS试验；观察自然单和广告占比是否改善，之后再扩广告类型与同词竞品。
bound_to:
- 选有相对胜率且有流量的关键词再观测总结果
outcome: 描述条件化测试步骤，未报告实际提升量。
limitations: 不能把例题写成已经成功的案例；自然单测量需同周期同覆盖，不能将排名提升视为自然单必增。
task_ids:
- T11
tags:
- case
- intermediate
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c07 · CVR10%时的活动预算估计

summary：CVR10%对应平均10次点击/单，以10×CPC估一单成本，乘1.3–1.5缓冲；老品再乘目标日订单量。讲者主动说明10点击不保证一单。

outcome：给出预算估算方法；原片段未给实际CPC数值或实际达成订单。

参考记录（非自动执行指令）：

```yaml
id: c07
title: CVR10%时的活动预算估计
type: case
example_kind: worked_example
source_chapter: advanced-1-01 00:23:17–00:24:43
source_url: https://app.hannalink.com/academy/20250627/亚马逊广告基础课程1.mp4
source_quote: 但你是不是对应的就是十个点击出一单呢所以一除以转化率那就是对应的平均出单点击那就是十个点击然后出一单然后再乘以对应的 C P C 然后再乘以一个一点三一点三的话一点三要到一点一点五这是我们的一个
source_quote_timestamp: 00:23:31–00:23:47
chunk_id: ck-943098df66c2
summary: CVR10%对应平均10次点击/单，以10×CPC估一单成本，乘1.3–1.5缓冲；老品再乘目标日订单量。讲者主动说明10点击不保证一单。
bound_to:
- 期望点击、CPC和目标日订单反推预算
outcome: 给出预算估算方法；原片段未给实际CPC数值或实际达成订单。
limitations: 缓冲系数是经验，不是置信保障；不得把建议出价直接当实际CPC，周期和币种需统一。
task_ids:
- T09
- T04
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c08 · 自动卡扣腰带的属性切入

summary：匿名客户观察普通打孔腰带尺寸适配问题，选自动卡扣方案；讲者称当时细分份额约10%–20%，从解决尺寸痛点切入，再考虑变体覆盖款式。

outcome：说明选择了属性切入方式；未给可复算销量、利润或增长时间序列。

参考记录（非自动执行指令）：

```yaml
id: c08
title: 自动卡扣腰带的属性切入
type: case
example_kind: reported_case
source_chapter: advanced-1-04 00:13:00–00:14:52
source_url: https://app.hannalink.com/academy/20250627/市场大盘分析.mp4
source_quote: 但是呢用户呢那时候就发现了这个现象他就在想怎么解决然后后来他选择了一些是就像我们现在常用的一些全自动的一些卡扣腰带的方案就是我们可以一直拉一直拉对吧他的腰围是完全可以进行比较大的一个收缩跟放大的
source_quote_timestamp: 00:13:37–00:13:53
chunk_id: ck-d60c9a21feae
summary: 匿名客户观察普通打孔腰带尺寸适配问题，选自动卡扣方案；讲者称当时细分份额约10%–20%，从解决尺寸痛点切入，再考虑变体覆盖款式。
bound_to:
- 在属性空间内寻找痛点与相对匹配
outcome: 说明选择了属性切入方式；未给可复算销量、利润或增长时间序列。
limitations: 匿名转述，历史市场与份额未独立核实；不保证功能差异一定胜出，不把上变体当无条件动作。
task_ids:
- T02
- T13
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c09 · 白色高性能工业手套不匹配主流需求

summary：匿名特种材料客户做防穿刺白色工业手套，价格高；主流工业用户和黑色款需求不匹配，材料词流量小，大词中竞争差，最后增加黑色变体。

outcome：讲者说最终做了黑色变体；未说明变体后的销量、CVR或利润。

参考记录（非自动执行指令）：

```yaml
id: c09
title: 白色高性能工业手套不匹配主流需求
type: case
example_kind: reported_case
source_chapter: advanced-1-04 00:14:53–00:17:17
source_url: https://app.hannalink.com/academy/20250627/市场大盘分析.mp4
source_quote: 的一个主流那他只能去再使用一些比较泛的一些大词那么在大词的这个环节里面呢又因为大多数的产品都是黑色的那白色整体的转化可能就会偏差一点那就导致了这个产品天然来说就很难推但所以说用户最后面做了一个黑色的变形
source_quote_timestamp: 00:17:00–00:17:16
chunk_id: ck-d60c9a21feae
summary: 匿名特种材料客户做防穿刺白色工业手套，价格高；主流工业用户和黑色款需求不匹配，材料词流量小，大词中竞争差，最后增加黑色变体。
bound_to:
- 产品性能、价格与购买属性需共同匹配
outcome: 讲者说最终做了黑色变体；未说明变体后的销量、CVR或利润。
limitations: 性能领先、颜色偏好是讲者描述，不是独立市场验证；不能虚构黑色变体已扭亏。
task_ids:
- T02
- T13
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c10 · 高ACoS客户一个半月降至27.89%的转述

summary：匿名客户7天ACoS超过200%，经广告师四次跟进，讲者称一个半月后降至27.89%，同时订单上升。

outcome：原课声称ACoS下降且订单增加，没有具体总单量或完整账本。

参考记录（非自动执行指令）：

```yaml
id: c10
title: 高ACoS客户一个半月降至27.89%的转述
type: case
example_kind: reported_case
source_chapter: advanced-2-01 00:32:01–00:33:06
source_url: https://app.hannalink.com/academy/20250627/先导片.mp4
source_quote: 七天啊七天啊两百以上然后后面经过我们的广告时它的一个四次的跟进然后从原先的两百然后再经过一个半月的时间降到了百分之二十七点八九所以的话它降的其实是非常多啦并且呢降过当中他的单量还起来了
source_quote_timestamp: 00:32:21–00:32:38
chunk_id: ck-5e26a0c3c660
summary: 匿名客户7天ACoS超过200%，经广告师四次跟进，讲者称一个半月后降至27.89%，同时订单上升。
bound_to:
- 按花费结构优化并补充有效流量
outcome: 原课声称ACoS下降且订单增加，没有具体总单量或完整账本。
limitations: 与advanced-4-02 07:36附近可能为同一案例，不计作独立复现；不能归因某一动作，币种、价格、销售额变化未完整展示。
task_ids:
- T07
- T10
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c11 · 服装配饰客户14天排名23至15

summary：匿名服装配饰客户初期出单不稳定；按入口少的结构布局核心大词独立精准、调整浪费、出单词再投并配商品定向。

outcome：讲者称14天后广告稳定10单以上、小类排名23至15、自然单上升。

参考记录（非自动执行指令）：

```yaml
id: c11
title: 服装配饰客户14天排名23至15
type: case
example_kind: reported_case
source_chapter: advanced-2-01 00:35:00–00:37:35
source_url: https://app.hannalink.com/academy/20250627/先导片.mp4
source_quote: 然后这是他复盘十四天后的一个情况啊广告出单稳定了十单以上然后小类排名从二十三到十五它这个类目的话它的整体的单量不是特别的多然后自然单也稳步上升啊这是我们实际的一个案例的一个表现
source_quote_timestamp: 00:37:04–00:37:20
chunk_id: ck-898dc546860a
summary: 匿名服装配饰客户初期出单不稳定；按入口少的结构布局核心大词独立精准、调整浪费、出单词再投并配商品定向。
bound_to:
- 少入口市场核心词与表现沉淀
outcome: 讲者称14天后广告稳定10单以上、小类排名23至15、自然单上升。
limitations: “翻数十倍”与本段数字缺少统一基线，不合并推精确增幅；无完整原始报告/对照。
task_ids:
- T02
- T05
- T10
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c12 · 订单与ACoS改善但利润率下滑

summary：客户想扩份额，订单变多、广告ACoS变好，但广告仍不足以带来相应利润，整体利润率反下滑。

outcome：原课明确利润率下滑，没有利润金额、广告占比变化明细或费用账本。

参考记录（非自动执行指令）：

```yaml
id: c12
title: 订单与ACoS改善但利润率下滑
type: case
example_kind: reported_case
source_chapter: advanced-2-02 00:09:43–00:10:13
source_url: https://app.hannalink.com/academy/20250627/向利润出发1.mp4
source_quote: 那结果呢他整个的一个订单占变多了广告的 A COE 也变好了结果他发现
source_quote_timestamp: 00:09:49–00:09:56
chunk_id: ck-2a35e6c01392
summary: 客户想扩份额，订单变多、广告ACoS变好，但广告仍不足以带来相应利润，整体利润率反下滑。
bound_to:
- 利润目标约束ACoS与广告占比
outcome: 原课明确利润率下滑，没有利润金额、广告占比变化明细或费用账本。
limitations: 不能从利润率下降自动断言总利润金额下降；只有经营目标不匹配的诊断证据。
task_ids:
- T01
- T09
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c13 · 小类120冲至80却偏离养家利润目标

summary：中小卖家看文章大规模拓词，从小类120至80，但ACoS和广告占比高，感到利润不符合预期；其原目标是稳定利润而非先抢份额。

outcome：排名改善，经营结果未达预期；讲者建议慢增长或增加合适产品，未展示改后结果。

参考记录（非自动执行指令）：

```yaml
id: c13
title: 小类120冲至80却偏离养家利润目标
type: case
example_kind: reported_case
source_chapter: advanced-2-02 00:17:04–00:18:52
source_url: https://app.hannalink.com/academy/20250627/向利润出发1.mp4
source_quote: 我举我举个例子如果有一个卖家他是小类呃一百二十名的我之前就遇到过这样的一个卖家他小类一百二十名的然后呢他看什们公众号哎他看到公众号里面有一篇文章是讲托词的诶结果他就托词就干到了小类八十名然后就发现哎
  CO 挺高广告占比也高但是他又是个中小卖家
source_quote_timestamp: 00:17:04–00:17:23
chunk_id: ck-2a35e6c01392
summary: 中小卖家看文章大规模拓词，从小类120至80，但ACoS和广告占比高，感到利润不符合预期；其原目标是稳定利润而非先抢份额。
bound_to:
- 先经营目标后拓词、排名不是独立成功标准
outcome: 排名改善，经营结果未达预期；讲者建议慢增长或增加合适产品，未展示改后结果。
limitations: 没有完整费用/库存数据，不能量化浪费或把所有拓词视为错误。
task_ids:
- T01
- T02
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c14 · 约30入口集中市场的先发案例

summary：匿名类目约30入口，头部词ABA排名高、后续迅速断层，讲者认为高IDR叠加先发能累积订单与评价壁垒。

outcome：讲者展示用户加广告后增长、后续排名稳定的叙述，未给可复算订单利润。

参考记录（非自动执行指令）：

```yaml
id: c14
title: 约30入口集中市场的先发案例
type: case
example_kind: reported_case
source_chapter: advanced-2-03 00:05:12–00:10:10
source_url: https://app.hannalink.com/academy/20250627/向利润出发2.mp4
source_quote: 小雷
source_quote_timestamp: 00:05:33–00:05:34
chunk_id: ck-ac30490a3f6d
summary: 匿名类目约30入口，头部词ABA排名高、后续迅速断层，讲者认为高IDR叠加先发能累积订单与评价壁垒。
bound_to:
- 入口、断层与词下产品相似性共同约束增长
outcome: 讲者展示用户加广告后增长、后续排名稳定的叙述，未给可复算订单利润。
limitations: 年份ASR出现2012/后文21年不一致，不写死；不能把“势必自然单”“一劳永逸垄断”当可执行保证。IDR完整算法缺失。
task_ids:
- T02
- T10
- T11
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c15 · 非标品月约100单至900多单的合作故事

summary：讲者介绍客户原月约100单，11月合作后增长，1月900多单并称接近历史高峰。作为后续非标品策略讨论的背景。

outcome：声称1月900多单、淡季维持流量，没有毛利/广告费/完整对照。

参考记录（非自动执行指令）：

```yaml
id: c15
title: 非标品月约100单至900多单的合作故事
type: case
example_kind: reported_case
source_chapter: advanced-2-04 00:17:36–00:18:36
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
source_quote: 我们是十一月份开始合作的它的量一直在增长增长完了之后你看到一月份他做到了九百多单那基本上现在我们已经是达到了他这款产品历史表现的巅峰了那现在耳朵器我们是
  HOLD 住的这个流量你现在的流量只是比
source_quote_timestamp: 00:18:00–00:18:16
chunk_id: ck-d7d665e16205
summary: 讲者介绍客户原月约100单，11月合作后增长，1月900多单并称接近历史高峰。作为后续非标品策略讨论的背景。
bound_to:
- 按产品天花板与阶段设投放方向
outcome: 声称1月900多单、淡季维持流量，没有毛利/广告费/完整对照。
limitations: 冬季、促销和合作同时变化，不能把增长全归因关键词架构；具体年份表述混杂不推断。
task_ids:
- T01
- T10
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c16 · 保护重要词后预算1200收至500多美元

summary：匿名客户小类前五但难冲BSR；借Organic Planner标注重要流量词，保护后逐步缩其他预算。

outcome：讲者称预算从约$1200收到$500多，排名稳定，TACoS17%至12%、花费减少50%。

参考记录（非自动执行指令）：

```yaml
id: c16
title: 保护重要词后预算1200收至500多美元
type: case
example_kind: reported_case
source_chapter: advanced-2-04 00:44:26–00:46:38
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
source_quote: 把把预算把它收缩你就可以看到我们整体的预算从一千二百美金慢慢收到只有大概五百多美金那同期你可以看到对应的时间就是 KEEP 对应的时间你可以看到它的排名是非常稳定的
  OK K 没有
source_quote_timestamp: 00:45:47–00:46:00
chunk_id: ck-7c1f274f1ab5
summary: 匿名客户小类前五但难冲BSR；借Organic Planner标注重要流量词，保护后逐步缩其他预算。
bound_to:
- 先识别自然贡献流量再有边界收缩
outcome: 讲者称预算从约$1200收到$500多，排名稳定，TACoS17%至12%、花费减少50%。
limitations: 周期单位与完整底表未给；预算变化不等实际花费变化，不能自行复算精确节省。工具贡献归因不能直接外推，没有工具数据时仅用可观察指标和试验。
task_ids:
- T07
- T08
- T11
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c17 · 五大词近半流量的新品梯度竞价案例

summary：匿名红海标品，五个大词接近半流量，使用核心词独立活动和不同底价/位置组合，说明在预算有限时探索更低成本的曝光。

outcome：讲者称转化/起量呈阶梯上升且速度快，未给完整数值结果。

参考记录（非自动执行指令）：

```yaml
id: c17
title: 五大词近半流量的新品梯度竞价案例
type: case
example_kind: reported_case
source_chapter: advanced-3-03 00:29:05–00:33:51
source_url: https://app.hannalink.com/academy/20250627/新品广告架构.mp4
source_quote: 啊基本上往大词集中的那也能看到因为这个我没有去具体把这个类目给它去举出来他这个的话这个类目是五个大词基本上能吃完类目接近一半的流量
source_quote_timestamp: 00:29:21–00:29:33
chunk_id: ck-0c0471189356
summary: 匿名红海标品，五个大词接近半流量，使用核心词独立活动和不同底价/位置组合，说明在预算有限时探索更低成本的曝光。
bound_to:
- 集中流量下保核心与分层测试成本
outcome: 讲者称转化/起量呈阶梯上升且速度快，未给完整数值结果。
limitations: 1.0/1.2/1.5可能是价格或倍数，ASR混说；不能保证多活动相同词自动按梯度接续或互不重叠，需实际位置/时段数据。
task_ids:
- T04
- T08
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c18 · 高客单厨房套装绕开低价单只竞争

summary：厨房套装类目主流单只装低价，客户预算有限且出单不稳，入口700+；选高相关属性、中长尾、竞品ASIN，SBV展示套装价值并再投SP优质词。

outcome：讲者称后续稳定出单且继续增长，未报精确销量/利润。

参考记录（非自动执行指令）：

```yaml
id: c18
title: 高客单厨房套装绕开低价单只竞争
type: case
example_kind: reported_case
source_chapter: advanced-3-03 00:33:52–00:37:31
source_url: https://app.hannalink.com/academy/20250627/新品广告架构.mp4
source_quote: 套装然后他观察了一下类目的前一百的情况基本上都是单只装的并且看单价偏低的然后他预算有限的情况下就是他很难去抢到大自的流量
source_quote_timestamp: 00:34:00–00:34:10
chunk_id: ck-0c0471189356
summary: 厨房套装类目主流单只装低价，客户预算有限且出单不稳，入口700+；选高相关属性、中长尾、竞品ASIN，SBV展示套装价值并再投SP优质词。
bound_to:
- 高相关属性与中长尾探索、视频解释价值
outcome: 讲者称后续稳定出单且继续增长，未报精确销量/利润。
limitations: 相关性、套装价值和广告类型同时变化，无单动作因果；ABA20万、历史CPC0.7倍、组词数/ASIN数是示例。
task_ids:
- T02
- T04
- T10
- T14
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c19 · 非标品大量1–2单词再投案例

summary：搜索词大多仅1–2单，最高约7单；讲者建议将有单词和ASIN再投，较好核心词独立精准/词组，未出单按受限测试快速迭代。

outcome：只展示方向和增长曲线描述，未给独立可复算前后数据。

参考记录（非自动执行指令）：

```yaml
id: c19
title: 非标品大量1–2单词再投案例
type: case
example_kind: reported_case
source_chapter: advanced-4-01 00:40:00–00:42:25
source_url: https://app.hannalink.com/academy/20250627/老品增量架构.mp4
source_quote: 然后从这里面去看的话呃看到他的一些大概的一些数据去看会发现他其实出一单两单的他其实是比较偏多的啊一单两单呢是比较偏多的然后呢他出单量比较偏比较多的一个这个单量的话其实并不是很多你看最多的一个词可能才出了这么七单
source_quote_timestamp: 00:40:15–00:40:34
chunk_id: ck-7455064f8934
summary: 搜索词大多仅1–2单，最高约7单；讲者建议将有单词和ASIN再投，较好核心词独立精准/词组，未出单按受限测试快速迭代。
bound_to:
- 分散型流量小贡献累积与快速测试
outcome: 只展示方向和增长曲线描述，未给独立可复算前后数据。
limitations: 1–2单不证明高CVR；10%CVR下10–15点击无单换词是预算取舍，不是统计无效；新流量需独立预算限制。
task_ids:
- T05
- T10
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c20 · 高客单少入口老品冲爆款规划

summary：客户已有体量、目标爆款、可投词少；围绕核心大词精准/位置、主推ASIN及SBV/SB其他格式，并讨论品牌、站外和适配需求的变体。

outcome：给出架构建议；未说明已成为爆款或新增利润。

参考记录（非自动执行指令）：

```yaml
id: c20
title: 高客单少入口老品冲爆款规划
type: case
example_kind: reported_case
source_chapter: advanced-4-01 00:42:26–00:44:52
source_url: https://app.hannalink.com/academy/20250627/老品增量架构.mp4
source_quote: 属流量如果非常少的啊非常少的所以这个时候你就没有办法了你可能就要关注到我们的一些核心的大词了对吧核心的一些词了所以我们当前使用流量可能更多的就是一些核心词和大词对吧以及我们主推的一些
  A
source_quote_timestamp: 00:43:00–00:43:16
chunk_id: ck-7455064f8934
summary: 客户已有体量、目标爆款、可投词少；围绕核心大词精准/位置、主推ASIN及SBV/SB其他格式，并讨论品牌、站外和适配需求的变体。
bound_to:
- 先目标可行性、后核心流量与广告类型扩展
outcome: 给出架构建议；未说明已成为爆款或新增利润。
limitations: 不能把规划建议冒充成功结论；站外、变体成本与资格需另核，不能承诺排名。
task_ids:
- T01
- T02
- T10
- T14
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c21 · 无单占比低但高ACoS花费70%的结构例题

summary：例图高ACoS出单花费70%，无单高/低点击各约10%；讲者说明只调无单对整体改善有限，应重点渐调高ACoS贡献。

outcome：演示优先级判断，没有实盘实施后数据。

参考记录（非自动执行指令）：

```yaml
id: c21
title: 无单占比低但高ACoS花费70%的结构例题
type: case
example_kind: worked_example
source_chapter: advanced-4-02 00:45:03–00:45:57
source_url: https://app.hannalink.com/academy/20250627/如何系统地优化Acos.mp4
source_quote: 这比较简单了吧高 X 百分之七十对吧占比非常高了高低占比各百分之十这里面的话你可能对于高 X 部分你需要去调了高点击和低点击不出的部分你都可以去调但是因为高
  X 的花费占比百分之七十非常的高所以你去调他们俩的话对我们整体的影响度
source_quote_timestamp: 00:45:32–00:45:51
chunk_id: ck-2e00a84a8aed
summary: 例图高ACoS出单花费70%，无单高/低点击各约10%；讲者说明只调无单对整体改善有限，应重点渐调高ACoS贡献。
bound_to:
- 看花费结构决定优化重点
outcome: 演示优先级判断，没有实盘实施后数据。
limitations: 70%是样例，不是启动优化的统一阈值；贡献词调价需要边际订单与利润保护。
task_ids:
- T07
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c22 · 低客单非标品半月降ACoS且翻单

summary：入口300+、高ACoS花费58%、无单花费低，重点渐调高ACoS贡献，同时试TOS、补ASIN/自动、再投赢家。

outcome：讲者声称半月“降30%”、订单翻倍；未给完整期初期末ACoS及费用账本。

参考记录（非自动执行指令）：

```yaml
id: c22
title: 低客单非标品半月降ACoS且翻单
type: case
example_kind: reported_case
source_chapter: advanced-4-02 00:49:56–00:53:04
source_url: https://app.hannalink.com/academy/20250627/如何系统地优化Acos.mp4
source_quote: 大家去看一下然后它是一个偏低克兰假副标品流量入口三百多半个月降了百分之三十单量还翻倍了那他的情况的话也会根据看他的高 A CO占比百分之五十八
source_quote_timestamp: 00:50:00–00:50:12
chunk_id: ck-2e00a84a8aed
summary: 入口300+、高ACoS花费58%、无单花费低，重点渐调高ACoS贡献，同时试TOS、补ASIN/自动、再投赢家。
bound_to:
- 高ACoS贡献慢调与新流量增投并行
outcome: 讲者声称半月“降30%”、订单翻倍；未给完整期初期末ACoS及费用账本。
limitations: 不能把相对降30%写为降30个百分点；多个动作同时发生，无法单独归因，不保证同结构复制结果。
task_ids:
- T07
- T08
- T10
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c23 · 300库存10天售罄而14天后补货

summary：全年性产品库存300、按当前日销约10天售罄、补货14天；提出收缩高ACoS/部分低贡献广告来缩短缺口，尽量不断货。

outcome：只有诊断和处置建议，未给实际是否避免断货。

参考记录（非自动执行指令）：

```yaml
id: c23
title: 300库存10天售罄而14天后补货
type: case
example_kind: reported_case
source_chapter: advanced-4-03 00:06:34–00:08:51
source_url: https://app.hannalink.com/academy/20250627/场景性问题.mp4
source_quote: 那再涉及到我们之前有用户问到了一个例子点这也是涉及到断货前后然后他的问题是我的产品还有三百个库存按现在的日销的话大概是十天就要断货下一批货可能需要十四天才能接上
source_quote_timestamp: 00:06:34–00:06:48
chunk_id: ck-64a53c89cf2a
summary: 全年性产品库存300、按当前日销约10天售罄、补货14天；提出收缩高ACoS/部分低贡献广告来缩短缺口，尽量不断货。
bound_to:
- 库存覆盖决定平滑销量与收缩顺序
outcome: 只有诊断和处置建议，未给实际是否避免断货。
limitations: 不能只靠广告保证控制总日销；300/14约21.4件/天可作另行推导，必须标非原课数值，且留到货延误冗余。
task_ids:
- T12
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### c24 · 大促1000单约5倍目标的可行性核算

summary：有库存压力，想促销出1000单约平时5倍且维持ACoS；比较目标排名的价格/评价/关键词结构，讲者估广告可增约3倍，再配自然单和促销。

outcome：只提出估计和联合动作，未报告实际达成1000单或5倍。

参考记录（非自动执行指令）：

```yaml
id: c24
title: 大促1000单约5倍目标的可行性核算
type: case
example_kind: reported_case
source_chapter: advanced-4-03 00:15:21–00:20:09
source_url: https://app.hannalink.com/academy/20250627/场景性问题.mp4
source_quote: 那这个是我们卖家的一个例子那他是说有一定的库存的压力预计要在抽促出一千单的货大概是现在日出单的五倍那预算能在 A CO 持频的水平下拉满什么广告建议啊所以他现在是有这个
source_quote_timestamp: 00:15:21–00:15:37
chunk_id: ck-8fe487e121ce
summary: 有库存压力，想促销出1000单约平时5倍且维持ACoS；比较目标排名的价格/评价/关键词结构，讲者估广告可增约3倍，再配自然单和促销。
bound_to:
- 把目标拆到广告能提供的增量与其他运营约束
outcome: 只提出估计和联合动作，未报告实际达成1000单或5倍。
limitations: 没有完整测算表，广告3倍和总5倍的基线口径不清，不能按3+自然单机械相加或承诺预算拉满即达成。
task_ids:
- T01
- T09
- T12
tags:
- case
- advanced
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce01 · 经营目标错配

mechanism：广告占比、投入和产品竞争条件未同步评估，订单增长未必符合利润诉求。

failure_mode：以利润为目标，却先大规模拓词冲排名。

参考记录（非自动执行指令）：

```yaml
id: ce01
title: 经营目标错配
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-02
source_time:
- 1090.566
- 1106.64
source_location: advanced-2-02 00:18:10–00:18:26
source_quote: 而是说可能上多两三个产品或者这款产品慢慢去投广告慢慢去做一个增长而不是说一下子从小一百二十名几天改改干上个小类八十名投 A都是广告那这个就是什么呢就是这个就是使用广告经经营方向上面的不匹配了
source_url: https://app.hannalink.com/academy/20250627/向利润出发1.mp4
chunk_ids:
- ck-9616f751f145
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 以利润为目标，却先大规模拓词冲排名。
mechanism: 广告占比、投入和产品竞争条件未同步评估，订单增长未必符合利润诉求。
warning_signs:
- 冲量后利润下降
- 只找新技巧补救
bound_to:
- T01
- T10
task_ids:
- T01
- T10
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce02 · 所有词都SKAG

mechanism：课程将其限定于需要精细控制的核心词；无差别套用会使管理粒度与价值不匹配。

failure_mode：把单词单组单活动无差别用于全部词。

参考记录（非自动执行指令）：

```yaml
id: ce02
title: 所有词都SKAG
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-01
source_time:
- 481.03
- 495.738
source_location: advanced-2-01 00:08:01–00:08:15
source_quote: 大家不能只记得 S K 机完全什么都用 S K 机它是也是针对部分的一些场景下来进行去使用的所以它是会针对比如说一些高流量和高转化的这些关键词我们来进行精准管理
source_url: https://app.hannalink.com/academy/20250627/先导片.mp4
chunk_ids:
- ck-ef5c7572853a
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 把单词单组单活动无差别用于全部词。
mechanism: 课程将其限定于需要精细控制的核心词；无差别套用会使管理粒度与价值不匹配。
warning_signs:
- 大量低样本独立活动
- 未说明为什么单独控预算
bound_to:
- T04
task_ids:
- T04
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce03 · 大词抢占低量词样本

mechanism：消耗能力不同，大词吃完预算，低量词没有得到测试机会。

failure_mode：预算有限时将高低流量词混投而不看分配。

参考记录（非自动执行指令）：

```yaml
id: ce03
title: 大词抢占低量词样本
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-01
source_time:
- 641.936
- 660.0
source_location: advanced-2-01 00:10:41–00:11:00
source_quote: 都是不一样的它花费能量能力不一样的话你高流量和低量放在一起那可能更多的这个预算的话基本上大多都是被高流量值给它吃掉了所以低量子就很难去吃到这样的一个预算所以的话我们是尽可能的把它分开来进去管理了因为如果说
source_url: https://app.hannalink.com/academy/20250627/先导片.mp4
chunk_ids:
- ck-b56c51857e22
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 预算有限时将高低流量词混投而不看分配。
mechanism: 消耗能力不同，大词吃完预算，低量词没有得到测试机会。
warning_signs:
- 少数词花完预算
- 大量词无点击
bound_to:
- T03
- T04
task_ids:
- T03
- T04
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce04 · 迁移尚未承接就切断来源

mechanism：讲者先要求目的活动正常获量且表现好再精否，否则原有订单来源可能先被切断。

failure_mode：新PER创建后立即在原RES否词。

参考记录（非自动执行指令）：

```yaml
id: ce04
title: 迁移尚未承接就切断来源
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-3-02
source_time:
- 2044.166
- 2061.696
source_location: advanced-3-02 00:34:04–00:34:21
source_quote: 所以这个是我们再去做转移式的 I S 到 P R 的时候需要注意的一个点啊不要说不用说一开始直接给它跑掉因为之前我用户问到过哎我自动广告跑出来这个词表现比较好那我给他拉出来打过之后那我要不要把原先的组里面自动里面去给它否掉呢
source_url: https://app.hannalink.com/academy/20250627/新品广告架构前的认知.mp4
chunk_ids:
- ck-58a050c9f0b2
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 新PER创建后立即在原RES否词。
mechanism: 讲者先要求目的活动正常获量且表现好再精否，否则原有订单来源可能先被切断。
warning_signs:
- 新活动无曝光
- 创建当日即否原来源
bound_to:
- T05
task_ids:
- T05
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce05 · 稀少订单直接大砍

mechanism：本来少量订单集中于极少投放，砍价砍预算可能连已有订单也失去。

failure_mode：不稳出单产品按成熟账户一律降价降预算。

参考记录（非自动执行指令）：

```yaml
id: ce05
title: 稀少订单直接大砍
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-4-02
source_time:
- 510.576
- 529.824
source_location: advanced-4-02 00:08:30–00:08:49
source_quote: A  CO 高它不稳定出单那这种情况如果说你要去降 A COS 的话那有可能我们去涉及到我们去给他去降一降进价降降预算啊等等会发现可能会导致什么就可能我们导致我们的单量都没了一本身单量就不多然后再通过你这样的一顿设置
source_url: https://app.hannalink.com/academy/20250627/如何系统地优化Acos.mp4
chunk_ids:
- ck-2f15b3c8d1ec
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 不稳出单产品按成熟账户一律降价降预算。
mechanism: 本来少量订单集中于极少投放，砍价砍预算可能连已有订单也失去。
warning_signs:
- 仅一两项出单
- 降ACoS后总量骤降
bound_to:
- T07
- T08
task_ids:
- T07
- T08
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce06 · 短周期未成熟数据反复调价

mechanism：样本不够且订单尚在归因，短窗比率不足以支持稳定判断。

failure_mode：用一两天稀少点击作稳定优化依据。

参考记录（非自动执行指令）：

```yaml
id: ce06
title: 短周期未成熟数据反复调价
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-13
source_time:
- 70.096
- 89.744
source_location: intermediate-13 00:01:10–00:01:29
source_quote: 数据样本量就是说我们这个出单啊还有说广告的目前的这个数据是否足够大足够的多来支撑我们分析的这个准确性因为如果说我们的数据样本量是比较小的比如说你选个一天或者两天的数据它可能相对来说没那么多以及考虑到一个归因周期的问题
source_url: https://app.hannalink.com/academy/20250806/数据样本的选择和优化频率.mp4
chunk_ids:
- ck-43200856d27f
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 用一两天稀少点击作稳定优化依据。
mechanism: 样本不够且订单尚在归因，短窗比率不足以支持稳定判断。
warning_signs:
- 一天无单就否词
- 归因窗口未知
bound_to:
- T06
- T07
task_ids:
- T06
- T07
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce07 · 词组否定误伤整类

mechanism：词组否定范围广，包含该短语的其他有价值搜索词也可能被排除。

failure_mode：未核清否定范围就将整个词根词组否定。

参考记录（非自动执行指令）：

```yaml
id: ce07
title: 词组否定误伤整类
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-17
source_time:
- 100.112
- 119.632
source_location: intermediate-17 00:01:40–00:01:59
source_quote: 否定调像红色跑鞋啊男士跑鞋啊等等都会被排除在外相对来说它整体的一个否定范围是比较大的所以我们在进行词组匹配的时候在否定的时候可以就相对来说会比较慎重一点我们可以通过刚刚我们说到的针对客户搜索词报告里面的一个词根进行封
source_url: https://app.hannalink.com/academy/20250806/通过否词进行ACoS的下降.mp4
chunk_ids:
- ck-d0c57357cc4e
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 未核清否定范围就将整个词根词组否定。
mechanism: 词组否定范围广，包含该短语的其他有价值搜索词也可能被排除。
warning_signs:
- 未查全部命中词
- 未检查出单搜索词
bound_to:
- T07
task_ids:
- T07
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce08 · 见竞品降价就跟价

mechanism：先看自身受到的曝光、订单等影响与经营条件，不能只看对方动作。

failure_mode：看到竞争者降价就立刻跟价。

参考记录（非自动执行指令）：

```yaml
id: ce08
title: 见竞品降价就跟价
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-4-03
source_time:
- 1902.224
- 1915.162
source_location: advanced-4-03 00:31:42–00:31:55
source_quote: 不是说看到进队调了我们就立马就去调我们要看一下我们受到的影响是什么样子的啊所以我们就在广告活动中我们可以在多项的 K P R 中我们着重的关键我们的曝光的变化
source_url: https://app.hannalink.com/academy/20250627/场景性问题.mp4
chunk_ids:
- ck-691e72486111
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 看到竞争者降价就立刻跟价。
mechanism: 先看自身受到的曝光、订单等影响与经营条件，不能只看对方动作。
warning_signs:
- 无影响记录
- 无利润底线
bound_to:
- T12
task_ids:
- T12
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce09 · 高出价等于展示或转化

mechanism：讲者强调链接竞争表现也有关，高出价仍可能缺乏展现或转化。

failure_mode：以为出价最高便一定赢展示和订单。

参考记录（非自动执行指令）：

```yaml
id: ce09
title: 高出价等于展示或转化
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: basic-06
source_time:
- 174.278
- 180.0
source_location: basic-06 00:02:54–00:03:00
source_quote: 就一定能够获得转化嘛它其实是不一定的比如说这时候我我的产品是一个
source_url: https://app.hannalink.com/academy/20250806/广告触发逻辑.mp4
chunk_ids:
- ck-28d7d2a08461
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 以为出价最高便一定赢展示和订单。
mechanism: 讲者强调链接竞争表现也有关，高出价仍可能缺乏展现或转化。
warning_signs:
- 只增加bid
- 未查链接与相关性
bound_to:
- T04
- T08
task_ids:
- T04
- T08
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce10 · 短期异常立刻砍高贡献词

mechanism：流量位置可能后移，原先的有效流量受损；先区分短期异常与长期成本问题。

failure_mode：历史贡献高的词短期变差就立即大降价。

参考记录（非自动执行指令）：

```yaml
id: ce10
title: 短期异常立刻砍高贡献词
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: basic-09
source_time:
- 401.734
- 420.0
source_location: basic-09 00:06:41–00:07:00
source_quote: 整体出单贡献的出单量也非常的多 A COURSE 呢但是 A COUSE 呢特别高那这时候你要看是短时间内是这样的情况还是长时间内都是这样的情况如果说是短时间内啊这个词原来效果非常好近技效果差了而不建议你直接去动它的一个进价这样的话会使广告非常靠后
source_url: https://app.hannalink.com/academy/20250806/降ACoS的方法.mp4
chunk_ids:
- ck-f9ca9a28bee4
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 历史贡献高的词短期变差就立即大降价。
mechanism: 流量位置可能后移，原先的有效流量受损；先区分短期异常与长期成本问题。
warning_signs:
- 未拆异常发生前后
- 忽略订单贡献
bound_to:
- T07
- T08
task_ids:
- T07
- T08
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce11 · 忽略市场流量天花板

mechanism：可触达需求有限，目标应受流量基数与市场空间约束。

failure_mode：小基数市场仅凭加广告就预期大量订单。

参考记录（非自动执行指令）：

```yaml
id: ce11
title: 忽略市场流量天花板
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-06
source_time:
- 570.406
- 588.986
source_location: intermediate-06 00:09:30–00:09:48
source_quote: 那么基本上你在进行广告增投的时候其实是比较呃你的流量天花板是有限的你在进行广告增投的时候你的一个订单啊可能不能太过于追求很多的一些订单了所以我们在进行类目分析的时候很多的卖家会优先去选择流量入口啊相对来说
source_url: https://app.hannalink.com/academy/20250806/类目流量四象限.mp4
chunk_ids:
- ck-88e0b48a8cf8
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 小基数市场仅凭加广告就预期大量订单。
mechanism: 可触达需求有限，目标应受流量基数与市场空间约束。
warning_signs:
- 总需求小而目标极大
- 只给增投比例没有需求估计
bound_to:
- T01
- T02
task_ids:
- T01
- T02
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce12 · 预算耗尽误当竞价不足

mechanism：先检查预算是否给足；更高点击单价不必然解决总点击量不足。

failure_mode：原位置出单好、预算已耗尽仍先猛加CPC。

参考记录（非自动执行指令）：

```yaml
id: ce12
title: 预算耗尽误当竞价不足
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-09
source_time:
- 505.158
- 522.72
source_location: intermediate-09 00:08:25–00:08:42
source_quote: 那我们这里要对应观察一下 D COE 的这几个广告活动预算是否给足的比如说预算已经烧完了我们对应给它再添加足够的一个预算啊这里不建议大家就直接就开始猛加
  C P C 因为本本身的话在这个位置可能它出单效果比较好的
source_url: https://app.hannalink.com/academy/20250806/广告目的和优化指标的关系.mp4
chunk_ids:
- ck-dd5462230263
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 原位置出单好、预算已耗尽仍先猛加CPC。
mechanism: 先检查预算是否给足；更高点击单价不必然解决总点击量不足。
warning_signs:
- 预算很早用完
- 加价后相同预算点击更少
bound_to:
- T08
task_ids:
- T08
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce13 · 所有变体平均分散测试

mechanism：每款仅得到少量点击，预算难集中到有实际购买表现的主推款。

failure_mode：已识别主推变体后仍把所有变体绑一起分散预算。

参考记录（非自动执行指令）：

```yaml
id: ce13
title: 所有变体平均分散测试
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-12
source_time:
- 540.0
- 559.088
source_location: intermediate-12 00:09:00–00:09:19
source_quote: 变体之后这时候就建议你需要把预算集中的放到你的这些主推款便体上再去投了啊不建议所有的便题都捆绑在一起去测因为这样的话会导致你所有的背体可能每几个都被点了几下但是呢预算分布不集中啊基本上的话就是变体某几个被点了几下
source_url: https://app.hannalink.com/academy/20250806/亚马逊广告报告的种类.mp4
chunk_ids:
- ck-e0a8aa2d997d
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 已识别主推变体后仍把所有变体绑一起分散预算。
mechanism: 每款仅得到少量点击，预算难集中到有实际购买表现的主推款。
warning_signs:
- 大量变体各点几下
- 未对照推广和实际购买商品
bound_to:
- T04
- T06
- T14
task_ids:
- T04
- T06
- T14
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce14 · 排名靠前必有自然订单溢出

mechanism：关键词竞争优势和产品转化能力不同，排名改善不保证消费者选择该产品。

failure_mode：认为任何词开SKAG并推排名都能增加自然单。

参考记录（非自动执行指令）：

```yaml
id: ce14
title: 排名靠前必有自然订单溢出
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: intermediate-20
source_time:
- 184.71
- 204.464
source_location: intermediate-20 00:03:04–00:03:24
source_quote: 然后其次的话在针对关键词的选择上面的话我们要呃去前期再进行评估因为说有一些词即使我给他开了单独的 S K G 广告把他的自然排名推到靠前的位置他可能也不能给我带来一个自然订单的溢出所以说我们在
source_url: https://app.hannalink.com/academy/20250806/常见的广告优化目标-提升自然订单关键词自然排名.mp4
chunk_ids:
- ck-245e5ce50d2f
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 认为任何词开SKAG并推排名都能增加自然单。
mechanism: 关键词竞争优势和产品转化能力不同，排名改善不保证消费者选择该产品。
warning_signs:
- 只有广告单增长
- 没有词下竞争力评估
bound_to:
- T11
task_ids:
- T11
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce15 · 平均出单点击数是订单保证

mechanism：讲者明确这只是平均参考，需要容错；单次测试结果仍可能偏离平均。

failure_mode：把1/CVR次点击理解为必定出一单。

参考记录（非自动执行指令）：

```yaml
id: ce15
title: 平均出单点击数是订单保证
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-1-01
source_time:
- 1427.568
- 1440.0
source_location: advanced-1-01 00:23:47–00:24:00
source_quote: 大概的一个一个参考值参考系数因为你虽然说转化率百分之十但是你不一定出了十个点级他就一定能够去出单所以的话我们会再多一点给了一点三或一点五倍或者更简单的
source_url: https://app.hannalink.com/academy/20250627/亚马逊广告基础课程1.mp4
chunk_ids:
- ck-943098df66c2
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 把1/CVR次点击理解为必定出一单。
mechanism: 讲者明确这只是平均参考，需要容错；单次测试结果仍可能偏离平均。
warning_signs:
- 点击刚到期望值即判无效
- 预算公式写保证出单
bound_to:
- T04
- T09
task_ids:
- T04
- T09
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce16 · Listing关键词堆砌损害可读性

mechanism：大量重复与堆积使产品表达难理解，词覆盖与卖点表达需要同时满足。

failure_mode：为塞入更多关键词而牺牲当地语言可读性。

参考记录（非自动执行指令）：

```yaml
id: ce16
title: Listing关键词堆砌损害可读性
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-1-02
source_time:
- 561.936
- 581.552
source_location: advanced-1-02 00:09:21–00:09:41
source_quote: 然后第二个也是参考自然排名前十的类似于寻找灵感第三个是避免关词堆积关注 LIST文案的一个可读性那这里面就是到因为我们有时候就太想把某一个点给它去突出出来但是呢有可能就是给它堆积太多了就会导致我们可能整体的这个可读性的话不是很完善然后
source_url: https://app.hannalink.com/academy/20250627/亚马逊广告基础课程2.mp4
chunk_ids:
- ck-1dfdf5df56ca
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 为塞入更多关键词而牺牲当地语言可读性。
mechanism: 大量重复与堆积使产品表达难理解，词覆盖与卖点表达需要同时满足。
warning_signs:
- 标题重复堆词
- 五点不像自然语言
bound_to:
- T13
task_ids:
- T13
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce17 · 后台关键词带其他品牌名

mechanism：讲者明确要求不含其他品牌；不能把竞品调研词原样当自身Listing事实。

failure_mode：把其他品牌名称埋入后台关键词。

参考记录（非自动执行指令）：

```yaml
id: ce17
title: 后台关键词带其他品牌名
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-1-02
source_time:
- 845.382
- 849.216
source_location: advanced-1-02 00:14:05–00:14:09
source_quote: 第四个是一定不要包括其他品牌名称因为
source_url: https://app.hannalink.com/academy/20250627/亚马逊广告基础课程2.mp4
chunk_ids:
- ck-1dfdf5df56ca
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 把其他品牌名称埋入后台关键词。
mechanism: 讲者明确要求不含其他品牌；不能把竞品调研词原样当自身Listing事实。
warning_signs:
- 从竞品词表直接粘贴
- 无品牌归属核验
bound_to:
- T13
task_ids:
- T13
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce18 · 投放层级好等于每个搜索词都好

mechanism：投放目标聚合了多个真实搜索词，需联看搜索词报告才能定位实际赢家和浪费。

failure_mode：看到广泛或词组投放整体好就认定其中所有词都好。

参考记录（非自动执行指令）：

```yaml
id: ce18
title: 投放层级好等于每个搜索词都好
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-1-03
source_time:
- 2246.032
- 2265.722
source_location: advanced-1-03 00:37:26–00:37:45
source_quote: 那那因为因为我们这里面是投放层级所以的话你就是看到有一些词组和广泛投放的好但是它其中不一定是哪一个词表现的好所以的话你这个还是要去结合到我们所有报告来进去看所以从同放层级的话你就可以针对那一些表现好的精准投放的词你可以去扩展它的词组和广泛
source_url: https://app.hannalink.com/academy/20250627/八大报表的分析.mp4
chunk_ids:
- ck-0a4665e5f277
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 看到广泛或词组投放整体好就认定其中所有词都好。
mechanism: 投放目标聚合了多个真实搜索词，需联看搜索词报告才能定位实际赢家和浪费。
warning_signs:
- 只有投放报告
- 未取真实客户搜索词
bound_to:
- T06
- T07
task_ids:
- T06
- T07
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce19 · 跨产品生搬硬套技巧

mechanism：相同技巧在不同需求和产品条件下可产生不同利润、份额和流量结果。

failure_mode：脱离经营方向、品类和资源复制广告技巧。

参考记录（非自动执行指令）：

```yaml
id: ce19
title: 跨产品生搬硬套技巧
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-02
source_time:
- 313.99
- 327.738
source_location: advanced-2-02 00:05:13–00:05:27
source_quote: 所以这个是一个很关键的你们不要生搬硬套了所以我这里总结一下就是阿波罗其实是更是一个数据化的一个方法那阿波罗广告它是针对于广告操作中的一套可量化和标准化的操作和分析体系
source_url: https://app.hannalink.com/academy/20250627/向利润出发1.mp4
chunk_ids:
- ck-5697208396e2
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 脱离经营方向、品类和资源复制广告技巧。
mechanism: 相同技巧在不同需求和产品条件下可产生不同利润、份额和流量结果。
warning_signs:
- 先挑技巧再问目标
- 照搬别人的预算和词表
bound_to:
- T01
- T02
task_ids:
- T01
- T02
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce20 · 强头部已经形成仍只靠狂烧广告

mechanism：新增流量获取成本、有限需求及头部优势可能让单纯广告投入难以达到经营目标。

failure_mode：已有强竞争壁垒却不评估资源和回本，继续猛投。

参考记录（非自动执行指令）：

```yaml
id: ce20
title: 强头部已经形成仍只靠狂烧广告
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-03
source_time:
- 960.0
- 963.738
source_location: advanced-2-03 00:16:00–00:16:03
source_quote: 狂烧广告狂烧广告不一定有效果首先第二个的话
source_url: https://app.hannalink.com/academy/20250627/向利润出发2.mp4
chunk_ids:
- ck-b720ae8d934e
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 已有强竞争壁垒却不评估资源和回本，继续猛投。
mechanism: 新增流量获取成本、有限需求及头部优势可能让单纯广告投入难以达到经营目标。
warning_signs:
- 没有回本约束
- 以为换技巧必能突破
bound_to:
- T01
- T02
- T10
task_ids:
- T01
- T02
- T10
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce21 · 低需求低目标却搭复杂架构

mechanism：管理成本和测试样本无法匹配复杂度，课程建议先简化并服从实际经营诉求。

failure_mode：目标量和市场空间都小仍建设复杂广告架构。

参考记录（非自动执行指令）：

```yaml
id: ce21
title: 低需求低目标却搭复杂架构
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-04
source_time:
- 1247.27
- 1260.0
source_location: advanced-2-04 00:20:47–00:21:00
source_quote: 所以如果我们的产品的天花板流量是很小的类目 A B A 排名大使很低那你不要搞太复杂的广告架构你跟我聊有没有自然订单那我觉得或者你本身要的单也不多
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
chunk_ids:
- ck-d7d665e16205
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 目标量和市场空间都小仍建设复杂广告架构。
mechanism: 管理成本和测试样本无法匹配复杂度，课程建议先简化并服从实际经营诉求。
warning_signs:
- 活动多但单量极少
- 为自然单叙事不断拆活动
bound_to:
- T01
- T04
task_ids:
- T01
- T04
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce22 · 海量词从高价向下测试

mechanism：许多投放各消耗少量昂贵点击却不出单，累积碎片支出；讲者主张有边界的低到高探索。

failure_mode：词多且转化低时，对全量词用高价起测。

参考记录（非自动执行指令）：

```yaml
id: ce22
title: 海量词从高价向下测试
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-04
source_time:
- 3160.944
- 3180.0
source_location: advanced-2-04 00:52:40–00:53:00
source_quote: 但是不建议你车那么多如果你海量测试的话是不建议用高网低色的海量测试如高网低色一定会导致大量的低点级不出单而且它花你的钱还不少所以的话如果你是海量测的话你一定是由低往高测然后的话平均
  C P C 百分之二十起色最大 C P C 你可以把它就停在百分之三十
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
chunk_ids:
- ck-7c1f274f1ab5
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 词多且转化低时，对全量词用高价起测。
mechanism: 许多投放各消耗少量昂贵点击却不出单，累积碎片支出；讲者主张有边界的低到高探索。
warning_signs:
- 大量低点击零单项
- 总测试花费高
bound_to:
- T03
- T04
- T08
task_ids:
- T03
- T04
- T08
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce23 · 低CVR长尾精准难积累样本

mechanism：单词月点击与所需平均出单点击不匹配，难在合理周期内观察和优化。

failure_mode：低CVR产品仅依靠每月极少点击的精准长尾完成目标。

参考记录（非自动执行指令）：

```yaml
id: ce23
title: 低CVR长尾精准难积累样本
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-04
source_time:
- 3240.0
- 3257.242
source_location: advanced-2-04 00:54:00–00:54:17
source_quote: 点都出一单的那一般大部分的有的常尾是在一个月里面也可以给到但是精准这个时候是有用的但是的话如果我是要一百个点击才能出一单的话在这边的话你投放一个精准它作用不一定很大因为可能一个月它只有四五个点击那这个词你就很难优化了能理解吧
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
chunk_ids:
- ck-7c1f274f1ab5
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 低CVR产品仅依靠每月极少点击的精准长尾完成目标。
mechanism: 单词月点击与所需平均出单点击不匹配，难在合理周期内观察和优化。
warning_signs:
- 月仅四五点击
- 需要上百点击才期望一单
bound_to:
- T03
- T04
task_ids:
- T03
- T04
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce24 · 无可比优势直接打头部ASIN

mechanism：购物比较时产品缺乏被选择的理由，流量相关不等于有转化竞争力。

failure_mode：价格和评分等都缺乏优势仍直接硬投头部ASIN。

参考记录（非自动执行指令）：

```yaml
id: ce24
title: 无可比优势直接打头部ASIN
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-3-03
source_time:
- 435.27
- 455.024
source_location: advanced-3-03 00:07:15–00:07:35
source_quote: 那你从 B S B S R 榜单里面来进行筛选的时候也可以那这个时候可能更多的你就可以去选取那一些客单价比较偏可能我们计算起来稍微会有一点点优势呢我们不能说客单价
  RATING 什么都没有优势我就直接上去怼去打了那这样情况下可能带来的转化也不是特别的好所以的话这个是我们所讲的
source_url: https://app.hannalink.com/academy/20250627/新品广告架构.mp4
chunk_ids:
- ck-e495a3d9b4a9
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 价格和评分等都缺乏优势仍直接硬投头部ASIN。
mechanism: 购物比较时产品缺乏被选择的理由，流量相关不等于有转化竞争力。
warning_signs:
- 只按BSR高选竞品
- 不比功能价格评价
bound_to:
- T02
- T14
task_ids:
- T02
- T14
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce25 · 历史赢家加预算后一定还是赢家

mechanism：加量后的流量和竞争条件会变化，讲者明确存在空烧与回报恶化风险。

failure_mode：把预算或位置调到历史好项后当成必然增收。

参考记录（非自动执行指令）：

```yaml
id: ce25
title: 历史赢家加预算后一定还是赢家
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-4-02
source_time:
- 1817.52
- 1834.458
source_location: advanced-4-02 00:30:17–00:30:34
source_quote: 设优点那缺点的话它会存在高风险性因为我们刚刚是说他现在表现好但是不一定我们加完了过之后他就一定会表现很好所以它是存在一定的风险性它不是一个确定百分百的所以可能也会存在高风险性空烧钱的一个情况
source_url: https://app.hannalink.com/academy/20250627/如何系统地优化Acos.mp4
chunk_ids:
- ck-6e7338bb879a
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 把预算或位置调到历史好项后当成必然增收。
mechanism: 加量后的流量和竞争条件会变化，讲者明确存在空烧与回报恶化风险。
warning_signs:
- 无限加价加预算
- 不设置复查和停止条件
bound_to:
- T08
- T10
task_ids:
- T08
- T10
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce26 · 样本不足就宣布新品推不动

mechanism：未积累足够点击，无法区分触达不足与转化竞争力问题。

failure_mode：仅有少量曝光和点击便认定产品推广失败。

参考记录（非自动执行指令）：

```yaml
id: ce26
title: 样本不足就宣布新品推不动
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-4-03
source_time:
- 2160.0
- 2176.112
source_location: advanced-4-03 00:36:00–00:36:16
source_quote: 曝光然后没有多少点击对吧这种情况你告诉我新品推不动那基本上你根本都没什么样本啊说明你就基本上没咋太去推呀没咋太去推呀所以这种情况下我没办法你不能直接去说你这个新品推不动而是你还没有怎么开去去推呢
source_url: https://app.hannalink.com/academy/20250627/场景性问题.mp4
chunk_ids:
- ck-691e72486111
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 仅有少量曝光和点击便认定产品推广失败。
mechanism: 未积累足够点击，无法区分触达不足与转化竞争力问题。
warning_signs:
- 几千曝光没有多少点击
- 无目标点击拆解
bound_to:
- T04
- T12
task_ids:
- T04
- T12
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce27 · 先定头部名次却不核可行性

mechanism：目标排名对应价格、款式、评价、库存及利润要求，定量目标必须回核可实现性。

failure_mode：只定小类第二或BSR目标，不评估产品和资源能否支持。

参考记录（非自动执行指令）：

```yaml
id: ce27
title: 先定头部名次却不核可行性
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-4-01
source_time:
- 180.0
- 197.338
source_location: advanced-4-01 00:03:00–00:03:17
source_quote: 这个目标但是你也要明确是我到底充多少能不能冲到那这个可能也是需要我们去考虑的东西啊不是说老板然后然后或者说我们就是自己去说啊我要给我这个产品冲到小类第二名小类第三名或冲到
  B S R
source_url: https://app.hannalink.com/academy/20250627/老品增量架构.mp4
chunk_ids:
- ck-5052443af6fa
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 只定小类第二或BSR目标，不评估产品和资源能否支持。
mechanism: 目标排名对应价格、款式、评价、库存及利润要求，定量目标必须回核可实现性。
warning_signs:
- 只有名次没有订单缺口
- 没看目标位置竞品条件
bound_to:
- T01
- T10
task_ids:
- T01
- T10
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。

### ce28 · 大词主流需求与自身细分产品错位

mechanism：词的表面相关性不保证对应的主流购买需求吻合，排名向前仍可能缺少自然选择。

failure_mode：18寸环形灯仅因ring light流量大就硬打主流10寸词。

参考记录（非自动执行指令）：

```yaml
id: ce28
title: 大词主流需求与自身细分产品错位
type: counter-example
evidence_kind: author_warning_or_explicit_caution
source_chapter: advanced-2-04
source_time:
- 398.928
- 413.472
source_location: advanced-2-04 00:06:38–00:06:53
source_quote: 不一定是那么好推上去之后你他的自然排名各方面可能对我们帮助也不是很大因为你可以看到毕竟它这款产品十寸它是更主流款我们的十八寸对于流量结构来说是没有那么主流的
source_url: https://app.hannalink.com/academy/20250627/向利润出发3.mp4
chunk_ids:
- ck-1350d126ed90
context_review: 已读引文及选定相邻语音；邻接窗口依机制所需扩展，未声称统一完整秒数。
failure_mode: 18寸环形灯仅因ring light流量大就硬打主流10寸词。
mechanism: 词的表面相关性不保证对应的主流购买需求吻合，排名向前仍可能缺少自然选择。
warning_signs:
- 只看搜索量
- 未核尺寸或套装需求
bound_to:
- T02
- T03
- T11
task_ids:
- T02
- T03
- T11
tags:
- counter-example
- amazon-ads
limitation: 解释与预警信号为整理者对该警告的操作化重述；不把经验机制写成已证明因果或无条件禁令。
```

处理理由：有来源价值，作为概览/术语/案例/边界保存，未独立通过为自动动作。


# 待核查与不进入自动执行的内容

本表区分课程来源缺口、数学/单位问题和当前政策未核实；不以用户确认替代验证。

| ID | 内容 | 来源与证据 | 缺口及处理 |
|---|---|---|---|
| N01 | 日预算=过去7天花费×0.75 | intermediate-18 02:54–03:19；03:10画面已核 | 周期单位缺失；不能把7天总额当每日额度。日均折算若另做，须标为整理者新推导，不称原公式正确。 |
| N02 | 原ACoS50%、新增20%、合并约10% | basic-09 07:46–08:15口述 | 若都是正销售额加权，结果须落在20%–50%；现有08:00画面是另一条正确的降CPC例题，未修复该说法，不采用该算例。 |
| N03 | 历史CPC散点拐点即最佳出价 | advanced-1-03 18:10–23:06 | 跨词/位置/时间的实际CPC分布不能识别调bid后的反事实点击与订单；仅作描述，不自动反推最优bid。 |
| N04 | IDR等专有工具评分 | advanced-2-01 20:00–22:51；2-04 22:31–23:00 | 未交付完整公式/校准；可接受用户提供的原工具字段并标注来源，不能自造分数或称官方指标。 |
| N05 | 新品/成熟、A/B/C量化分界 | advanced-2-03 39:15–41:56；advanced-3-02 02:37起 | A卖家月/日单位冲突；其余日单阈值依客单和市场。保留稳定性/管理资源的定性分支，不用统一硬阈值。 |
| N06 | 合理ACoS就是盈利线 | intermediate-15全课；advanced-4-02 19:35后 | 出单项CVR有选择偏差，建议bid不等于实际CPC；只能作显式假设的情景参考。盈利约束需用户真实价格、费用和利润目标。 |
| N07 | 预算公式保证50%日出单概率 | advanced-3-03 00:28–03:38；01:00画面 | 仅期望值与缓冲系数不能给出保证；不传播概率承诺。课内CPO=1/CVR需改用明确点击/单单位。 |
| N08 | 占90%点击商品数决定关键词自然排名门槛 | advanced-4-03 48:40–49:58 | 细分市场商品点击集中度与单词排名的粒度、排序维度不同；不设硬排名目标。 |
| N09 | 广告加预算必然释放自然单 | intermediate-20；advanced-4-03 44:23–48:39 | 缺可比归因和对照；预算增长率与订单增长率不能直接相减。只能作实验假设；口径不同不直接总单减广告单。 |
| N10 | 当前促销、竞价上限、归因期、字段与资格 | basic-01/05/07；advanced-1-01/02；advanced-4-02 | 本次只核对课程材料，未独立核实为2026当前政策。真实执行先按站点/广告类型查询当前后台或官方说明。 |
| N11 | 原版架构表、诊断表、周计划和客户账本 | 多课提及，见各模块source-notes | 未取得原始附件；若制作模板，明确为本次依据逻辑新建，不冒充原课附件或已核实客户数据。 |
| N12 | 源课口述相互矛盾 | basic-04自动匹配；advanced-2-04约31–32分IDR高低；中阶08/14新品路线 | 自动互补定义已用05:15画面纠正；IDR保留一致定义并记录冲突；新品不同路线按资格/预算/流量/样本条件评估，不抹平为唯一打法。 |
| N13 | 展示份额/名次直接跨天简单平均 | advanced-1-03 25:00起 | 简单均值只能称每日观测的未加权平均，不是整个期间总体份额或名次；没有分母不反推总体展示。 |
| N14 | 预计错失销售额直接转日预算 | advanced-1-03 48:30–53:20 | 平台模型估计、产品客单及周期都需明确；可做同单位情景，不能把周期总额直接作日额度或保证新增销售。 |
| N15 | 已购商品30%/70%阈值与替换主推 | advanced-1-03 64:20–68:50 | 比例分母、跨SKU归因与曝光差需核实；保留报告联看及验证后小批补投，不自动替换原推广ASIN。 |

上述项目不会编成缺条件仍可自动执行的能力。经核实的方法可在限定范围内保留；关键缺口在卡片和交付说明中可见。原课中涉及评论数量/直接评论/以好评压差评的建议不转成评价操纵动作，保留真实质量修复和合规渠道处理。
