# 工作范围精简记录

日期：2026-11-11。用户已确认移出六类技能的大部分入口，保留 10 项经营相关例外。正式索引由 1,049 项减为 774 项，共移出 275 项。

移出是个人工作范围选择，不代表这些技能损坏或无用。原始 1,665 个文件包和历史归档保持不变。

## 移出范围

| 原领域 | 移出项数 |
|---|---:|
| 通信、消息与会议开发 | 110 |
| 学术论文与文献 | 24 |
| 投资研究与财务规划 | 30 |
| 医学、生物与药物研究 | 83 |
| 法律、合同与专利 | 6 |
| 个人成长与生活规划 | 22 |

## 保留的 10 项

| 技能 | 用途 |
|---|---|
| `artifact-template-financial-budget` | 经营预算 |
| `artifact-template-three-statement-forecast` | 财务三表预测 |
| `doubao-contract-drafting` | 商业合同起草 |
| `doubao-contract-reviewer` | 商业合同审查 |
| `doubao-contract-amendment` | 商业合同变更 |
| `doubao-compliance-assessment-public` | 业务合规评估 |
| `grilling` | 方案压力检验 |
| `decision-heuristics` | 辅助决策 |
| `hourly-rate-time` | 时间与外包取舍 |
| `judgment-training` | 判断训练 |

预算与三表预测改归文档领域；合同合规改归电商领域；决策效率改归知识领域。

## 依赖与同名保护

- 保留 Product Design 的 `user-context` 来源和归档版本，仅移出股票投研版本。
- 检查了保留技能的显式 Markdown 相对链接，未发现指向本轮拟清理源目录的现存链接。提到其他技能的文字不直接当作硬依赖，另行记录核对。
- 全部原始归档继续保留，包括已不纳入正式索引的技能。
- `judgment-training` 的阅读依赖已改为工作副本内的配套参考；公共文本精读不再跳转至已移出的论文技能。
- 论文父目录只清理入口与移出子流程，保留 `document-delivery` 及其共享脚本/引用。

## 本机源文件处理

已处理 **464 处源位置**，共 **4,186 个文件移入 Windows 回收站**。已核验的 538 个待移出源入口路径全部不存在，10 项经营例外仍在正式索引。

保留 8 个文档交付子流程需要的共享脚本与引用，并修补 3 处保留源入口（判断训练和公共文本精读）。判断训练所需阅读方法转为配套参考资料，没有新增技能入口。

**权限限制：** `doubao-wealth-planning` 的技能入口及工作文件已回收，只剩 `.git` 历史目录。尽管取得了该目录的显式写授权，Windows ACL 仍拒绝回收，未修改 ACL 绕过保护。其 101 个 Git 历史文件保留原位；内容已包含在本地额外备份中。

原始归档之外的 107 个文件已另外写入本地 `work-focus-extra-source-backup.zip` 并校验。该备份含原始 Git 元数据或归档时脱敏的文件，未上传 GitHub。完整 1,665 个原始归档包校验保持不变。

没有删除插件根目录、连接器程序或保留子流程所需共享文件。

## 移出入口清单

