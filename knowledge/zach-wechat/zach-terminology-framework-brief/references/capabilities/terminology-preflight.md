# 任务前的专业术语准备

## R — Reading

来源：公众号第04节；补充 generic-skills/skills/zach-term-miner/SKILL.md 第二步、硬规则与 规则文件 term-selection-rubric.md，commit 59d5974184cebb4663210009d1c132ab034965d5。

> 一个术语值得进最终清单，只看一条：**AI 看到它，输出方式会变。**

> **没有联网或搜索工具时**：所有行业术语标 `unverified`，在 HTML 顶部提示「本次未联网核验，请自行确认来源」，照样出完整产物。不能因为核验不了就不给东西。

## I — Interpretation

先把任务、材料和领域说清，再反推能改变分析结构的术语。
候选不是最终清单，工具名、装饰性行话和无关框架应删掉。
定义来自证据；这个定义对当前任务有什么用，是另一个判断。
有来源不等于已核验：一至三级来源且定义匹配才标verified；二手解释标source_defined。
用户内部说法可保留为private，但要写非行业共识。
无网时仍交付学习草稿，所有行业词待核验，不能把猜到的网址当核验。
每个词要有大白话与术语版对照，压缩描述同时保留输入、输出与证据要求。
学习顺序先框架后标准，通常合计约30分钟；只完成准备，不执行原任务。
源码、Schema和示例已取得，原工具渲染及宿主触发本轮没有运行验证。

## A1 — Application Example

原作者演示（仓库 prompt-rewrite-guide.md）：把泛问评论人群/场景/痛点，压缩成JTBD（Jobs To Be Done）分析，并保留“每条建议附评论原文证据”。仓库也给出review-mining、listing-bullets、non-ecommerce三个JSON与HTML例题；其中verified是作者样例标签，本轮没有重查它们引用的原始论文，不继承为本轮核验结果。

合成演练已另存evals/supplement：杯子评论与卖点准备任务选JTBD和FABE两词，仅按本轮读到的作者二手解释标source_defined。无网边界则两词全部unverified，仍交付对照和30分钟学习草稿；未分析真实评论或写真实五点。

## A2 — Future Trigger

用户说“术语挖掘/term mining”“做这件事前需要懂什么”“把大白话改成专业prompt”，且需要准备而非立即执行任务时使用。
适合陌生领域前置学习、定义混用、提示词遗漏维度、需区分已核验与待核词的场景。
普通单词释义不需完整流程；用户明确要直接分析评论或写五点时分别路由jtbd-review-evidence、fabe-listing-draft。
本卡可交付JSON与离线HTML学习稿；不能以本卡准备材料冒充原任务完成。

## E — Execution

输入：goal任务、known已有材料/概念、domain领域；缺一两项最多追问一轮两个问题；用户要求直接来则把合理假设写task.assumptions，不再追问。
1. 反推10–15个候选，逐项问“会让分析增加哪一维度”，删软件名、装饰词、无关框架与用户已熟练常识；默认5个，最多8个，必要不足5个不凑数。输出选择与淘汰理由。
2. 逐词实际读取定义来源，按原创论文/标准→原作者/权威/经典著作→官方文档→可靠二手解释核验。verified仅限前三类且语境一致；source_defined用于二手解释；private须user_material及“非行业共识”；不能确认或定义冲突标unverified。记录标题、类型、可得作者/年份/URL；URL存在或样例自称核验不算核验。
3. 每词一句话定义、英文原名、why_for_this_task独立说明。每组最多两个相关术语，写plain_prompt、term_prompt、added_dimensions；术语版应更短但不丢数据范围、输出、证据与限制。每个词至少覆盖一组。
4. 先学习改变结构的框架，再学习标准或区别词；逐词minutes与顺序原因，默认合计30分钟。仓库脚本仅限制总量≤40，Schema也不能代替本步骤的教学判断。
5. 按随包term-prompt-pack.schema.json输出JSON，核对id引用、状态计数、private来源、每词对照与学习覆盖、prompt长度、分钟总量。无网时industry terms全部unverified并顶部注明；为匹配原工具数据结构，候选可仍存terms但必须标待核验，不能当正式已核词。顶层unverified存额外被搁置候选，不重复同一词，summary.unverified=terms内待核数+顶层待核条数。
6. 交付单文件HTML或JSON+HTML草稿，含任务/假设、术语与状态、prompt对照、学习路径、待核区。离线稿用转义文本、无外部资源；需运行原渲染器时先审查代码并另核执行授权。实际未测试手机/打印/复制时明确未测，不称验收通过。
输出：候选取舍、合同JSON、学习HTML（或明确未渲染状态）、证据缺口。完成后停止，不执行原任务，不承诺准确率、排名或节省轮次。

## B — Boundary

源码可得不等于已安装或可在当前宿主运行。文案“unverified只进待核区”与离线例题允许terms中unverified存在表达差异；本卡遵循不冒称核验的共同约束，并在HTML明确区分。Schema通过不能证明来源可靠、定义正确、内容充分或页面手机打印无误。原作者三个例题的来源状态是例题内容，不能复制为当前联网核验事实。术语首次出现定义清楚，不堆黑话；框架名称不替代业务事实。任何可执行脚本先作资料审查，未运行不报测试通过。

## 配套资源

路径相对于本文件；脚本需先检查运行条件，不因附带而自动执行。

- [resources/term-prompt-pack.schema.json](../../resources/term-prompt-pack.schema.json)
- [resources/term-pack-contract.md](../../resources/term-pack-contract.md)
- [resources/upstream-license.txt](../../resources/upstream-license.txt)
