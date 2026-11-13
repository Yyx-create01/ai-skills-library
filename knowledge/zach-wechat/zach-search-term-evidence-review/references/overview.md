# 增量理解骨架

更新：2026-11-13；沿用原single输出。

# 仓库补充核查

来源：amazon-skills@db1f7d108eb8c43b6de36c6a3e230ebff107e227。

取得：skills/zach-search-term-report-analyzer/SKILL.md, skills/zach-search-term-report-analyzer/references/architecture.md, skills/zach-search-term-report-analyzer/references/decision_rules.md, skills/zach-search-term-report-analyzer/references/term_classification.md, skills/zach-search-term-report-analyzer/scripts/finalize_search_term_report.py, skills/zach-search-term-report-analyzer/scripts/prepare_search_term_analysis.py, skills/zach-search-term-analyzer/SKILL.md。

当前仓库v2把清洗聚合、AI词根分类、决策渲染分为A/B/C。硬标签优先于单词覆盖，单词覆盖优先于词根分类；term点击≥8用term，未达且root点击≥12用root，否则pool。品牌、竞品、ASIN串号词先于普通效率判断。pool单独披露，不冒充逐词可判。

文章固定30天基准、八类词，与当前仓库v2整份total基准、七类词不同，不可静默混搭。BA Top Search Terms入口另属市场份额分析，不能当PPC广告搜索词报告。阈值8/12/$15等只是本commit默认，不是平台官方或通用品类规律。

只看词根汇总可能把成员语义差异抹平；必须允许term override。Listing token子串覆盖只是实现启发式，不能证明产品能力。

验证：仅执行本地自写文档构建和官方cangjie编译。上游脚本未执行，未联网业务账户、未安装、未部署。合成任务实际输出与逐项复核见evals/supplement-outputs.md。无隔离基线或真实宿主触发测试。


关键任务：已有卡保持稳定ID并修订；新增卡见verified.yaml。来源分原文章与当前仓库；原始案例与合成任务分开记录。当前最重要边界为未执行上游代码、未部署/实跑业务服务、无隔离基线。

# 来源与改编声明

本资源由公开文章与Zach作者仓库蒸馏而来；改动包括任务范围收窄、合成案例、缺口与边界补充。
资料读取日期：2026-11-13。未安装或运行原作者代码，不代表作者背书。

原仓库：https://github.com/zach22-1999/amazon-skills
固定版本：db1f7d108eb8c43b6de36c6a3e230ebff107e227。
上游软件及随附文档MIT许可，Copyright (c) 2026 Zach。
许可文件全文见本资源目录UPSTREAM-LICENSE.txt；原文章与本次原创分析分别标注，不冒称全文转载权利。
