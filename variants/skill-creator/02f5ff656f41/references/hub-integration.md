# Hub Integration

## 目标

说明生成的 Skill 包如何进入 Hub 的可见 Skill 体系。

## 当前 Hub 消费方式

| 环节 | 责任 |
| --- | --- |
| Skill 文件 | 提供 `SKILL.md`、`references/`、`scripts/`、`assets/` 等上下文资源 |
| 普通安装 Skill | 用户确认保存后由现有安装链路进入进程级 registry；ready 的 knowledge-only Skill 对所有活动 Agent 可选，无需改 catalog 或静态 Agent 绑定 |
| 内置 / packaged Skill | 由 catalog 或 packaged manifest 注册，并按当前 Agent 的 effective skillIds 决定是否可选；属于工程接入 |
| Skill loader | 加载根入口，并暴露 `references/`、`scripts/`、`assets/` 的资源提示 |
| 受控工具面 | 决定脚本、文件写入和外部服务是否可执行 |
| 确定性包生成 | Director 使用 `CreateSkillPackage` 完成草稿反解：纯包装生成原子 editing Skill，完整 workflow 把反解资源注入同包 editing 模块；无反解模块的普通 Skill 使用 `Write` |

## 交付说明

需要工程接入时，向接入方单独说明以下信息。它们用于接入与运行验证，不作为创作 Skill 的工具教程写入产出正文：

- Skill ID、名称、description 和版本。
- 目标 Agent。
- 需要的工具能力和权限。
- 当前交付是普通知识型安装包，还是明确要求工程接入的内置 / packaged 能力。
- 若要求新增可信执行能力，说明所缺运行能力与最小验证依据，交由工程侧处理；普通安装包不声明 `executionHelper`、`requiredToolIds` 等执行注册字段。
- 最小验证 query、预期 Skill 命中、预期工具调用和预期产物。
- workflow 内部包含的能力模块、模块分类、连接顺序和交接关系；如用户确认额外沉淀子 Skill，再列出这些可选子 Skill 的 ID、分类和复用边界。

## 正向边界

- Skill 文件负责表达可复用能力和上下文。
- Hub 注册负责让 Skill 可见。
- Agent 工具面负责决定可执行能力。
- 脚本执行必须经过受控 runtime，不通过 Skill 文档隐式执行。
- 普通安装包始终是 knowledge-only；`metadata.allowed-tools` 表达能力需求，`scripts/` 是可读资源，两者都不授予脚本执行权。给普通包加入执行声明会被安装器拒绝。
- 从当前 Hub 画布、刚完成创作或本次完整创作过程沉淀且范围未知时，先使用 `ReadSkillContext(view=overview)` 定位完整画布证据、会话导航和托管草稿摘要；明确的外部 Skill/文档转换、图片或视频反解、正向创建及已安装 Skill 修改调试按各自输入推进，不额外读取当前画布。完整画布范围只约束证据，不预设最终 Skill 分类。只有用户明确只沉淀包装时调用 `CreateSkillPackage(creation_scope=draft_packaging_only, package_mode=standalone_editing)`；完整 workflow 的 editing 模块由该草稿支持时，先写完整包，再以 `creation_scope=full_workspace_workflow`、`package_mode=workflow_augmentation` 和明确的 `editing_module_id` 调用该工具作为最后生产动作。

## Creator 核验脚本能力

按当前 Agent 实际工具面核验。`RunProcessorScript` 的固定 Skill 模式只接受可信注册项；generated 模式只执行当前 run 逻辑工作区中的临时 JS，不接受任意本机脚本或 Python 入口。普通知识 Skill 可以指导模型编写临时 JS，但包内已有脚本不会自动成为受信入口。还需核验输入能否物化、依赖是否具备以及输出能否供下游消费；不能从“能执行 JS”推导出可读取任意媒体、运行 Python 或安装依赖。

保留外部脚本前，明确它是辅助参考还是必需的执行依赖。辅助参考可说明未执行；必需依赖没有可用入口时，先处理能力缺口，不能只标记未运行就交付为 Hub 可执行 Skill。Creator 的静态检查、脚本行为验证和目标 Skill 使用时的媒体执行分别报告；创建文档不自动启动媒体生成。上述内容供 Creator 选型，不复制成目标包的通用工具教程。
