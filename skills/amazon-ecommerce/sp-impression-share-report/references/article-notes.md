# SP搜索词曝光份额体检：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[介绍文章已被发布者删除](https://mp.weixin.qq.com/s/25RM_u8R9wa_SnMAwiVEog)。阅读状态：页面显示已被发布者删除，未读取正文。

原包目录：`apollo-skill-impression-share-v1`；原调用名：`sp-impression-share-report`；本库调用名：`sp-impression-share-report`。

输入：同站点同窗口SP搜索词曝光份额CSV，含IS/ISR与表现列。

输出：词级汇总、份额分档、SP广告曝光池估计与竞争位置读数。

- 文章链接页面明确已删除，本轮未读到正文；理解基于SKILL/README/方法文档和脚本。
- 每词IS/ISR唯一且窗口一致后才反推SP广告曝光池；不是搜索量或全站规模。跨日/活动原生口径需以报表定义核对，不强称品牌级。
- TARGET_ACOS=35是占位非用户目标；卡方p值不能把观察性差异变成因果/业务已证实，同词行数不能证明自我抬价或无损合并。
- 图表模板含作者固定案例数字，必须全部替换；飞书助手是原环境说明，本轮未验证可用连接器，不默认建文档或发送消息。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

兼容修复：默认输出改为当前目录out；--check不建输出目录；完整分析强制预检；日期/站点缺列标未知；显著性比较空组跳过，并改为观察性差异措辞。
