---
name: amazon-listing-monitor
description: 检查亚马逊前台页面当前健康状态或持续比较页面变化，覆盖价格、Buy Box、卖家、配送、搜索可见性及本地SQLite快照。适用于上架验收、页面异常排查和持续监控；内容问答与搜索意图审计用amazon-ai-listing-auditor。
---

# Listing巡检与变化监控

已吸收zach-listing-health-checker。一个入口，两种模式；立即检查不依赖飞书、GitHub部署或其他Skill。

## 立即检查

输入ASIN、站点，可选期望卖家、关键词、配送位置和本次输出目录。按[巡检方法](references/health-check.md)检查前台实际可见内容；脚本在本Skill的scripts目录：

```bash
python scripts/run_health_check.py --asins B0XXXXXXXX --site US --output-dir <work/report>
```

可加`--seller`、`--keywords`。`fetch_amazon_page.py`和`fetch_amazon_search.py`分别输出JSON。HTTP抓取可能缺动态内容或遇验证码；不可把抓取失败当商品下架、缺字段当异常实锤，也不能保证邮编设置实际生效。报告记录站点、实际可确认的配送位置、采集时间、原页面及缺失信息。脚本启发式异常需复核，不承诺跨站点价格/配送解析准确。

## 持续比较

使用[snapshot-monitor.md](references/snapshot-monitor.md)定义的快照运行`scripts/compare_snapshots.py`。本地SQLite保存确认身份且成功采集的基线，第一次只建基线，后续输出变化JSON。失败/验证码/身份不明不覆盖基线；标题和价格同时变动要报告待核，不能静默忽略。站点、配送位置和身份保持相同后再比较。

```bash
python scripts/compare_snapshots.py <work/snapshot.json> --db <work/baseline.db> --output <work/changes.json>
```

这里只运行一次；用户要求定时或通知时才配置调度和目标渠道。飞书部署经验见[历史参考](references/deployment-notes.md)，它不是现成已部署服务。不要默认发送消息、写飞书表、创建定时任务或公开业务快照；按用户当前授权进行具体配置。飞书凭据、真实ASIN台账和baseline.db不提交技能库。

## 输出与边界

当前状态、证据/采集限制、与基线差异、需要复核的问题、处理建议。持续监控的比较脚本不采集网页、不发通知；网页采集由随包工具或用户可用工具完成。抓取确认不了目标ASIN时输出采集/身份异常，不伪造可售结论。

Zach原始抓取和巡检代码及MIT许可保留，来源见UPSTREAM.json。新增比较器经过离线合成测试；未宣称真实Amazon、飞书或定时部署已跑通。
