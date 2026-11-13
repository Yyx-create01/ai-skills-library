# BA比值口径核对合同

补充来源：Zach amazon-skills zach-search-term-analyzer；commit db1f7d108eb8c43b6de36c6a3e230ebff107e227；MIT许可随附。只用方法合同，不携带或执行上游引擎。当前GitHub代码不等于二月文章Coze分享版本。

每行输入：report_type/site/period/granularity/search_term/asin/object_set/own_status/share_scale/click_share/conversion_share/data_status/source_row。
先报告身份、单位、范围、缺失和对象。per-ASIN=conversion_share/click_share；TOP3=同一期固定三商品conversion之和/click之和。零分母不算，缺项不填零；全零转化谨慎待核，不说无需求。
多期先逐期输出。跨期均值之比须纳入同一组完整期间；不等于逐期比值均值。不同词/站点/粒度不混，去重冲突保留待核。
输出ratio_kind/raw_ratio/display_ratio/status/limitations，显示两位小数是本稿约定。不提供任何直接出价或否词动作，阈值与真实SQP/PPC证据另核。
