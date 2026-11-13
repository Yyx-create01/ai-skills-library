# 复算CVR候选阈值的预警统计并核对选线

## R — Reading

补充来源：amazon-skills@db1f7d108eb8c43b6de36c6a3e230ebff107e227；threshold_method.md；analyze_cvr_rank_threshold.py build_candidate_row/choose_thresholds。

> 召回率 = 命中天数 / 真实波动天数

## I — Interpretation

把一个候选CVR阈值当成二分类预警器。
同一个事件定义和滞后窗口里，分清可评价天数、事件、触发和命中。
先复算precision、recall、Lift和F1，再看代码门槛。
观察线和危险线的选择目标不同，但都以样本统计为依据。
缺基础计数或没有稳定候选时保留未选中状态。
样本内最佳结果不能保证未来，也不能证明CVR导致排名变化。

## A1 — Application Example

原方法例题17触发9命中、15事件得52.94% precision和60% recall。合成演练：30个可评价日、10事件、8触发6命中，则precision75%、recall60%、base33.33%、Lift2.25、F1=2/3；当前代码观察/危险均可选择它。

## A2 — Future Trigger

用户已有CVR候选表要“核一下命中率召回率”“为什么没选到危险线”“三线为什么相同”时调用。原始报表预处理用cvr-input-audit；本卡不从缺口数据直接拟合完整阈值。

## E — Execution

输入：每候选metric、threshold(小数)、lag(0/1/2)、可评价日N、事件E、触发T、命中TP；所有计数同一范围。
1. 验证0≤TP≤min(T,E)且T+E-TP≤N；N>0。事件定义和SIF缺日已审核，否则暂停。
2. base=E/N；precision=TP/T、recall=TP/E；F1=2PR/(P+R)；Lift=P/base。分母0时写不可评价，不输出无穷大。显示百分比保留2位，排序用未舍入值（显示为本卡实现约定）。
3. 按当前commit门槛：viable要求T≥4且E≥4。观察候选metric=cvr、recall≥0.55、precision≥base、Lift≥1.15，按(F1,recall,precision,-threshold)降序。危险候选metric=cvr、precision≥max(0.50,base×1.25)、Lift≥1.20，按(F1,precision,Lift,T)降序。广告确认metric=ad_cvr、precision≥base×1.20、Lift≥1.20，按(F1,precision,Lift)降序。完全平手保留并标受输入顺序影响。
4. 没候选写未找到足够稳健的阈值；可共用同一候选，不强制三线不同。少于21日只交复算与小样本警告，不宣称稳定。
输出：候选公式复算表、门槛逐条结果、选线或未选原因、数据/过拟合风险。

## B — Boundary

仅核对候选计数和当前版本选择逻辑，不重建全部稳定词篮子/事件生成器；不解释成官方算法、不执行预算价格调整。事件样本相关、缺数据偏差和样本内择优仍需独立时间验证。

来源许可与改编范围见随包资源NOTICE.md。

## 配套资源

路径相对于本文件；脚本需先检查运行条件，不因附带而自动执行。

- [resources/repository-supplement.md](../../resources/repository-supplement.md)
- [resources/NOTICE.md](../../resources/NOTICE.md)
- [resources/UPSTREAM-LICENSE.txt](../../resources/UPSTREAM-LICENSE.txt)
