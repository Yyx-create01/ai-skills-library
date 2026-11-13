# 增量理解骨架

更新：2026-11-13；沿用原single输出。

# 仓库补充核查

来源：amazon-skills@db1f7d108eb8c43b6de36c6a3e230ebff107e227。

取得：skills/zach-seller-skill-creator/SKILL.md, skills/zach-seller-skill-creator/references/6问模板.md, skills/zach-seller-skill-creator/references/6问引导式流程.md, skills/zach-seller-skill-creator/references/skill写作指南.md。

六问不是一次性表单：按Q1→Q6逐题推进，每题检查具体性、矛盾、条件分支和输出落点。已有会话事实可引用，但不把空泛回答自动判完整。明确快速试点才降为Q1/Q3/Q6，并标其余待补。需求采集完成后，另行区分源码编写、with-skill/基线运行、评分及反馈循环。

取得源码后已能核对引导协议；未运行创建器的Python脚本、评分器、查看器或对比基线。源码开头“六问不能跳过”与后文快速三问存在表述张力，以明确列出的快速分支为限定例外。

把六问模板一把发给用户，会失去逐题补判断条件的过程；把“凭经验”写成自动化原则，输出仍不可验收。

验证：仅执行本地自写文档构建和官方cangjie编译。上游脚本未执行，未联网业务账户、未安装、未部署。合成任务实际输出与逐项复核见evals/supplement-outputs.md。无隔离基线或真实宿主触发测试。


关键任务：已有卡保持稳定ID并修订；新增卡见verified.yaml。来源分原文章与当前仓库；原始案例与合成任务分开记录。当前最重要边界为未执行上游代码、未部署/实跑业务服务、无隔离基线。

# 来源与改编声明

本资源由公开文章与Zach作者仓库蒸馏而来；改动包括任务范围收窄、合成案例、缺口与边界补充。
资料读取日期：2026-11-13。未安装或运行原作者代码，不代表作者背书。

原仓库：https://github.com/zach22-1999/amazon-skills
固定版本：db1f7d108eb8c43b6de36c6a3e230ebff107e227。
上游软件及随附文档MIT许可，Copyright (c) 2026 Zach。
许可文件全文见本资源目录UPSTREAM-LICENSE.txt；原文章与本次原创分析分别标注，不冒称全文转载权利。
