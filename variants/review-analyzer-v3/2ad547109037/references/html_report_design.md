# HTML 报告设计系统 V2

> 每次生成 `深度洞察报告.html` 时按此模板渲染，不重新发明样式。

## 硬规则

1. **自包含单文件**：所有 CSS 内联、Chart.js CDN、图片 base64，零外部依赖
2. **吸顶导航**：position:sticky 导航栏，每个 section 有锚点
3. **颜色语义固定**：红=缺陷/风险，绿=驱动/成功，琥珀=降级/边界，蓝=洞察/框架
4. **每个模块带 💬白话**
5. **每个 ASIN 做成可点击链接**
6. **不暴露本地绝对路径**

## 设计令牌

```css
:root {
  --ink: #14181f; --ink2: #3d4554; --mut: #6b7280;
  --bg: #eef0f4; --card: #ffffff; --line: #e5e8ee;
  --blue: #2563eb; --blue-bg: #eff4ff; --blue-bd: #c7d7fe;
  --green: #16803c; --green-bg: #edfaf1;
  --red: #b42318; --red-bg: #fdf1f0;
  --amber: #b54708; --amber-bg: #fdf6ec;
  --navy: #101828; --navy2: #1d2939;
}
```

## 页面骨架（按此顺序，不可删减）

```
1. hero     — 深色渐变头图：标题 + 版本徽章 + ASIN·品牌·数据量胶囊
2. status   — 状态卡：PASS/DEGRADED/FAIL + 四行 grid（数据体检/新鲜度/降级风险/下一步）
3. stickybar — 吸顶导航：报告名 + 状态徽章 + 章节胶囊锚点（position:sticky; top:0）
4. deg      — 琥珀色降级声明条
5. thesis   — 第一屏判断：蓝色渐变卡 + 💬白话
6. sec ×N   — 每个分析模块一张白色卡片：
              .sec-hd（编号章 §n + h2 标题）→ 💬白话 → 正文
7. foot     — 页脚：SSOT 指向 + 证据纪律 + 生成时间
```

## 组件规范

- **表格**：border-collapse:separate + 圆角 10px + 斑马纹
- **痛点榜**：P0行浅红底、P1行浅橙底、绿色[仍活跃]标签、红色[疑似已修]
- **引文卡**：`> 原文` → id 行（等宽蓝色胶囊 + ★ + BRAND + ASIN link）→ 边界灰斜体
- **ASIN**: `<a class="asin" href="https://www.amazon.com/dp/{ASIN}" target="_blank">{ASIN}</a>`
- **问题分拣四格**：CSS grid 2×2，绿/琥珀/蓝/红四色底
- **画像卡**：border-left 蓝色竖条 + evidence_level 标签
- **KPI 卡片**：grid 自适应，红/橙/绿/蓝数值色

## 禁止

- 为了缩短页面而合并标准模块
- 把 任务链+问题分拣 合并
- 在 stickybar 隐藏标准章节锚点
- 暴露本地路径如 `/Users/...`
