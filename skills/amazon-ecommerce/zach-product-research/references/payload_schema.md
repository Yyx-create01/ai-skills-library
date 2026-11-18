# 统一数据包 Schema

`render_deliverables.py` 使用统一 JSON 数据包作为输入。

## 最小结构

```json
{
  "metadata": {
    "brand": "AORYVIC",
    "category": "wood-furniture-legs",
    "version": "v1_20260311",
    "date": "20260311",
    "site": "US",
    "keyword": "wood-furniture-legs",
    "created": "2026-03-11 16:35",
    "topic": "AORYVIC Wood Furniture Legs Sofa Legs",
    "type": "选品报告",
    "data_sources": [
      "sorftime MCP: category_report",
      "sorftime MCP: keyword_detail"
    ]
  },
  "report_markdown": "# 正式报告正文",
  "report_html": "<!doctype html>...</html>",
  "excel_sheets": {
    "数据来源说明": [],
    "市场概况": []
  },
  "artifacts": {
    "top100_raw.json": [],
    "cross_analysis.json": {}
  }
}
```

## 强制规则

- `metadata` 不可缺
- `data_sources` 必须是非空数组
- `excel_sheets` 第一个 key 必须是 `数据来源说明`
- 输出目录由 metadata 计算，不允许 payload 中自定义任意路径

## 必选扩展

- `excel_sheets` 必须包含 `关键词对比_分段`、`新品分析`、`竞品选择逻辑`、`竞品差评摘要`
- `excel_sheets` 必须包含 `品牌_竞品格局`、`进入壁垒评估`、`Go-NoGo评分卡`
- `artifacts` 至少保留 `top100_raw.json` 与一个分析类 JSON

## 推荐扩展

- `excel_sheets` 可按实际调用补充 `1688参考`
- `artifacts` 可追加 `voc_analysis.json`、`keyword_details.json`、`new_product_analysis.json`


## 知识产权筛查扩展（正式拓品交付必做）

按 [ip-screening.md](ip-screening.md) 执行Step 2.5，使用现有字段接入，不修改schema版本或10章结构。`metadata.data_sources`记录实际查询来源；`artifacts["ip_screening.json"]`保存检索、权利记录与逐款开发判断；`excel_sheets`增加「知识产权检索记录」「知识产权方案比对」。

v2在`ch09.barriers`、`ch09.verdict_detail`、`ch09.risks`及核心摘要记录范围、筛查状态与开发限制；v1在MD/HTML决策区写同样内容。市场高分不能抵消未解决权利风险。渲染器只检验既有数据结构，须另做Step 2.5的事实与覆盖检查。未检索或访问受限可据实交付待核实结论，不得写成无风险或开发已获放行。
