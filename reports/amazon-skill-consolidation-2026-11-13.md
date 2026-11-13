# 亚马逊Skill精简与运行资源恢复

日期：2026-11-13。按用户授权精简5项重复入口，搜索C/D盘完整资源并补回两套项目。原项目目录不改动，Git历史不重写。

| 停用入口 | 保留入口 | 保存的独有方法 |
|---|---|---|
| clearance-sales-boost | amazon-clearance-jp-us | Outlet、Coupon、正常销售、清货、移除统一净回收比较 |
| amazon-listing-writer | listing-optimizer | 买家问题→直接答案→事实证据→页面模块 |
| amz-title-optimize | listing-optimizer | 只改标题模式、SellerSprite选词、CTR/SEO两版 |
| ecommerce-related-traffic-optimizer | keyword-asset-library | 多ASIN词群领地、六意图、重叠/缺口/互补矩阵 |
| notable-arrivals-checker | amazon-ai-listing-auditor | 新品页面准备检查；移除无当前依据的获标概率模型 |

正式亚马逊入口35→30，全库正式709→704，物理包1293→1288。11个Zach草稿保持另列，其中亚马逊9个、通用开发2个；本轮不晋级草稿。旧店铺专用清货脚本、真实记录和历史报告不搬入保留包；清货方法及现有逐SKU引擎继续可用。

## 找回两套完整资源

- `amazon-listing-generator`：来自本机D盘原listing-generator项目。恢复8个TS模块的源码与重新编译JS、字段文档、schema、规则及可选扩展/采集服务源码。阶段2→契约→模型生成文案→后处理→独立校验；list-gen不是内容生成器。
- `review-analyzer-v3`：来自本机D盘原“优化标题亮点五点”项目。恢复main.py、render_html.py、通用src、提示词、references、deep-voc模板与离线测试，保留原MIT许可。
- 不包含node_modules、虚拟环境、账号密钥、真实评论/账本/图片/报告、浏览器Cookie、原课程视频或整份转写。旧构建日志移除，产品schema示例改成明确合成数据，旧默认店铺品牌改为显式输入。
- 原项目入口与本轮资源哈希的详细对照仅保存在本地审计文件，仓库不发布机器路径清单。

## 本轮验证

- 8个TS模块从当前源码重新编译通过，52个Python文件语法解析通过。
- VOC的13个unittest通过：字段/身份映射、父体去重与竞品分流、行为证据、搜索词语义边界、补充证据隔离。CLI帮助和通用HTML合成数据渲染通过，渲染脚注不再默认宣称全量分析或飞书来源。
- 另用离线模型mock验证2项断点用例：成功批次按顺序复用，失败批次只重试一次且不写成功断点。原测试期待失败结果返回，与当前显式抛错契约不一致，本轮已修正测试断言。
- 合成阶段2输入被接受，缺失章节输入被拒绝；单JSON生成契约通过；故意缺漏的Listing同时触发后处理与独立validator的阻断退出码，并生成可读错误报告。
- 补回Markdown渲染依赖render_html.py，并修复主入口将其元组返回值当HTML字符串的问题；合成Markdown的正文与目录渲染通过。
- 评论CSV清洗与面向买家心智输出的身份信息剔除通过。
- 6项实质修改技能的quick_validate通过。中文导航、CSV、包数量、改动包哈希与相对链接另做一致性核验。

## 未验证与使用限制

没有调用付费模型、真实Amazon页面、飞书或真实广告账户，未声称完整VOC/Listing业务效果通过。可选采集服务仍需外部webclaw，浏览器扩展当前Amazon选择器未在线验证。恢复旧项目资源不等于所有环境依赖已安装。

历史75/125等字符值不是已核实的全站现行规则；list-gen仍采用旧固定压缩值，长度不适用时跳过压缩、给独立validator传本次规则。契约历史分数及自动source名称不能替代原始证据。完整报告的章节和交付物按任务与资料确定，不用模板占位符补造业务结论。

两套运行入口详见各包references/runtime.md。旧扫描表、历史清理报告与旧版本目录是历史证据，不全库改写。
