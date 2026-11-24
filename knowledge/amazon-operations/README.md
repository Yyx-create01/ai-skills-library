# 亚马逊运营统一知识库

更新时间：2026-11-24。本入口将课程、文章、方法卡和可执行Skill放在同一个任务目录，保留原文件、出处和适用边界。**这是一份知识导航，不是新增Skill。**

- [可搜索阅读入口](index.html)：下载后直接打开，无需登录、联网或本地服务。
- [64张方法卡白话版](METHODS-PLAIN.md)：什么时候用、准备什么、三步怎么做、教学例子及结果说明；页面默认先显示这一层。
- [机器可读总目录](catalog.json)：每条含用途、场景、原文路径、来源版本、关联入口和验证状态。
- [按运营场景查找](SCENARIOS.md)；[指标口径与冲突处理](BOUNDARIES.md)；[来源与覆盖范围](SOURCES.md)。
- [检索脚本](search.py)：`python search.py 低曝光`；`python search.py "ACoS 预算" --kind method-card`。

已登记 **64张核心方法卡**（Hanna 15、Zach 25、Apollo 24）、**56个正式Amazon Skill入口**，另附85份知识文档、22份文章/实现核对说明及1项仓库新增待登记入口。入口间可能互相关联，不能相加称为独立方法数量。

用户明确停用的四组旧书籍方法（共53个）已从统一检索和日常调用中移除。[名称与用途清单](../../reports/book-method-retirement-20261124.md)仅用于查看删除范围，不重新纳入知识。

日常 VOC 默认使用亚马逊商品评论；YouTube、Reddit、贴吧等站外材料使用独立的[站外 VOC 入口](../../skills/amazon-ecommerce/offsite-voc-research/SKILL.md)。

## 持续同步

- [亚马逊经营与广告统一复盘](https://github.com/Yyx-create01/ai-skills-library/blob/cb515f4b8265b43b631d196759166aeb06c3a38d/skills/amazon-ecommerce/amazon-operations-review/SKILL.md) — 先验收上次动作，再看本期问题。


- [持续同步规则](SYNC-POLICY.md)：后续相关知识默认更新本地入口、GBrain与用户GitHub，无需逐次确认。

## 复用方式

1. 先说明经营任务、站点、商品、时间和约束；从对应场景找方法卡。
2. 阅读完整卡片的输入、步骤、出处和边界，再选择关联Skill；关联仅表示场景相近。
3. 核对所需报表与工具。安装、入口静态检查、合成试跑、真实执行和经营收益是不同状态。
4. 新增知识按来源归档，在本目录登记稳定ID与场景；更新已有ID，不重复复制成多个新方法。不同作者观点并存，冲突保留证据。

GBrain统一路由实体：`knowledge/amazon-operations`。详细核心卡仍分别查 `knowledge/hanna`、`knowledge/zach-wechat`、`knowledge/apollo-wechat`；`grep`匹配事实中的连续子串。没有为本次目录声称开通向量检索，也没有将全部内容重新导入GBrain。

真实业务案例和其他项目的文件位置保留在本机 `PRIVATE-INDEX.md` 与私有入口中，不属于GitHub交付内容。未找到或无权读取的项目会明确标注，不代表已清空或已完整阅读。

## 维护与核验

总目录每条绑定源commit和文件哈希；修改源文件后须刷新总目录、页面与测试。运行 `python search.py --verify` 可检查条目、来源版本和内容SHA256。既有Zach第01/02/07/14/16篇继续排除。原始视频、完整转写及历史弃用草稿不纳入此目录。


## 阅读版维护

`reader_guides.py`保存64张既有方法卡的白话导读。更新后运行 `python reader_guides.py` 与 `python render.py`；目录原方法正文保留，教学例子明确标注虚构。页面默认看方法卡，其余资料通过类型筛选查看。
