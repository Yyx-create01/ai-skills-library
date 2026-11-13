# GBrain知识检索接入记录

2026-11-13，按用户“接入GBrain检索，并且同步GitHub”的要求完成知识摘要接入。

范围为保留的11项Zach公众号资料（25项方法）和Hanna 44节课程蒸馏出的15项方法，共40个摘要索引；已删除的公众号01、02、07、14、16未加入。本次还保留40条已入库的细节规则，总计80条本次知识记忆。638条完整辅助细则已整理为文件，未全量导入，不能把该数视作入库数。

通过现有公开MCP remember写入默认来源的两个entity：knowledge/zach-wechat、knowledge/hanna。40个摘要逐项通过recall的entity+grep回读，核对完整正文、来源定位和活动状态；另40条细则已回读保存。功能需求和ACoS等自然关键词可召回。本次没有配置Embedding，query页面检索与grep记忆检索的差异见使用说明。

GBrain文件导入CLI与现有服务争用PGLite单连接，而服务未暴露同步IPC，因此本次采用现有记忆读写接口；没有停止后台服务、移除锁或扩展MCP权限。全文和详细方法保持在GitHub文档，检索摘要附来源路径，不能宣称完成全文向量入库。

Hanna新增独立知识入口、精华、术语和来源说明，15张详细方法卡复用已有文件；没有新增Skill，也没有更改Skill目录或数量。同步前保留远端既有的亚马逊技能精简与资源恢复提交。来源许可继续有效，仓库保持私有；未包含原课程视频、整份原始转写、账号密钥或真实业务数据。

[知识检索说明](../knowledge/gbrain/README.md) · [Hanna知识库](../knowledge/hanna/README.md) · [40项验证明细](../knowledge/gbrain/verification.json)
