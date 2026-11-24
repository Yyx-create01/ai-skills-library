# Reddit→A+上下篇整合（2026-11-24）

将已读[上篇](https://mp.weixin.qq.com/s/Tf7oPTg3De8ACaE8Ez93cQ)与[下篇](https://mp.weixin.qq.com/s/NEVwgac8TFBrgsgDK4QqDQ)整合到既有 `apollo-skill-reddit-aplus-v1`。两个ZIP原始SHA256相同，29个成员内容无差异，保留一个入口；亚马逊62项、正式索引737项不变。

更新内容：问题面→卖点与人群→视觉系统→实际A+模块任务→底图、正式文案合成与逐图/整套验收；同步功能卡、分类导航、来源与机器索引。主分类继续为“商品图片、Bundle与站外内容”。

文章方法与代码明确分开：五步脚本输出方案、令牌、提示词、人工清单与可选基础验色；未实现竞品A+自动采集、绘图引擎、正式叠字或版面越界自动检测。默认图片位置还混合主图、副图、A+，不能称已复现下篇5张成品。

验证范围：入口元数据、上下篇链接、整合笔记与导航字段一致性、JSON/CSV解析、数量/分类无重复。Python脚本及规则JSON未改，沿用此前合成demo记录，未重复做相同运行测试。未调用在线服务、生成图片或修改商品页面，未转存公众号全文。

[完整整合笔记](../skills/amazon-ecommerce/apollo-skill-reddit-aplus-v1/references/article-notes.md) · [分类导航](../skills/amazon-ecommerce/README.md)。
