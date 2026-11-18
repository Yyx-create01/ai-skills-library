# 本机安装与运行说明

上游来源与原始文件哈希见UPSTREAM.json，_attribution/保留作者归属。2026-11-18本地定制增加知识产权筛查、开发门槛和报告字段说明；SKILL及相关说明已修改，脚本、模板和示例沿用上游。原始哈希仅供追溯，不表示全部当前文件未变。

已安装到Codex技能目录，下一轮对话可使用技能ID或完整SKILL.md路径。Windows脚本建议：

```powershell
python -X utf8 "<本Skill目录>/scripts/<脚本名>.py" --help
```

把作者示例里的python3换成本机python；把skills/<技能ID>/...换成实际目录完整路径。安装不替代源数据和账号：Sorftime采集需用户账号/MCP，CVR分析需SIF缓存和业务日报；创建器的Claude/API评测链需相应配置。本次没有调用这些付费接口或修改广告账户。

本机Python依赖已补齐。兼容组合：numpy==1.26.4、contourpy==1.3.3、matplotlib==3.11.2、seaborn==0.13.2；另需pandas、openpyxl、beautifulsoup4、PyYAML。anthropic仅供创建器的可选描述优化脚本。

测试范围及结果见仓库reports/zach-original-skills-20261113.md。作者样例和合成报表只用于软件检查，不作真实商机、需求或排名效果证明。
