# Listing Generator运行资源

已从本机原项目恢复TypeScript源码、编译JS、契约/规则/schema、评论清洗与统计、补丁和报告模块。未包含真实数据、历史输出、node_modules、环境密钥或浏览器cookie。

## 使用顺序

从本技能目录执行。Node.js可运行随包 `dist`；修改TS后在各模块目录按其package-lock安装依赖并执行 `npm run build`。编译JS不是AI替身：品类研究、买家问题、评论逐条语义标签及最终语言质量需要模型与真实材料。

1. 把有来源的阶段2各节整理成 `phase2_output.json`；结构见源码 `phase2-output-builder/validatePhase2Output.ts` 和SPEC。
2. `node phase2-output-builder/dist/index.js validate --input <phase2_output.json>`。
3. `node contract-generator/dist/index.js --input <phase2_output.json> --keyword <关键词> --marketplace <域名> --output <contract.json>`；输入也可为九个独立JSON的目录。
4. 模型按阶段3契约生成 `draft.json`（结构见 `list-gen/types.ts`），再执行 `node list-gen/dist/index.js --listing <draft.json> --contract <contract.json> --output <listing.json>`。此模块仅后处理，不生成文案；阻断项必须修复。默认输出会覆盖输入，应明确给独立输出路径。
5. `node validator/dist/index.js --listing <listing.json> --contract <contract.json> --rules <本次规则.json> --output <validation.json>`；CLI没有help模式，先读 `validator/index.ts`。阻断项会返回非零退出码。

评论清洗：先在 `review-normalizer` 按lockfile安装xlsx依赖，再执行 `node review-normalizer/dist/index.js --input <CSV或XLSX> --output <任务目录>`。逐条人工/AI语义复核后，按 `review-tagger/tagging-prompt.md` 结构提供标签，再用 `review-tagger/dist/index.js` 统计；清洗和统计本身不能验证语义正确。

## 可选采集

`amazon-scraper-extension/` 是原浏览器扩展源码，`scraper-server/` 是可选本地服务。只在用户需要采集且相应浏览器/环境可用时配置。服务器还需requirements及外部webclaw二进制（未打包）；不得自动读取cookie或默认启动服务。本次只验证离线资源，不宣称当前Amazon页面选择器可用。

规则文件保留来源日期，固定字符数等按本次已核实政策复核。原业务fixtures与数据不随包，验证使用合成材料。

恢复时已从TS重新编译8个模块。阶段2字段与原子事实写法见 `docs/phase2-output-field-dictionary.md` 和 `docs/phase2-ai-writer-guide.md`。自动契约中的source名称和分数有历史默认推导；必须回查真实来源，不能当成已核实证据。

`list-gen`当前仍按历史固定75/125/255字符压缩。先按本次需求复核是否采用；需要不同长度时不要使用它压缩，直接生成文案并给独立validator传本次规则。CLI成功也不等于通过当前Amazon政策或语义审查。

独立validator的C008仍包含接线端子品类的历史疑虑词启发式，不能直接作为其他品类的发布门槛；跨品类时人工核对本次买家决策路径并调整规则实现。源码中的自动覆盖分不等于语义审查。
