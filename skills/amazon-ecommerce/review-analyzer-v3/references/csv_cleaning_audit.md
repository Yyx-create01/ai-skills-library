# CSV 清洗审计

> Phase 0 前置步骤。在打标之前执行，确保"进去多少行 = 出来多少行"，噪音行被标注而非静默丢弃。

## 审计清单

### 1. 行数对账

```
原始 CSV 行数: N
有效评论行: M (有 review_id + body 非空 + rating 有效)
噪音行: K (标注原因)
N = M + K ✓
```

### 2. 噪音行分类

| 噪音类型 | 标注 | 示例 |
|---------|------|------|
| 纯物流投诉 | `noise:logistics` | "快递太慢" |
| 纯价格抱怨 | `noise:price_only` | "太贵了" |
| 纯客服投诉 | `noise:service_only` | "客服不理人" |
| 无关内容 | `noise:unrelated` | 空白行、乱码 |
| 疑似重复 | `noise:duplicate` | 完全相同的 review_id |
| 多产品混淆 | `noise:multi_product` | 一条评论讨论两个不同 ASIN 的产品 |

### 3. 字段映射

确认以下字段存在且可用：
- review_id（唯一标识）
- body（评论正文）
- rating（1-5 星）
- review_date（可选，影响时间趋势分析）

### 4. 输出

- `csv_cleaning_audit.csv`：原始行 + `effective_status` + `noise_reason` 列
- 清洗后的评论池只包含 `effective_status = effective` 的行
- 噪音行保留在审计文件中，不进入打标

## 执行时机

```
Phase 0: CSV 清洗审计
  ↓
Phase 1: 打标（仅对 effective 行）
  ↓
Phase 1.5: 买前不确定性提取
  ...
```
