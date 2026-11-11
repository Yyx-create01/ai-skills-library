"""从已有打标数据重新生成洞察报告"""
import sys
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd
from src.user_persona_analyzer import analyze_user_personas
from src.insights_generator import calculate_stats_summary, generate_insights

# 加载已打标 CSV
csv_path = "output/焊锡_评论数据-评论分析项目-6.5/评论采集及打标数据_焊锡_评论数据.csv"
df = pd.read_csv(csv_path)
print(f"加载 {len(df)} 条打标评论")

# 构建 reviews 结构
tag_columns = [c for c in df.columns if any(
    prefix in c for prefix in
    ['人群_', '场景_', '功能_', '质量_', '服务_', '体验_', '竞品_', '复购_']
)]

reviews = []
for _, row in df.iterrows():
    tags = {}
    for col in tag_columns:
        val = row.get(col)
        if pd.notna(val) and str(val).strip():
            tags[col] = str(val).strip()

    sentiment = str(row.get('情感_总体评价', '')).strip() if pd.notna(row.get('情感_总体评价')) else ''
    body = str(row.get('评论内容', '')).strip() if pd.notna(row.get('评论内容')) else ''

    reviews.append({
        'body': body,
        'rating': int(row.get('星级', 0)) if pd.notna(row.get('星级')) else 0,
        'sentiment': sentiment,
        'tags': tags,
        'date': str(row.get('评论日期', '')) if pd.notna(row.get('评论日期')) else '',
        'author': str(row.get('评论者', '')) if pd.notna(row.get('评论者')) else '',
    })

print(f"构建 {len(reviews)} 条结构化评论")

# Phase 2: 用户画像
print("\n=== Phase 2: 用户画像 ===")
personas, golden_samples = analyze_user_personas(reviews)
print(f"识别到 {len(personas)} 个画像，{len(golden_samples)} 条黄金样本")

# Phase 3: 洞察报告
print("\n=== Phase 3: 洞察报告生成 ===")
stats = calculate_stats_summary(reviews)
print(f"统计完成，情感分布: {stats.get('sentiment', {})}")

insights_md = generate_insights(
    stats=stats,
    personas=personas,
    golden_samples=golden_samples,
    asin="B0B4W749G2"
)

if insights_md:
    output_path = "output/深度洞察分析报告_焊锡连接器.md"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(insights_md)
    print(f"\n✅ 报告已生成: {output_path}")
    print(f"   字数: {len(insights_md):,}")
else:
    print("\n❌ 报告生成失败")
