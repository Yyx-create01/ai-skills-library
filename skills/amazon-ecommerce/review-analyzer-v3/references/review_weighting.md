# 评论帮助度加权

review-analyzer v3 对每条评论计算 `review_weight`，用于统计聚合和频次计算。

## 核心理念

不是每条评论等权重。买家自己已经通过"有帮助"投票、带图/视频、Vine 身份等给评论投了票。

- 被 200 人标记"有帮助"的评论 → 观点代表市场共识 → 权重 ×3.0
- 未验证购买的评论 → 可能是竞品恶评或刷单 → 权重 ×0.3
- 什么都没有的普通评论 → 权重 = 1.0（不做调整）

## 信号来源（均来自 Amazon 导出 CSV 原生字段）

| 信号 | 列名（自动检测） | 调整方式 | 乘数 |
|------|-----------------|---------|:---:|
| helpful_votes ≥ 200 | HelpfulnessNumerator | 大量买家认同 | ×3.0 |
| helpful_votes ≥ 100 | HelpfulnessNumerator | 高共识 | ×2.5 |
| helpful_votes ≥ 50 | HelpfulnessNumerator | 中等共识 | ×2.0 |
| helpful_votes ≥ 10 | HelpfulnessNumerator | 轻度共识 | ×1.5 |
| helpful_votes ≥ 1 | HelpfulnessNumerator | 微弱共识 | ×1.2 |
| helpful_votes = 0 | HelpfulnessNumerator | 无认同信号 | ×1.0（不变） |
| 已验证购买 (Y) | Verified / VerifiedPurchase | 真实购买 | ×1.5 |
| Vine Voice | Vine | 官方邀请优质 Reviewer | ×1.2 |
| 含 3+ 张图片 | Images | 买家投入额外精力 | ×1.3 |
| 含 1-2 张图片 | Images | 有一定投入 | ×1.2 |
| 未验证购买 | Verified = N | 可能是虚假评论 | ×0.3 |

## 权重范围

- 最小值: 0.1（未验证购买 + 零票 = 基本忽略）
- 最大值: 3.0（200+ 票 + 已验证 + Vine + 带图 = 市场最强信号）
- 默认: 1.0（无任何信号的普通评论）

## 使用方式

### 统计聚合

打标后的频次统计使用加权计数而非原始计数：

```
weighted_count = Σ(review_weight) for each review tagged with this label
```

替代原来的：
```
raw_count = count of reviews tagged with this label
```

### Deep Mode (AI 直接读 CSV)

打标后的 CSV 包含 `review_weight` 列。AI 在深度分析时可以看到每条评论的权重，自然地将高权重评论的原话放在优先引用位置。

## 跨数据源兼容

- **Amazon 导出 CSV**: 自动检测 HelpfulnessNumerator / Verified 列
- **第三方工具导出**: 自动检测 helpful_votes / verified_purchase 等常见列名变体
- **自定义 CSV**: 如无任何质量列 → 所有评论权重 = 1.0，静默降级
- 权重计算失败不影响主流程 — 所有异常被静默捕获
