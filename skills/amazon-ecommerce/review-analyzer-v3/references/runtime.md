# VOC引擎运行与资源边界

本包恢复 `main.py`、`src/` 引擎、提示词、图文/A+模块、字段说明及deep-voc模板。原项目中真实评论、标注账本、账号配置、特定产品脚本、图片和历史报告不随包。保留原MIT许可。

## 按任务使用

- 首次运行：在隔离环境安装 `requirements.txt`；`python main.py --help` 查看当前参数。main可能进入交互配置、调用已安装的Claude/Opencode CLI或读本地环境，正式分析前先核本次输入、数量、输出和所需工具。
- 离线数据读入与统计：使用 `src.data_loader`、`src.review_scope` 等，保留原始评论ID、ASIN与抽样分母。机器标签必须逐条语义复核，清洗不等于有效洞察。
- 已有完成分析结果只渲染HTML：`python src/templates/deep-voc/render.py <已核实报告JSON> <任务输出.html>`。JSON结构见render函数说明；渲染不访问Amazon或飞书。
- 飞书接入：仅当本次任务明确需要，配置环境变量和本次Base/Table。不得默认使用旧项目坐标、自动回写或发送报告。
- Listing、图片和A+结论是VOC支持的内容假设；没有广告/销售等证据，不作点击或转化因果结论。

## 原模板与当前模板

`src/templates/deep-voc/report_template.html` 已是包含占位符的通用模板，原技能“它还是完整案例报告”的说明不再适用于这份文件。`references/报告模板.html` 是另一份结构参考，不应混用渲染变量。

本次只做离线合成数据、分流、模板与资源测试。模型CLI、当前Amazon页面、飞书在线采集与18/19/21章完整真实业务产出另需按实际任务验证，不把CLI帮助或渲染通过当成全链路完成。
