---
name: competitive-analysis
description: 解析亚马逊竞品Excel并生成父子体、品牌集中度、关键词和可用VOC摘要的HTML/Excel对比报告。适用于已有竞品清单时的市场结构核对；产品需求、财务投入和样品验收衔接现有专门技能。
---

# 竞品调研与对比报告

以本次竞品样本为范围，生成可核对的市场结构报告。不能把样本覆盖写成全市场覆盖，也不能从集中度推断无专利、供应链成熟或低风险。

## 运行

使用Node.js和ExcelJS；在技能目录运行 `npm ci --ignore-scripts`。保留现有品类配置；新产品自动用 `config/_template.js` 创建通用配置，先分类核对再使用。

```bash
node run_all.js --src competitors.xlsx --product product_key --name "产品名" --data-dir ./data --out-dir ./output --as-of 2026-11-18 --skip-keywords --skip-images
node run_report.js product_key --data-dir ./data --out-dir ./output --as-of 2026-11-18 --skip-images
```

`--as-of` 是分析截至日，不是数据采集日。默认当日；回放历史需显式传入，原始数据周期另记。`--data-dir`仅存业务数据，代码和配置始终来自技能目录。没有src时可复用现有canonical groups文件。

## 数据与口径

- 表头规范化后精确别名匹配；重复同义列、错误ASIN、同子体跨父体或冲突快照停止并要求选择正确数据。不靠子串与列顺序猜父子体。
- 父体月销在父体内不重复相加。相同父体/子体去重；不同时间或来源的销量冲突不能直接合并。
- CR3/CR10按品牌聚合父体月销量，品牌缺失或销量缺失时待核实；集中度分档只是样本描述，不是投资评分。
- 新品按asOfDate和maxAgeMonths计算；当前月销不再除以上架月数，也不作为历史增长曲线。
- HTML与Excel共用最终SKU模型；销量加权均价=总收入/总数量，组合贡献率=总贡献利润/总收入。未知不填0。
- 旧品类配置的成本、费率、销量和SKU组合仅作估算情景；不称实际1688报价或官方FBA，不默认三个月备货，不预设启动资金。

## VOC、关键词与联网

已有VOC证据优先复用；五套VOC按任务选择，不设 `voc-product-strategist` 为必经步骤。摘要JSON只用于展示，不把摘要标签数量称独立评论频次。`--review-src`兼容旧规则摘要器，结果必须语义复核后使用，不能据此定量判断需求。

关键词联网使用 `mcp_helper.js`，只从 `SELLERSPRITE_SECRET_KEY` 读取密钥；可选 `SELLERSPRITE_MCP_URL` 为无查询参数的HTTPS端点。不要把凭据写入技能或日志。缺少接口时用 `--skip-keywords`；已有缓存会标记日期未核实，缺失、空结果、失败和部分失败分别显示。联网工具名、返回字段、分页和排序需在实际环境确认；本次仅做离线验证。

BSR是可选候选补充，不自动纳入市场统计：

```bash
node bsr_cross_validate.js --keyword "品类词" --competitors competitors.xlsx --data-dir ./data
```

输出保留parentAsin/childAsin；父体未知时保持未知，复核关联后再合并。候选检索不保证全量。不要上传真实业务输入、缓存图或凭据。

## 决策衔接

产品需求沿用现有VOC证据；利润、广告承受力和首批现金用 `amazon-product-economics`；规格、供应商和实测用 `amazon-product-sample-validation`。需重新做定位/SKU/组套时才选 `voc-product-strategist`。

交付HTML、Excel和pipeline_status；关键结论需附来源与缺失项。报告不自动批准投资或下单。
