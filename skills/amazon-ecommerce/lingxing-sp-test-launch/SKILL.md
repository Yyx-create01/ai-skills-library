---
name: lingxing-sp-test-launch
description: 通过领星 MCP 为审核后的词池分组创建或复核 SP 测试广告，区分词数与活动数、每日与累计预算，生成分批参数、保存逐项回执及成功ID，完成配置回查。适用于低价海铺、小预算关键词试投和中断续建；单独选词或否词使用对应技能。
---

# 领星 SP 小预算测试广告

把产品与预算要求变成可核验的 SP 关键词测试批次。基础 bid、广告位比例、词数和预算拆分按本次证据决定，不沿用旧案例数值。

## 操作前定位

- 使用已连接的领星 App：首次业务使用 `help`，按工具 ID `search`，再按实时 Schema `action`。不能把本地脚本当成已获授权的 API 客户端。
- 确认店铺、站点/币种、profile_id、父体、实际推广子 ASIN 与 MSKU。父体不能直接作为 SP 推广商品；核规格、颜色、包装数、库存与广告资格。
- 查现有广告组合，按产品和现有归属确认 ID；同名或归属冲突再问。不要把共享组合改成整个新测试批次的花费上限。
- 区分新增预算与原有预算；记录本轮可接受花费、结束日和复盘时间。已有明确授权沿用，不重复询问。累计上限的自动停止能力必须用当前接口核实；只有日预算时，说明它不是实际花费硬上限，落实用户认可的手动止损或其他可用方式。

## 竞价和广告位依据

先加总原始量再计算 CPC=花费/点击、CVR=订单/点击、CPA=花费/订单、ACoS=花费/销售额。零分母输出 null。不要平均各行 CPC/ACoS。

1. 按用户指定主窗口读取商品和相关活动表现；60/90天窗口不能自行缩成30天。未指定时按样本与阶段选择，必要时排除归因未成熟尾部；注明日期、归因口径。单品平均 CPC 是参考，不是每个新词的必需 bid。低预算也不等于必须低出价；同时考虑获量可能性、目标 CPA/ACoS 与广告前贡献。缺利润只能做成本描述，不宣称盈利。
2. 查询广告位报告时，ASIN 筛选可能仅筛出“包含该 ASIN 的活动”，返回值仍为整个活动。用广告商品报告核同一活动同一区间每个 SKU 的点击和花费。能证明目标 SKU 独占时才称单品证据；混投只能称活动/父体参考，不能按 SKU 销售占比分摊广告位。
3. 比较搜索顶部、其余搜索、商品页面的点击/订单、CPA、ACoS 和订单贡献。少量订单只支持受限探索，不证明稳定优势，也不推导最优溢价。历史已有溢价与词包选择会影响表现，相关性不等于广告位因果效果。
4. 展示叠加后的竞价：固定竞价且无其他加价时，广告位 bid=基础 bid×(1+溢价/100)。若有动态、受众或其他加价，须另核上界，不能直接称此值为最高竞价。独立关键词 bid 优先于组默认 bid；修改时保持两层一致或明确解释差异。

## 词表与执行

- 按产品事实筛词，区分历史搜索词、外部需求证据与人工组合；不能把人工长尾称为已验证流量词或赢家。
- 以文本、匹配方式、推广产品比对现有投放；精准与词组不因文本相同就自动当重复。用户明确保留同词新入口时记录授权，脚本用 allow_existing_overlap 与 existing_overlap_reason，不删除已有投放记录。跨匹配分流、迁移和源否词需要单独核命中范围。
- 先明确词数、活动数、每活动词数、每活动预算与日预算合计。按用户指定活动数分组，不能默认一词一活动。主预算=各活动预算之和，不能把每词显示的所属活动预算相加。用户改活动数/预算时重算合计，只有先前累计上限仍有歧义时才补一次必要澄清；已明确替代旧限制则直接沿用。
- 否词先核规格冲突、适用范围和可能误伤；目标精准词创建成功并回查后，才考虑给探索活动加精否。不要照搬案例否词。
- 先写计划 JSON，使用下面的预检脚本。脚本通过只代表本地结构通过，不代表广告授权或平台已接受。
- 常用顺序：创建暂停活动 → 创建组 → 添加实际 SKU → 添加关键词 → 核逐项结果并回查 → 添加经审阅否词 → 按当前授权启用。若用户已明确授权立即启用且止损安排已落实，回查成功后继续，不额外增加确认轮次。
- 保存每个成功 ID。部分失败只处理失败项；有待审批先取审批状态，超时先查询实际对象，不整批重建。接口业务条数上限不代表传输载荷上限，按UTF-8字节与条数双重拆包。关键词含斜杠或逗号等被拒时保留原词与提交词映射，核语义和重复后再补失败项，不自动重建全部对象。
- 只改本批对象；仅发送本次要改字段。`placementBidding` 用于普通广告位；未明确要求 SPV 视频时不得发送 `creativeBidAdjustments`。不附带分时基准字段，除非用户明确要求同步基准。
- 最后读活动、组、商品、关键词和否词报告，按实际 ID 核状态、组合、预算、bid、广告位、日期与数量；不能只凭 HTTP/外层 success 宣布完成。名称沿用创建结果，按需要说明其与现策略的差异。

具体工具映射和既有验收格式见 [references/mcp-workflow.md](references/mcp-workflow.md)；批量创建与恢复见 [references/batch-create.md](references/batch-create.md)。脚本不联网、不启用广告、不自动止损。目标CPA是观察目标，不能当作已部署硬封顶。

## 脚本

Python 3.10+，仅标准库。输入输出 JSON 使用 UTF-8；输出路径由调用者指定，业务回执留在本次任务目录。

```text
python scripts/sp_test.py preflight plan.json --out checked.json
python scripts/sp_test.py placements report.json --campaign-id 101 --out placement-summary.json
python scripts/sp_test.py verify plan.json readback.json --out verification.json
python scripts/sp_test.py requests plan.json readback.json --kind bids --out requests.json
python scripts/sp_batch.py group queue.json --settings settings.json --out plan.json
python scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage campaigns --out packets.json
python scripts/sp_batch.py record plan.json ledger.json packet.json receipt.json --out ledger.json
```

`sp_test.py` 支持固定与仅降低竞价、累计预算与已获授权的仅日预算模式。`sp_batch.py` 按主题和匹配分组，逐阶段生成暂停活动、组、SKU商品广告与关键词草案；`record`解析两类逐项回执，成功不重建、明确失败可补建、未知结果先回查。执行草案前仍须 `search` 核实时 Schema 和当前授权。

参考 [assets/example-plan.json](assets/example-plan.json) 填计划，里面全部是合成示例。不要将真实店铺 ID、利润、词表或回执写回 Skill 或提交到 GitHub。

交付说明包含实际创建/修改结果、依据及样本局限、预算和止损责任、结束日；未启用或未核验须明确说明。