| 技能 | 原领域 | 备份归档路径 |
|---|---|---|
| `build-zoom-bot` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-bot](../skills/apps-integrations/build-zoom-bot/SKILL.md) |
| `build-zoom-contact-center-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-contact-center-app](../skills/apps-integrations/build-zoom-contact-center-app/SKILL.md) |
| `build-zoom-meeting-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-meeting-app](../skills/apps-integrations/build-zoom-meeting-app/SKILL.md) |
| `build-zoom-meeting-sdk-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-meeting-sdk-app](../skills/apps-integrations/build-zoom-meeting-sdk-app/SKILL.md) |
| `build-zoom-phone-integration` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-phone-integration](../skills/apps-integrations/build-zoom-phone-integration/SKILL.md) |
| `build-zoom-rest-api-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-rest-api-app](../skills/apps-integrations/build-zoom-rest-api-app/SKILL.md) |
| `build-zoom-team-chat-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-team-chat-app](../skills/apps-integrations/build-zoom-team-chat-app/SKILL.md) |
| `build-zoom-video-sdk-app` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-video-sdk-app](../skills/apps-integrations/build-zoom-video-sdk-app/SKILL.md) |
| `build-zoom-virtual-agent` | 通信、消息与会议开发 | [skills/apps-integrations/build-zoom-virtual-agent](../skills/apps-integrations/build-zoom-virtual-agent/SKILL.md) |
| `choose-zoom-approach` | 通信、消息与会议开发 | [skills/apps-integrations/choose-zoom-approach](../skills/apps-integrations/choose-zoom-approach/SKILL.md) |
| `debug-zoom` | 通信、消息与会议开发 | [skills/apps-integrations/debug-zoom](../skills/apps-integrations/debug-zoom/SKILL.md) |
| `debug-zoom-integration` | 通信、消息与会议开发 | [skills/apps-integrations/debug-zoom-integration](../skills/apps-integrations/debug-zoom-integration/SKILL.md) |
| `doubao-academic-evaluator` | 学术论文与文献 | [skills/apps-integrations/doubao-academic-evaluator](../skills/apps-integrations/doubao-academic-evaluator/SKILL.md) |
| `doubao-academic-polish` | 学术论文与文献 | [skills/apps-integrations/doubao-academic-polish](../skills/apps-integrations/doubao-academic-polish/SKILL.md) |
| `doubao-academic-researcher` | 学术论文与文献 | [skills/apps-integrations/doubao-academic-researcher](../skills/apps-integrations/doubao-academic-researcher/SKILL.md) |
| `doubao-announcement-analysis` | 投资研究与财务规划 | [skills/apps-integrations/doubao-announcement-analysis](../skills/apps-integrations/doubao-announcement-analysis/SKILL.md) |
| `doubao-answer-with-medical-evidence` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-answer-with-medical-evidence](../skills/apps-integrations/doubao-answer-with-medical-evidence/SKILL.md) |
| `doubao-clinical-decision-support` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-clinical-decision-support](../skills/apps-integrations/doubao-clinical-decision-support/SKILL.md) |
| `doubao-dpa-drafter` | 法律、合同与专利 | [skills/apps-integrations/doubao-dpa-drafter](../skills/apps-integrations/doubao-dpa-drafter/SKILL.md) |
| `doubao-earnings-analysis` | 投资研究与财务规划 | [skills/apps-integrations/doubao-earnings-analysis](../skills/apps-integrations/doubao-earnings-analysis/SKILL.md) |
| `doubao-journal-format` | 学术论文与文献 | [skills/apps-integrations/doubao-journal-format](../skills/apps-integrations/doubao-journal-format/SKILL.md) |
| `doubao-medical-literature-interpretation` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-medical-literature-interpretation](../skills/apps-integrations/doubao-medical-literature-interpretation/SKILL.md) |
| `doubao-medical-literature-monitoring` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-medical-literature-monitoring](../skills/apps-integrations/doubao-medical-literature-monitoring/SKILL.md) |
| `doubao-medical-literature-search` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-medical-literature-search](../skills/apps-integrations/doubao-medical-literature-search/SKILL.md) |
| `doubao-medical-literature-translation` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-medical-literature-translation](../skills/apps-integrations/doubao-medical-literature-translation/SKILL.md) |
| `doubao-medical-report` | 医学、生物与药物研究 | [skills/apps-integrations/doubao-medical-report](../skills/apps-integrations/doubao-medical-report/SKILL.md) |
| `doubao-paper-close-reading` | 学术论文与文献 | [skills/apps-integrations/doubao-paper-close-reading](../skills/apps-integrations/doubao-paper-close-reading/SKILL.md) |
| `doubao-patent-drafting` | 法律、合同与专利 | [skills/apps-integrations/doubao-patent-drafting](../skills/apps-integrations/doubao-patent-drafting/SKILL.md) |
| `doubao-private-company` | 投资研究与财务规划 | [skills/apps-integrations/doubao-private-company](../skills/apps-integrations/doubao-private-company/SKILL.md) |
| `doubao-public-company-analysis` | 投资研究与财务规划 | [skills/apps-integrations/doubao-public-company-analysis](../skills/apps-integrations/doubao-public-company-analysis/SKILL.md) |
| `doubao-reference-audit` | 学术论文与文献 | [skills/apps-integrations/doubao-reference-audit](../skills/apps-integrations/doubao-reference-audit/SKILL.md) |
| `doubao-research-proposal` | 学术论文与文献 | [skills/apps-integrations/doubao-research-proposal](../skills/apps-integrations/doubao-research-proposal/SKILL.md) |
| `doubao-stock-screening` | 投资研究与财务规划 | [skills/apps-integrations/doubao-stock-screening](../skills/apps-integrations/doubao-stock-screening/SKILL.md) |
| `doubao-ultimate-guide` | 个人成长与生活规划 | [skills/apps-integrations/doubao-ultimate-guide](../skills/apps-integrations/doubao-ultimate-guide/SKILL.md) |
| `meeting-prep` | 投资研究与财务规划 | [variants/meeting-prep/773c2d5f9b5d](../variants/meeting-prep/773c2d5f9b5d/SKILL.md) |
| `plan-zoom-integration` | 通信、消息与会议开发 | [skills/apps-integrations/plan-zoom-integration](../skills/apps-integrations/plan-zoom-integration/SKILL.md) |
| `plan-zoom-product` | 通信、消息与会议开发 | [skills/apps-integrations/plan-zoom-product](../skills/apps-integrations/plan-zoom-product/SKILL.md) |
| `setup-zoom-oauth` | 通信、消息与会议开发 | [skills/apps-integrations/setup-zoom-oauth](../skills/apps-integrations/setup-zoom-oauth/SKILL.md) |
| `setup-zoom-webhooks` | 通信、消息与会议开发 | [skills/apps-integrations/setup-zoom-webhooks](../skills/apps-integrations/setup-zoom-webhooks/SKILL.md) |
| `setup-zoom-websockets` | 通信、消息与会议开发 | [skills/apps-integrations/setup-zoom-websockets](../skills/apps-integrations/setup-zoom-websockets/SKILL.md) |
| `twilio-account-setup` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-account-setup](../skills/apps-integrations/twilio-account-setup/SKILL.md) |
| `twilio-agent-augmentation-architect` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-agent-augmentation-architect](../skills/apps-integrations/twilio-agent-augmentation-architect/SKILL.md) |
| `twilio-agent-connect` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-agent-connect](../skills/apps-integrations/twilio-agent-connect/SKILL.md) |
| `twilio-ai-agent-architect` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-ai-agent-architect](../skills/apps-integrations/twilio-ai-agent-architect/SKILL.md) |
| `twilio-call-recordings` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-call-recordings](../skills/apps-integrations/twilio-call-recordings/SKILL.md) |
| `twilio-cli-reference` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-cli-reference](../skills/apps-integrations/twilio-cli-reference/SKILL.md) |
| `twilio-compliance-onboarding` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-compliance-onboarding](../skills/apps-integrations/twilio-compliance-onboarding/SKILL.md) |
| `twilio-compliance-traffic` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-compliance-traffic](../skills/apps-integrations/twilio-compliance-traffic/SKILL.md) |
| `twilio-conference-calls` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-conference-calls](../skills/apps-integrations/twilio-conference-calls/SKILL.md) |
| `twilio-content-template-builder` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-content-template-builder](../skills/apps-integrations/twilio-content-template-builder/SKILL.md) |
| `twilio-conversation-orchestrator` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-conversation-orchestrator](../skills/apps-integrations/twilio-conversation-orchestrator/SKILL.md) |
| `twilio-conversations-classic-api` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-conversations-classic-api](../skills/apps-integrations/twilio-conversations-classic-api/SKILL.md) |
| `twilio-customer-memory` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-customer-memory](../skills/apps-integrations/twilio-customer-memory/SKILL.md) |
| `twilio-customer-support-architect` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-customer-support-architect](../skills/apps-integrations/twilio-customer-support-architect/SKILL.md) |
| `twilio-debugging-observability` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-debugging-observability](../skills/apps-integrations/twilio-debugging-observability/SKILL.md) |
| `twilio-email-deliverability-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-email-deliverability-advisor](../skills/apps-integrations/twilio-email-deliverability-advisor/SKILL.md) |
| `twilio-email-send` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-email-send](../skills/apps-integrations/twilio-email-send/SKILL.md) |
| `twilio-enterprise-knowledge` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-enterprise-knowledge](../skills/apps-integrations/twilio-enterprise-knowledge/SKILL.md) |
| `twilio-iam-auth-setup` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-iam-auth-setup](../skills/apps-integrations/twilio-iam-auth-setup/SKILL.md) |
| `twilio-identity-verification-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-identity-verification-advisor](../skills/apps-integrations/twilio-identity-verification-advisor/SKILL.md) |
| `twilio-isv-sms-best-practices` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-isv-sms-best-practices](../skills/apps-integrations/twilio-isv-sms-best-practices/SKILL.md) |
| `twilio-lookup-phone-intelligence` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-lookup-phone-intelligence](../skills/apps-integrations/twilio-lookup-phone-intelligence/SKILL.md) |
| `twilio-marketing-promotions-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-marketing-promotions-advisor](../skills/apps-integrations/twilio-marketing-promotions-advisor/SKILL.md) |
| `twilio-messaging-channel-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-messaging-channel-advisor](../skills/apps-integrations/twilio-messaging-channel-advisor/SKILL.md) |
| `twilio-messaging-overview` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-messaging-overview](../skills/apps-integrations/twilio-messaging-overview/SKILL.md) |
| `twilio-messaging-services` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-messaging-services](../skills/apps-integrations/twilio-messaging-services/SKILL.md) |
| `twilio-messaging-webhooks` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-messaging-webhooks](../skills/apps-integrations/twilio-messaging-webhooks/SKILL.md) |
| `twilio-notifications-alerts-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-notifications-alerts-advisor](../skills/apps-integrations/twilio-notifications-alerts-advisor/SKILL.md) |
| `twilio-numbers-senders` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-numbers-senders](../skills/apps-integrations/twilio-numbers-senders/SKILL.md) |
| `twilio-organizations-setup` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-organizations-setup](../skills/apps-integrations/twilio-organizations-setup/SKILL.md) |
| `twilio-rcs-messaging` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-rcs-messaging](../skills/apps-integrations/twilio-rcs-messaging/SKILL.md) |
| `twilio-regulatory-compliance-bundles` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-regulatory-compliance-bundles](../skills/apps-integrations/twilio-regulatory-compliance-bundles/SKILL.md) |
| `twilio-reliability-patterns` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-reliability-patterns](../skills/apps-integrations/twilio-reliability-patterns/SKILL.md) |
| `twilio-security-api-auth` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-security-api-auth](../skills/apps-integrations/twilio-security-api-auth/SKILL.md) |
| `twilio-security-compliance-hipaa` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-security-compliance-hipaa](../skills/apps-integrations/twilio-security-compliance-hipaa/SKILL.md) |
| `twilio-security-hardening` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-security-hardening](../skills/apps-integrations/twilio-security-hardening/SKILL.md) |
| `twilio-send-message` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-send-message](../skills/apps-integrations/twilio-send-message/SKILL.md) |
| `twilio-sendgrid-account-setup` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-account-setup](../skills/apps-integrations/twilio-sendgrid-account-setup/SKILL.md) |
| `twilio-sendgrid-deliverability-advisor` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-deliverability-advisor](../skills/apps-integrations/twilio-sendgrid-deliverability-advisor/SKILL.md) |
| `twilio-sendgrid-email-send` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-email-send](../skills/apps-integrations/twilio-sendgrid-email-send/SKILL.md) |
| `twilio-sendgrid-email-settings` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-email-settings](../skills/apps-integrations/twilio-sendgrid-email-settings/SKILL.md) |
| `twilio-sendgrid-engagement-quality` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-engagement-quality](../skills/apps-integrations/twilio-sendgrid-engagement-quality/SKILL.md) |
| `twilio-sendgrid-inbound-parse` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-inbound-parse](../skills/apps-integrations/twilio-sendgrid-inbound-parse/SKILL.md) |
| `twilio-sendgrid-suppressions` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-suppressions](../skills/apps-integrations/twilio-sendgrid-suppressions/SKILL.md) |
| `twilio-sendgrid-webhooks` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sendgrid-webhooks](../skills/apps-integrations/twilio-sendgrid-webhooks/SKILL.md) |
| `twilio-sms-send-message` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-sms-send-message](../skills/apps-integrations/twilio-sms-send-message/SKILL.md) |
| `twilio-taskrouter-routing` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-taskrouter-routing](../skills/apps-integrations/twilio-taskrouter-routing/SKILL.md) |
| `twilio-verify-send-otp` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-verify-send-otp](../skills/apps-integrations/twilio-verify-send-otp/SKILL.md) |
| `twilio-voice-conversation-relay` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-voice-conversation-relay](../skills/apps-integrations/twilio-voice-conversation-relay/SKILL.md) |
| `twilio-voice-outbound-calls` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-voice-outbound-calls](../skills/apps-integrations/twilio-voice-outbound-calls/SKILL.md) |
| `twilio-voice-twiml` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-voice-twiml](../skills/apps-integrations/twilio-voice-twiml/SKILL.md) |
| `twilio-webhook-architecture` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-webhook-architecture](../skills/apps-integrations/twilio-webhook-architecture/SKILL.md) |
| `twilio-whatsapp-manage-senders` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-whatsapp-manage-senders](../skills/apps-integrations/twilio-whatsapp-manage-senders/SKILL.md) |
| `twilio-whatsapp-send-message` | 通信、消息与会议开发 | [skills/apps-integrations/twilio-whatsapp-send-message](../skills/apps-integrations/twilio-whatsapp-send-message/SKILL.md) |
| `zoom-apps-sdk` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-apps-sdk](../skills/apps-integrations/zoom-apps-sdk/SKILL.md) |
| `zoom-cobrowse-sdk` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-cobrowse-sdk](../skills/apps-integrations/zoom-cobrowse-sdk/SKILL.md) |
| `zoom-contact-center-android` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-contact-center-android](../skills/apps-integrations/zoom-contact-center-android/SKILL.md) |
| `zoom-contact-center-ios` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-contact-center-ios](../skills/apps-integrations/zoom-contact-center-ios/SKILL.md) |
| `zoom-contact-center-web` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-contact-center-web](../skills/apps-integrations/zoom-contact-center-web/SKILL.md) |
| `zoom-general` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-general](../skills/apps-integrations/zoom-general/SKILL.md) |
| `zoom-meeting-sdk-android` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-android](../skills/apps-integrations/zoom-meeting-sdk-android/SKILL.md) |
| `zoom-meeting-sdk-electron` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-electron](../skills/apps-integrations/zoom-meeting-sdk-electron/SKILL.md) |
| `zoom-meeting-sdk-ios` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-ios](../skills/apps-integrations/zoom-meeting-sdk-ios/SKILL.md) |
| `zoom-meeting-sdk-linux` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-linux](../skills/apps-integrations/zoom-meeting-sdk-linux/SKILL.md) |
| `zoom-meeting-sdk-macos` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-macos](../skills/apps-integrations/zoom-meeting-sdk-macos/SKILL.md) |
| `zoom-meeting-sdk-react-native` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-react-native](../skills/apps-integrations/zoom-meeting-sdk-react-native/SKILL.md) |
| `zoom-meeting-sdk-unreal` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-unreal](../skills/apps-integrations/zoom-meeting-sdk-unreal/SKILL.md) |
| `zoom-meeting-sdk-web` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-web](../skills/apps-integrations/zoom-meeting-sdk-web/SKILL.md) |
| `zoom-meeting-sdk-web-client-view` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-web-client-view](../skills/apps-integrations/zoom-meeting-sdk-web-client-view/SKILL.md) |
| `zoom-meeting-sdk-web-component-view` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-web-component-view](../skills/apps-integrations/zoom-meeting-sdk-web-component-view/SKILL.md) |
| `zoom-meeting-sdk-windows` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-meeting-sdk-windows](../skills/apps-integrations/zoom-meeting-sdk-windows/SKILL.md) |
| `zoom-oauth` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-oauth](../skills/apps-integrations/zoom-oauth/SKILL.md) |
| `zoom-rtms` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-rtms](../skills/apps-integrations/zoom-rtms/SKILL.md) |
| `zoom-video-sdk-android` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-android](../skills/apps-integrations/zoom-video-sdk-android/SKILL.md) |
| `zoom-video-sdk-flutter` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-flutter](../skills/apps-integrations/zoom-video-sdk-flutter/SKILL.md) |
| `zoom-video-sdk-ios` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-ios](../skills/apps-integrations/zoom-video-sdk-ios/SKILL.md) |
| `zoom-video-sdk-linux` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-linux](../skills/apps-integrations/zoom-video-sdk-linux/SKILL.md) |
| `zoom-video-sdk-macos` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-macos](../skills/apps-integrations/zoom-video-sdk-macos/SKILL.md) |
| `zoom-video-sdk-react-native` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-react-native](../skills/apps-integrations/zoom-video-sdk-react-native/SKILL.md) |
| `zoom-video-sdk-unity` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-unity](../skills/apps-integrations/zoom-video-sdk-unity/SKILL.md) |
| `zoom-video-sdk-web` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-web](../skills/apps-integrations/zoom-video-sdk-web/SKILL.md) |
| `zoom-video-sdk-windows` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-video-sdk-windows](../skills/apps-integrations/zoom-video-sdk-windows/SKILL.md) |
| `zoom-virtual-agent-android` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-virtual-agent-android](../skills/apps-integrations/zoom-virtual-agent-android/SKILL.md) |
| `zoom-virtual-agent-ios` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-virtual-agent-ios](../skills/apps-integrations/zoom-virtual-agent-ios/SKILL.md) |
| `zoom-virtual-agent-web` | 通信、消息与会议开发 | [skills/apps-integrations/zoom-virtual-agent-web](../skills/apps-integrations/zoom-virtual-agent-web/SKILL.md) |
| `alphafold-skill` | 医学、生物与药物研究 | [skills/development-automation/alphafold-skill](../skills/development-automation/alphafold-skill/SKILL.md) |
| `bgee-skill` | 医学、生物与药物研究 | [skills/development-automation/bgee-skill](../skills/development-automation/bgee-skill/SKILL.md) |
| `bindingdb-skill` | 医学、生物与药物研究 | [skills/development-automation/bindingdb-skill](../skills/development-automation/bindingdb-skill/SKILL.md) |
| `biobankjapan-phewas-skill` | 医学、生物与药物研究 | [skills/development-automation/biobankjapan-phewas-skill](../skills/development-automation/biobankjapan-phewas-skill/SKILL.md) |
| `biorxiv-skill` | 医学、生物与药物研究 | [skills/development-automation/biorxiv-skill](../skills/development-automation/biorxiv-skill/SKILL.md) |
| `biostudies-arrayexpress-skill` | 医学、生物与药物研究 | [skills/development-automation/biostudies-arrayexpress-skill](../skills/development-automation/biostudies-arrayexpress-skill/SKILL.md) |
| `boltz-cli-setup` | 医学、生物与药物研究 | [skills/development-automation/boltz-cli-setup](../skills/development-automation/boltz-cli-setup/SKILL.md) |
| `cbioportal-skill` | 医学、生物与药物研究 | [skills/development-automation/cbioportal-skill](../skills/development-automation/cbioportal-skill/SKILL.md) |
| `cellxgene-skill` | 医学、生物与药物研究 | [skills/development-automation/cellxgene-skill](../skills/development-automation/cellxgene-skill/SKILL.md) |
| `chebi-skill` | 医学、生物与药物研究 | [skills/development-automation/chebi-skill](../skills/development-automation/chebi-skill/SKILL.md) |
| `chembl-skill` | 医学、生物与药物研究 | [skills/development-automation/chembl-skill](../skills/development-automation/chembl-skill/SKILL.md) |
| `civic-skill` | 医学、生物与药物研究 | [skills/development-automation/civic-skill](../skills/development-automation/civic-skill/SKILL.md) |
| `clinicaltrials-skill` | 医学、生物与药物研究 | [skills/development-automation/clinicaltrials-skill](../skills/development-automation/clinicaltrials-skill/SKILL.md) |
| `clinvar-variation-skill` | 医学、生物与药物研究 | [skills/development-automation/clinvar-variation-skill](../skills/development-automation/clinvar-variation-skill/SKILL.md) |
| `configure` | 通信、消息与会议开发 | [skills/development-automation/configure](../skills/development-automation/configure/SKILL.md) |
| `dcf-model-builder` | 投资研究与财务规划 | [skills/development-automation/dcf-model-builder](../skills/development-automation/dcf-model-builder/SKILL.md) |
| `earnings-preview` | 投资研究与财务规划 | [skills/development-automation/earnings-preview](../skills/development-automation/earnings-preview/SKILL.md) |
| `efo-ontology-skill` | 医学、生物与药物研究 | [skills/development-automation/efo-ontology-skill](../skills/development-automation/efo-ontology-skill/SKILL.md) |
| `encode-skill` | 医学、生物与药物研究 | [skills/development-automation/encode-skill](../skills/development-automation/encode-skill/SKILL.md) |
| `ensembl-skill` | 医学、生物与药物研究 | [skills/development-automation/ensembl-skill](../skills/development-automation/ensembl-skill/SKILL.md) |
| `epigraphdb-skill` | 医学、生物与药物研究 | [skills/development-automation/epigraphdb-skill](../skills/development-automation/epigraphdb-skill/SKILL.md) |
| `eqtl-catalogue-skill` | 医学、生物与药物研究 | [skills/development-automation/eqtl-catalogue-skill](../skills/development-automation/eqtl-catalogue-skill/SKILL.md) |
| `eva-skill` | 医学、生物与药物研究 | [skills/development-automation/eva-skill](../skills/development-automation/eva-skill/SKILL.md) |
| `finngen-phewas-skill` | 医学、生物与药物研究 | [skills/development-automation/finngen-phewas-skill](../skills/development-automation/finngen-phewas-skill/SKILL.md) |
| `genebass-gene-burden-skill` | 医学、生物与药物研究 | [skills/development-automation/genebass-gene-burden-skill](../skills/development-automation/genebass-gene-burden-skill/SKILL.md) |
| `gnomad-graphql-skill` | 医学、生物与药物研究 | [skills/development-automation/gnomad-graphql-skill](../skills/development-automation/gnomad-graphql-skill/SKILL.md) |
| `gtex-eqtl-skill` | 医学、生物与药物研究 | [skills/development-automation/gtex-eqtl-skill](../skills/development-automation/gtex-eqtl-skill/SKILL.md) |
| `gwas-catalog-skill` | 医学、生物与药物研究 | [skills/development-automation/gwas-catalog-skill](../skills/development-automation/gwas-catalog-skill/SKILL.md) |
| `hmdb-skill` | 医学、生物与药物研究 | [skills/development-automation/hmdb-skill](../skills/development-automation/hmdb-skill/SKILL.md) |
| `human-protein-atlas-skill` | 医学、生物与药物研究 | [skills/development-automation/human-protein-atlas-skill](../skills/development-automation/human-protein-atlas-skill/SKILL.md) |
| `ipd-skill` | 医学、生物与药物研究 | [skills/development-automation/ipd-skill](../skills/development-automation/ipd-skill/SKILL.md) |
| `locus-to-gene-mapper-skill` | 医学、生物与药物研究 | [skills/development-automation/locus-to-gene-mapper-skill](../skills/development-automation/locus-to-gene-mapper-skill/SKILL.md) |
| `memo-builder` | 投资研究与财务规划 | [skills/development-automation/memo-builder](../skills/development-automation/memo-builder/SKILL.md) |
| `metabolights-skill` | 医学、生物与药物研究 | [skills/development-automation/metabolights-skill](../skills/development-automation/metabolights-skill/SKILL.md) |
| `mgnify-skill` | 医学、生物与药物研究 | [skills/development-automation/mgnify-skill](../skills/development-automation/mgnify-skill/SKILL.md) |
| `ncbi-blast-skill` | 医学、生物与药物研究 | [skills/development-automation/ncbi-blast-skill](../skills/development-automation/ncbi-blast-skill/SKILL.md) |
| `ncbi-clinicaltables-skill` | 医学、生物与药物研究 | [skills/development-automation/ncbi-clinicaltables-skill](../skills/development-automation/ncbi-clinicaltables-skill/SKILL.md) |
| `ncbi-datasets-skill` | 医学、生物与药物研究 | [skills/development-automation/ncbi-datasets-skill](../skills/development-automation/ncbi-datasets-skill/SKILL.md) |
| `ncbi-entrez-skill` | 医学、生物与药物研究 | [skills/development-automation/ncbi-entrez-skill](../skills/development-automation/ncbi-entrez-skill/SKILL.md) |
| `ncbi-pmc-skill` | 医学、生物与药物研究 | [skills/development-automation/ncbi-pmc-skill](../skills/development-automation/ncbi-pmc-skill/SKILL.md) |
| `opentargets-skill` | 医学、生物与药物研究 | [skills/development-automation/opentargets-skill](../skills/development-automation/opentargets-skill/SKILL.md) |
| `paper-write-zh-literature-review` | 学术论文与文献 | [skills/development-automation/paper-write-zh-literature-review](../skills/development-automation/paper-write-zh-literature-review/SKILL.md) |
| `pharmgkb-skill` | 医学、生物与药物研究 | [skills/development-automation/pharmgkb-skill](../skills/development-automation/pharmgkb-skill/SKILL.md) |
| `pride-skill` | 医学、生物与药物研究 | [skills/development-automation/pride-skill](../skills/development-automation/pride-skill/SKILL.md) |
| `proteomexchange-skill` | 医学、生物与药物研究 | [skills/development-automation/proteomexchange-skill](../skills/development-automation/proteomexchange-skill/SKILL.md) |
| `pubchem-pug-skill` | 医学、生物与药物研究 | [skills/development-automation/pubchem-pug-skill](../skills/development-automation/pubchem-pug-skill/SKILL.md) |
| `quickgo-skill` | 医学、生物与药物研究 | [skills/development-automation/quickgo-skill](../skills/development-automation/quickgo-skill/SKILL.md) |
| `rcsb-pdb-skill` | 医学、生物与药物研究 | [skills/development-automation/rcsb-pdb-skill](../skills/development-automation/rcsb-pdb-skill/SKILL.md) |
| `reactome-skill` | 医学、生物与药物研究 | [skills/development-automation/reactome-skill](../skills/development-automation/reactome-skill/SKILL.md) |
| `research-router-skill` | 医学、生物与药物研究 | [skills/development-automation/research-router-skill](../skills/development-automation/research-router-skill/SKILL.md) |
| `review-writing` | 学术论文与文献 | [skills/development-automation/review-writing](../skills/development-automation/review-writing/SKILL.md) |
| `rhea-skill` | 医学、生物与药物研究 | [skills/development-automation/rhea-skill](../skills/development-automation/rhea-skill/SKILL.md) |
| `rnacentral-skill` | 医学、生物与药物研究 | [skills/development-automation/rnacentral-skill](../skills/development-automation/rnacentral-skill/SKILL.md) |
| `string-skill` | 医学、生物与药物研究 | [skills/development-automation/string-skill](../skills/development-automation/string-skill/SKILL.md) |
| `submission-review` | 学术论文与文献 | [skills/development-automation/submission-review](../skills/development-automation/submission-review/SKILL.md) |
| `three-statement-model-builder` | 投资研究与财务规划 | [skills/development-automation/three-statement-model-builder](../skills/development-automation/three-statement-model-builder/SKILL.md) |
| `tpmi-phewas-skill` | 医学、生物与药物研究 | [skills/development-automation/tpmi-phewas-skill](../skills/development-automation/tpmi-phewas-skill/SKILL.md) |
| `ukb-topmed-phewas-skill` | 医学、生物与药物研究 | [skills/development-automation/ukb-topmed-phewas-skill](../skills/development-automation/ukb-topmed-phewas-skill/SKILL.md) |
| `uniprot-skill` | 医学、生物与药物研究 | [skills/development-automation/uniprot-skill](../skills/development-automation/uniprot-skill/SKILL.md) |
| `artifact-template-investment-committee-memo` | 投资研究与财务规划 | [skills/documents-data/artifact-template-investment-committee-memo](../skills/documents-data/artifact-template-investment-committee-memo/SKILL.md) |
| `artifact-template-legal-memorandum` | 法律、合同与专利 | [skills/documents-data/artifact-template-legal-memorandum](../skills/documents-data/artifact-template-legal-memorandum/SKILL.md) |
| `access` | 通信、消息与会议开发 | [skills/general/access](../skills/general/access/SKILL.md) |
| `boltz-check-status` | 医学、生物与药物研究 | [skills/general/boltz-check-status](../skills/general/boltz-check-status/SKILL.md) |
| `boltz-protein-design` | 医学、生物与药物研究 | [skills/general/boltz-protein-design](../skills/general/boltz-protein-design/SKILL.md) |
| `boltz-protein-screen` | 医学、生物与药物研究 | [skills/general/boltz-protein-screen](../skills/general/boltz-protein-screen/SKILL.md) |
| `boltz-small-molecule-adme` | 医学、生物与药物研究 | [skills/general/boltz-small-molecule-adme](../skills/general/boltz-small-molecule-adme/SKILL.md) |
| `boltz-small-molecule-design` | 医学、生物与药物研究 | [skills/general/boltz-small-molecule-design](../skills/general/boltz-small-molecule-design/SKILL.md) |
| `boltz-small-molecule-screen` | 医学、生物与药物研究 | [skills/general/boltz-small-molecule-screen](../skills/general/boltz-small-molecule-screen/SKILL.md) |
| `boltz-structure-and-binding` | 医学、生物与药物研究 | [skills/general/boltz-structure-and-binding](../skills/general/boltz-structure-and-binding/SKILL.md) |
| `catalyst-calendar` | 投资研究与财务规划 | [skills/general/catalyst-calendar](../skills/general/catalyst-calendar/SKILL.md) |
| `claims` | 法律、合同与专利 | [skills/general/claims](../skills/general/claims/SKILL.md) |
| `company-tearsheet` | 投资研究与财务规划 | [skills/general/company-tearsheet](../skills/general/company-tearsheet/SKILL.md) |
| `comps-valuation` | 投资研究与财务规划 | [skills/general/comps-valuation](../skills/general/comps-valuation/SKILL.md) |
| `conversation-intelligence` | 通信、消息与会议开发 | [skills/general/conversation-intelligence](../skills/general/conversation-intelligence/SKILL.md) |
| `cooking-tutorial` | 个人成长与生活规划 | [skills/general/cooking-tutorial](../skills/general/cooking-tutorial/SKILL.md) |
| `deck-report-qc` | 投资研究与财务规划 | [skills/general/deck-report-qc](../skills/general/deck-report-qc/SKILL.md) |
| `earnings-deep-dive` | 投资研究与财务规划 | [skills/general/earnings-deep-dive](../skills/general/earnings-deep-dive/SKILL.md) |
| `economic-impact-report` | 投资研究与财务规划 | [skills/general/economic-impact-report](../skills/general/economic-impact-report/SKILL.md) |
| `equity-model-update` | 投资研究与财务规划 | [skills/general/equity-model-update](../skills/general/equity-model-update/SKILL.md) |
| `event-driven-analyzer` | 投资研究与财务规划 | [skills/general/event-driven-analyzer](../skills/general/event-driven-analyzer/SKILL.md) |
| `financials-normalizer` | 投资研究与财务规划 | [skills/general/financials-normalizer](../skills/general/financials-normalizer/SKILL.md) |
| `fitness-planner-pro` | 个人成长与生活规划 | [skills/general/fitness-planner-pro](../skills/general/fitness-planner-pro/SKILL.md) |
| `game-guide` | 个人成长与生活规划 | [skills/general/game-guide](../skills/general/game-guide/SKILL.md) |
| `idea-evaluate` | 学术论文与文献 | [skills/general/idea-evaluate](../skills/general/idea-evaluate/SKILL.md) |
| `idea-generation` | 投资研究与财务规划 | [skills/general/idea-generation](../skills/general/idea-generation/SKILL.md) |
| `initiating-coverage` | 投资研究与财务规划 | [skills/general/initiating-coverage](../skills/general/initiating-coverage/SKILL.md) |
| `intake-audit` | 法律、合同与专利 | [skills/general/intake-audit](../skills/general/intake-audit/SKILL.md) |
| `literature-scout` | 学术论文与文献 | [skills/general/literature-scout](../skills/general/literature-scout/SKILL.md) |
| `long-short-pitch` | 投资研究与财务规划 | [skills/general/long-short-pitch](../skills/general/long-short-pitch/SKILL.md) |
| `math-olympiad` | 学术论文与文献 | [skills/general/math-olympiad](../skills/general/math-olympiad/SKILL.md) |
| `model-audit-tieout` | 投资研究与财务规划 | [skills/general/model-audit-tieout](../skills/general/model-audit-tieout/SKILL.md) |
| `ngs-amplicon-microbiome` | 医学、生物与药物研究 | [skills/general/ngs-amplicon-microbiome](../skills/general/ngs-amplicon-microbiome/SKILL.md) |
| `ngs-analysis-router` | 医学、生物与药物研究 | [skills/general/ngs-analysis-router](../skills/general/ngs-analysis-router/SKILL.md) |
| `ngs-atacseq-peaks-qc` | 医学、生物与药物研究 | [skills/general/ngs-atacseq-peaks-qc](../skills/general/ngs-atacseq-peaks-qc/SKILL.md) |
| `ngs-bcl-to-fastq` | 医学、生物与药物研究 | [skills/general/ngs-bcl-to-fastq](../skills/general/ngs-bcl-to-fastq/SKILL.md) |
| `ngs-bulk-rnaseq` | 医学、生物与药物研究 | [skills/general/ngs-bulk-rnaseq](../skills/general/ngs-bulk-rnaseq/SKILL.md) |
| `ngs-bulk-rnaseq-counts-qc` | 医学、生物与药物研究 | [skills/general/ngs-bulk-rnaseq-counts-qc](../skills/general/ngs-bulk-rnaseq-counts-qc/SKILL.md) |
| `ngs-bulk-rnaseq-differential-expression` | 医学、生物与药物研究 | [skills/general/ngs-bulk-rnaseq-differential-expression](../skills/general/ngs-bulk-rnaseq-differential-expression/SKILL.md) |
| `ngs-chip-cutrun-peaks-qc` | 医学、生物与药物研究 | [skills/general/ngs-chip-cutrun-peaks-qc](../skills/general/ngs-chip-cutrun-peaks-qc/SKILL.md) |
| `ngs-dna-germline-variants` | 医学、生物与药物研究 | [skills/general/ngs-dna-germline-variants](../skills/general/ngs-dna-germline-variants/SKILL.md) |
| `ngs-dna-somatic-variants` | 医学、生物与药物研究 | [skills/general/ngs-dna-somatic-variants](../skills/general/ngs-dna-somatic-variants/SKILL.md) |
| `ngs-dna-umi-panel-variants` | 医学、生物与药物研究 | [skills/general/ngs-dna-umi-panel-variants](../skills/general/ngs-dna-umi-panel-variants/SKILL.md) |
| `ngs-dna-variant-calling` | 医学、生物与药物研究 | [skills/general/ngs-dna-variant-calling](../skills/general/ngs-dna-variant-calling/SKILL.md) |
| `ngs-epigenomics-peaks` | 医学、生物与药物研究 | [skills/general/ngs-epigenomics-peaks](../skills/general/ngs-epigenomics-peaks/SKILL.md) |
| `ngs-fastq-qc` | 医学、生物与药物研究 | [skills/general/ngs-fastq-qc](../skills/general/ngs-fastq-qc/SKILL.md) |
| `ngs-runtime-env` | 医学、生物与药物研究 | [skills/general/ngs-runtime-env](../skills/general/ngs-runtime-env/SKILL.md) |
| `ngs-scrna-seq` | 医学、生物与药物研究 | [skills/general/ngs-scrna-seq](../skills/general/ngs-scrna-seq/SKILL.md) |
| `ngs-shotgun-metagenomics` | 医学、生物与药物研究 | [skills/general/ngs-shotgun-metagenomics](../skills/general/ngs-shotgun-metagenomics/SKILL.md) |
| `paper-shape` | 学术论文与文献 | [skills/general/paper-shape](../skills/general/paper-shape/SKILL.md) |
| `paper-write-en` | 学术论文与文献 | [skills/general/paper-write-en](../skills/general/paper-write-en/SKILL.md) |
| `paper-write-zh` | 学术论文与文献 | [skills/general/paper-write-zh](../skills/general/paper-write-zh/SKILL.md) |
| `paper-write-zh-chapters` | 学术论文与文献 | [skills/general/paper-write-zh-chapters](../skills/general/paper-write-zh-chapters/SKILL.md) |
| `paper-write-zh-evidence` | 学术论文与文献 | [skills/general/paper-write-zh-evidence](../skills/general/paper-write-zh-evidence/SKILL.md) |
| `paper-write-zh-hss` | 学术论文与文献 | [skills/general/paper-write-zh-hss](../skills/general/paper-write-zh-hss/SKILL.md) |
| `paper-write-zh-literature-search` | 学术论文与文献 | [skills/general/paper-write-zh-literature-search](../skills/general/paper-write-zh-literature-search/SKILL.md) |
| `paper-write-zh-stem` | 学术论文与文献 | [skills/general/paper-write-zh-stem](../skills/general/paper-write-zh-stem/SKILL.md) |
| `paper-write-zh-writing-core` | 学术论文与文献 | [skills/general/paper-write-zh-writing-core](../skills/general/paper-write-zh-writing-core/SKILL.md) |
| `portfolio-risk-management` | 投资研究与财务规划 | [skills/general/portfolio-risk-management](../skills/general/portfolio-risk-management/SKILL.md) |
| `probe-sdk` | 通信、消息与会议开发 | [skills/general/probe-sdk](../skills/general/probe-sdk/SKILL.md) |
| `public-equity-investing` | 投资研究与财务规划 | [skills/general/public-equity-investing](../skills/general/public-equity-investing/SKILL.md) |
| `research-synthesis` | 学术论文与文献 | [skills/general/research-synthesis](../skills/general/research-synthesis/SKILL.md) |
| `rivet-sdk` | 通信、消息与会议开发 | [skills/general/rivet-sdk](../skills/general/rivet-sdk/SKILL.md) |
| `scenario-sensitivity-generator` | 投资研究与财务规划 | [skills/general/scenario-sensitivity-generator](../skills/general/scenario-sensitivity-generator/SKILL.md) |
| `scribe` | 通信、消息与会议开发 | [skills/general/scribe](../skills/general/scribe/SKILL.md) |
| `scrna-seq-qc` | 医学、生物与药物研究 | [skills/general/scrna-seq-qc](../skills/general/scrna-seq-qc/SKILL.md) |
| `specification` | 法律、合同与专利 | [skills/general/specification](../skills/general/specification/SKILL.md) |
| `start` | 通信、消息与会议开发 | [skills/general/start](../skills/general/start/SKILL.md) |
| `thesis-tracker` | 投资研究与财务规划 | [skills/general/thesis-tracker](../skills/general/thesis-tracker/SKILL.md) |
| `travel-planner-pro` | 个人成长与生活规划 | [skills/general/travel-planner-pro](../skills/general/travel-planner-pro/SKILL.md) |
| `ui-toolkit` | 通信、消息与会议开发 | [skills/general/ui-toolkit](../skills/general/ui-toolkit/SKILL.md) |
| `user-context` | 投资研究与财务规划 | [skills/general/user-context](../skills/general/user-context/SKILL.md) |
| `Zotero` | 学术论文与文献 | [skills/general/zotero](../skills/general/zotero/SKILL.md) |
| `acceptance` | 个人成长与生活规划 | [skills/learning-life/acceptance](../skills/learning-life/acceptance/SKILL.md) |
| `doubao-wealth-planning` | 投资研究与财务规划 | [skills/learning-life/doubao-wealth-planning](../skills/learning-life/doubao-wealth-planning/SKILL.md) |
| `game-selection` | 个人成长与生活规划 | [skills/learning-life/game-selection](../skills/learning-life/game-selection/SKILL.md) |
| `happiness-skill` | 个人成长与生活规划 | [skills/learning-life/happiness-skill](../skills/learning-life/happiness-skill/SKILL.md) |
| `honesty-communication` | 个人成长与生活规划 | [skills/learning-life/honesty-communication](../skills/learning-life/honesty-communication/SKILL.md) |
| `identity-work` | 个人成长与生活规划 | [skills/learning-life/identity-work](../skills/learning-life/identity-work/SKILL.md) |
| `life-meaning` | 个人成长与生活规划 | [skills/learning-life/life-meaning](../skills/learning-life/life-meaning/SKILL.md) |
| `long-term-compounding` | 个人成长与生活规划 | [skills/learning-life/long-term-compounding](../skills/learning-life/long-term-compounding/SKILL.md) |
| `monkey-mind-meditation` | 个人成长与生活规划 | [skills/learning-life/monkey-mind-meditation](../skills/learning-life/monkey-mind-meditation/SKILL.md) |
| `naval-almanack` | 个人成长与生活规划 | [skills/learning-life/naval-almanack](../skills/learning-life/naval-almanack/SKILL.md) |
| `peer-selection` | 个人成长与生活规划 | [skills/learning-life/peer-selection](../skills/learning-life/peer-selection/SKILL.md) |
| `principal-agent` | 个人成长与生活规划 | [skills/learning-life/principal-agent](../skills/learning-life/principal-agent/SKILL.md) |
| `productize-yourself` | 个人成长与生活规划 | [skills/learning-life/productize-yourself](../skills/learning-life/productize-yourself/SKILL.md) |
| `rational-buddhism` | 个人成长与生活规划 | [skills/learning-life/rational-buddhism](../skills/learning-life/rational-buddhism/SKILL.md) |
| `reading-metaskill` | 个人成长与生活规划 | [skills/learning-life/reading-metaskill](../skills/learning-life/reading-metaskill/SKILL.md) |
| `screen-detox` | 个人成长与生活规划 | [skills/learning-life/screen-detox](../skills/learning-life/screen-detox/SKILL.md) |
| `self-liberation` | 个人成长与生活规划 | [skills/learning-life/self-liberation](../skills/learning-life/self-liberation/SKILL.md) |
| `wealth-structure` | 个人成长与生活规划 | [skills/learning-life/wealth-structure](../skills/learning-life/wealth-structure/SKILL.md) |
