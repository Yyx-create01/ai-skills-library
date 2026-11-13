# 增量理解骨架

更新：2026-11-13；沿用原single输出。

# 仓库补充核查

来源：amazon-skills@db1f7d108eb8c43b6de36c6a3e230ebff107e227。

取得：skills/zach-sif-cvr-threshold-analyzer/SKILL.md, skills/zach-sif-cvr-threshold-analyzer/references/input_schema.md, skills/zach-sif-cvr-threshold-analyzer/references/threshold_method.md, skills/zach-sif-cvr-threshold-analyzer/scripts/analyze_cvr_rank_threshold.py。

新资料补齐日面板、排名事件、候选阈值统计和三线筛选。候选统计可手工复算precision/recall/Lift/F1；实际拟合需要连续业务日期、SIF覆盖、单ASIN、核心词及事件定义。样本内择优只生成预警候选，不证明因果或未来效果。

代码已取得，但不执行第三方脚本，不冒称回测实跑。P1上限48、跌5位、篮子30%都是实现定义；搜索展示并非固定48。代码把P1词未来排名缺失也判跌出，因此SIF缺日可能污染事件。必须先审数据覆盖。观察线/危险线可相同，不能人为强制排序。

同一数据集枚举并挑最佳阈值可能过拟合；低样本/缺SIF日/自然订单负调整日需要单列。不能把相关性预警叫亚马逊算法阈值。

验证：仅执行本地自写文档构建和官方cangjie编译。上游脚本未执行，未联网业务账户、未安装、未部署。合成任务实际输出与逐项复核见evals/supplement-outputs.md。无隔离基线或真实宿主触发测试。


关键任务：已有卡保持稳定ID并修订；新增卡见verified.yaml。来源分原文章与当前仓库；原始案例与合成任务分开记录。当前最重要边界为未执行上游代码、未部署/实跑业务服务、无隔离基线。

# 来源与改编声明

本资源由公开文章与Zach作者仓库蒸馏而来；改动包括任务范围收窄、合成案例、缺口与边界补充。
资料读取日期：2026-11-13。未安装或运行原作者代码，不代表作者背书。

原仓库：https://github.com/zach22-1999/amazon-skills
固定版本：db1f7d108eb8c43b6de36c6a3e230ebff107e227。
上游软件及随附文档MIT许可，Copyright (c) 2026 Zach。
许可文件全文见本资源目录UPSTREAM-LICENSE.txt；原文章与本次原创分析分别标注，不冒称全文转载权利。
