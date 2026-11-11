# 第三轮精简与归档删除方案

用户已确认：保留电商、办公、设计、数据及通用开发；清理专用开发工具，并删除上一轮275项的原始归档与不同版本。

当前工作入口774项，新增移出67项后保留707项。仓库当前分支将删除385个指定归档包，共3410个文件。常规提交，不重写提交历史。

| 本轮技能 | 原始入口路径 |
|---|---|
| figma-swiftui | skills/apps-integrations/figma-swiftui |
| aiq-deploy | skills/development-automation/aiq-deploy |
| build-run-debug | skills/development-automation/build-run-debug |
| building-native-ui | skills/development-automation/building-native-ui |
| circleci-builds | skills/development-automation/circleci-builds |
| circleci-cli | skills/development-automation/circleci-cli |
| circleci-config | skills/development-automation/circleci-config |
| codex-expo-run-actions | skills/development-automation/codex-expo-run-actions |
| expo-deployment | skills/development-automation/expo-deployment |
| expo-dev-client | skills/development-automation/expo-dev-client |
| game-playtest | skills/development-automation/game-playtest |
| game-ui-frontend | skills/development-automation/game-ui-frontend |
| ios-debugger-agent | skills/development-automation/ios-debugger-agent |
| ios-simulator-browser | skills/development-automation/ios-simulator-browser |
| nvidia-skill-finder | skills/development-automation/nvidia-skill-finder |
| temporal-developer | skills/development-automation/temporal-developer |
| test-triage | skills/development-automation/test-triage |
| aiq-research | skills/general/aiq-research |
| android-emulator-qa | skills/general/android-emulator-qa |
| android-performance | skills/general/android-performance |
| appkit-interop | skills/general/appkit-interop |
| cardputer-buddy | skills/general/cardputer-buddy |
| chunk | skills/general/chunk |
| cuopt-user-rules | skills/general/cuopt-user-rules |
| dynamo-interconnect-check | skills/general/dynamo-interconnect-check |
| dynamo-router-starter | skills/general/dynamo-router-starter |
| expo-api-routes | skills/general/expo-api-routes |
| expo-cicd-workflows | skills/general/expo-cicd-workflows |
| expo-module | skills/general/expo-module |
| expo-tailwind-setup | skills/general/expo-tailwind-setup |
| expo-ui-jetpack-compose | skills/general/expo-ui-jetpack-compose |
| expo-ui-swift-ui | skills/general/expo-ui-swift-ui |
| game-studio | skills/general/game-studio |
| ios-app-intents | skills/general/ios-app-intents |
| ios-ettrace-performance | skills/general/ios-ettrace-performance |
| ios-memgraph-leaks | skills/general/ios-memgraph-leaks |
| liquid-glass | skills/general/liquid-glass |
| m5-onboard | skills/general/m5-onboard |
| native-data-fetching | skills/general/native-data-fetching |
| nemoclaw-user-get-started | skills/general/nemoclaw-user-get-started |
| omniverse-cad-to-simready | skills/general/omniverse-cad-to-simready |
| omniverse-realtime-viewer | skills/general/omniverse-realtime-viewer |
| omniverse-usd-performance-tuning | skills/general/omniverse-usd-performance-tuning |
| packaging-notarization | skills/general/packaging-notarization |
| phaser-2d-game | skills/general/phaser-2d-game |
| physical-ai-infrastructure-setup-and-resilient-scaling | skills/general/physical-ai-infrastructure-setup-and-resilient-scaling |
| physical-ai-neural-reconstruction | skills/general/physical-ai-neural-reconstruction |
| react-three-fiber-game | skills/general/react-three-fiber-game |
| signing-entitlements | skills/general/signing-entitlements |
| sprite-pipeline | skills/general/sprite-pipeline |
| swiftpm-macos | skills/general/swiftpm-macos |
| swiftui-liquid-glass | skills/general/swiftui-liquid-glass |
| swiftui-patterns | skills/general/swiftui-patterns |
| swiftui-performance-audit | skills/general/swiftui-performance-audit |
| swiftui-ui-patterns | skills/general/swiftui-ui-patterns |
| swiftui-view-refactor | skills/general/swiftui-view-refactor |
| telemetry | skills/general/telemetry |
| temporal-cloud-setup | skills/general/temporal-cloud-setup |
| temporal-ops | skills/general/temporal-ops |
| temporal-serverless | skills/general/temporal-serverless |
| three-webgl-game | skills/general/three-webgl-game |
| upgrading-expo | skills/general/upgrading-expo |
| use-dom | skills/general/use-dom |
| view-refactor | skills/general/view-refactor |
| web-3d-asset-pipeline | skills/general/web-3d-asset-pipeline |
| web-game-foundations | skills/general/web-game-foundations |
| window-management | skills/general/window-management |

## 实际执行结果

- 本轮132处源目录、1,748个文件已移入回收站。
- 仓库当前分支已实际删除385个指定文件包、3,410个文件。
- 包括上一轮275项的287个归档版本、本轮67个专用工具包，以及剩余31个测试/示例包（测试meeting-prep包已计入上一轮同名归档）。
- 上一轮额外保存的本地原始备份ZIP也已移入回收站。
- 8处归档链接改为知识库/产品设计的正式实现，保护同名不同用途的保留技能。
- 上一轮受Windows ACL保护的一处财富规划.git历史目录仍保留；未修改ACL绕过保护，其技能入口和工作文件已移除。
- 常规Git提交删除当前分支文件，旧提交历史不重写。回收站及旧提交仍具备恢复能力。

静态检查不等于所有技能的实际业务验证。当前目录只保留工作范围内入口。
