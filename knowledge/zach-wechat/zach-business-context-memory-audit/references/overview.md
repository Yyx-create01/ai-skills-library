# 增量理解骨架

更新：2026-11-13；沿用原single输出。

# 仓库补充核查

来源：seller-second-brain@27cc63d0610a12f756df17eb0e35b197955dae62。

取得：book/seller-second-brain.md, LICENSE.md。

全文00–26和附录A–F补齐：先确定业务对象和别名，分raw/source digest/formal/governance；formal页保留Compiled Truth、Key Links、Fact、Analysis、Seller Fit、Open Threads、Timeline。先用20条低风险样本和10个验证问题验证召回，不把安装成功当有效。业务/个人记忆分开，正式写入有人负责。

已读取完整Markdown手册，非只读介绍文章；本文是作者独立解读，技术命令与安全断言未对当前GBrain上游逐项核实。个人本地存储不保证模型调用、embedding或HTTP接入不传数据；不能照抄“无需权限管理/数据不走公网”为安全承诺。

只保存最新结论会丢历史，只存流水会找不到当前状态；把未确认推断升正式页会让错误被反复召回。

验证：仅执行本地自写文档构建和官方cangjie编译。上游脚本未执行，未联网业务账户、未安装、未部署。合成任务实际输出与逐项复核见evals/supplement-outputs.md。无隔离基线或真实宿主触发测试。


关键任务：已有卡保持稳定ID并修订；新增卡见verified.yaml。来源分原文章与当前仓库；原始案例与合成任务分开记录。当前最重要边界为未执行上游代码、未部署/实跑业务服务、无隔离基线。

# 来源与改编声明

本资源由公开文章与Zach作者仓库蒸馏而来；改动包括任务范围收窄、合成案例、缺口与边界补充。
资料读取日期：2026-11-13。未安装或运行原作者代码，不代表作者背书。

原手册：《卖家第二大脑：GBrain实战笔记》，Zach的进化笔记，v2.0。
原仓库：https://github.com/zach22-1999/seller-second-brain
固定版本：27cc63d0610a12f756df17eb0e35b197955dae62。
本篇手册派生的能力卡、摘要、资源依Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International提供。
许可全文及条款：https://creativecommons.org/licenses/by-nc-sa/4.0/
更改说明：原文改写为有限任务卡；加入合成演练、输入输出契约和技术/数据边界批判；未重印整本手册到compiled包。
上游garrytan/gbrain的软件MIT许可与本手册CC BY-NC-SA4.0不同，不能互相替代。
