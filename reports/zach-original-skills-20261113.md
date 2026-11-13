# Zach作者原版Skill：收录、安装与验证

2026-11-13。新增8个作者原版Skill：amazon-skills中的7个亚马逊工具，加generic-skills中的zach-term-miner。原始文件逐字节保留，MIT归属与固定提交记录在各包UPSTREAM.json和_attribution/。

## 这次纠正了什么

- 公众号蒸馏的11项资料移入knowledge/zach-wechat/，不再出现在skills/和Skill机器目录中。
- 亚马逊导航从35项增加到42项：28项既有项目/工具、7项Hanna课程定制、7项Zach原版；不再用“正式”暗示来源或验收程度。
- 全库已收录717个入口、1290个Skill文件包；知识另计11项。仅说明收录口径，不声称717项已安装或全部实测。
- 本次8项已安装到本机Codex。下一轮对话可发现；当前会话可通过完整路径显式读取。

| 中文功能 | 原版入口 | 当前验证与依赖 |
|---|---|---|
| Sorftime选品调研与完整报告 | [zach-product-research](../skills/amazon-ecommerce/zach-product-research/SKILL.md) | 已通过作者示例渲染校验；当前会话无Sorftime工具，在线采集尚待连接。 |
| 评论、搜索与社区交叉验证功能需求 | [zach-feature-demand-validator](../skills/amazon-ecommerce/zach-feature-demand-validator/SKILL.md) | 评论证据包解析已运行；三路真实采集和整份需求判断未执行。 |
| BA热门搜索词与自家ASIN份额分析 | [zach-search-term-analyzer](../skills/amazon-ecommerce/zach-search-term-analyzer/SKILL.md) | 本地脚本和合成BA报表验证；BA份额系数不等于实际CVR，阈值为作者默认。 |
| 广告搜索词清洗、分类与决策报告 | [zach-search-term-report-analyzer](../skills/amazon-ecommerce/zach-search-term-report-analyzer/SKILL.md) | 作者107项本地测试通过；语义分类需AI或人工完成，输出候选不直接改广告。 |
| Listing前台巡检与搜索可见性检查 | [zach-listing-health-checker](../skills/amazon-ecommerce/zach-listing-health-checker/SKILL.md) | CLI与离线解析检查；真实Amazon访问可能受地区、验证码和页面结构影响，未宣称在线巡检跑通。 |
| 业务日报与SIF排名联合测算预警阈值 | [zach-sif-cvr-threshold-analyzer](../skills/amazon-ecommerce/zach-sif-cvr-threshold-analyzer/SKILL.md) | 作者5项本地测试通过，含样例端到端；真实分析仍需SIF缓存和业务报表。 |
| 把卖家工作流程编成可复用Skill | [zach-seller-skill-creator](../skills/amazon-ecommerce/zach-seller-skill-creator/SKILL.md) | UTF-8模式自校验通过；六问引导可用，Claude/API描述优化链尚未实测。 |
| 专业术语核验与提示词改写 | [zach-term-miner](../skills/development-automation/zach-term-miner/SKILL.md) | 作者29项校验、渲染及负向检查通过；实时来源核验需可用搜索工具。 |

## 本地验证

作者测试：广告搜索词107/107、CVR排名5/5、术语校验与渲染29/29。选品作者样例四件套生成与校验通过；评论来源包解析完成；卖家创建器UTF-8模式自校验通过。BA与前台检查补做离线样例/解析检查，BA合成两期报表七类分析通过、前台HTML解析通过；[安装核验明细](zach-original-validation.json)。

Python 3.12；所需pandas、numpy、openpyxl、BeautifulSoup、matplotlib、seaborn、PyYAML和anthropic SDK已检查。Windows运行含中文文件的脚本建议`python -X utf8`；原版脚本中的`python3`可替换为本机`python`。脚本路径使用实际Skill目录的完整路径。

Sorftime与SIF工具在当前会话不可用；选品在线采集需Sorftime，排名实盘分析需SIF缓存。Claude CLI及Anthropic SDK存在，但创建器的API描述优化与模型评测链未实际调用。前台真实Amazon抓取与实时来源核查未作为本次验收结论。

## 来源与范围

amazon-skills固定提交：`db1f7d108eb8c43b6de36c6a3e230ebff107e227`；generic-skills固定提交：`59d5974184cebb4663210009d1c132ab034965d5`。已核对与作者当前main一致。

generic-skills中的leadership-coach与md-html不在本批明确运营工具范围，未额外安装。seller-second-brain是手册来源，本批不把它伪装成独立Skill，也不安装上游GBrain平台。

[作者原版机器目录](../curated/zach-upstream-originals.json) · [知识目录](../curated/zach-knowledge-index.json)
