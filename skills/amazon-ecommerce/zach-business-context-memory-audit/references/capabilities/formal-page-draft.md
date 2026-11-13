# 把来源证据编成可追溯业务页面草案

## R — Reading

补充来源：seller-second-brain@27cc63d0610a12f756df17eb0e35b197955dae62；手册09–11、14–17、20–24、附录B。

> Source digest 的价值是保存

## I — Interpretation

先确认这次记录围绕哪个产品、渠道、竞品或决策。
原始材料只提供证据，来源摘要压缩证据，正式页才承载已确认判断。
把当前结论与历史变化并排保存，避免新旧混淆。
用对象别名表和有类型关系连接其他页面。
未确认的推断和未知结果保留在Analysis与Open Threads。
输出的是待批准草案，页面存在不代表已同步索引或可被Agent召回。

## A1 — Application Example

原书虚构案例：厨房收纳盒因供应链约束维持预算，21天规则只是示例。合成演练：给定11月1日库存限制、11月8日解除及负责人批准恢复，当前结论写恢复可复核，Timeline保留先前暂停原因；不把旧暂停仍写当前结论。

## A2 — Future Trigger

用户要“把这次复盘写成第二大脑页面”“历史记录怎么变成能查的判断”“同一SKU有三个名字”时调用。已有页面召回表现检查由recall-eval-design处理。

## E — Execution

输入：材料文本、日期和来源、业务对象/别名、已确认结论及批准状态、目标归属。
1. 按raw/source digest/formal/governance分层；敏感凭据和实时明细不直接写入。
2. 列canonical id/aliases/type；别名冲突先标待解，不合并不同商品。
3. 分开Fact、Analysis、Seller Fit。证据不足不能写已确认结论。
4. 草拟frontmatter(type/object/owner/status/date)，Compiled Truth含适用条件与复核点，Key Links标关系，Evidence定位来源，Timeline保留决策/原因/结果，Open Threads列负责人/待查项（负责人未知写未知）。
5. 区分个人/业务归属，跨域迁移只提出脱敏草案；未批准status=draft。
输出：页面Markdown草案、resolver增量表、待确认清单。完成：当前结论不与历史冲突，事实逐项可回源；不实际同步/写服务。

## B — Boundary

不把作者示例团队阈值普遍化，不擅自批准正式页或共享个人记忆；不执行GBrain命令。书中个人记忆安全承诺需按实际服务和模型数据流验证。

来源许可与改编范围见随包资源NOTICE.md。

## 配套资源

路径相对于本文件；脚本需先检查运行条件，不因附带而自动执行。

- [resources/repository-supplement.md](../../resources/repository-supplement.md)
- [resources/NOTICE.md](../../resources/NOTICE.md)
