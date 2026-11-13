# 当前恢复版本的使用边界

当前CLI、历史字符限额与跨品类校验边界先读[运行说明](references/runtime.md)。下列v1.0-rc1说明为原项目历史记录；当前list-gen CLI是模型输出后处理，不会自动生成文案。

# Known Limitations — v1.0-rc1

## 1. Bullet Label Quality

Bullet Decision Labels are generated dynamically from `buyer_decision_path` signals. The label text is derived from raw buyer signal descriptions and may be awkwardly long or not perfectly phrased for Amazon customers. Manual polish is recommended.

*Example:* "AWG 22-10 Full Compatibility" is functional but could be manually shortened to "Fit & Compatibility".

## 2. Bullet Length Depends on Phase 2 Data Richness

The NLG pipeline composes bullet bodies from atomic info units in `verified_pool`. If only 1-2 units are routed to a bullet, the output will be naturally short. The Enrichment mechanism pulls additional units from `bullet_generic` when available, but the floor is set by the Phase 2 data.

*Example:* A bullet with only a primary unit will read "Supports 22-10 AWG." while one with primary + secondary + boundary can produce 150+ character natural sentences.

## 3. Fixture Data Impacts Title and Module Routing

- Long, verbose `anchor_card.confirmed_hard_specs` values may produce trailing words in the Title.
- `info_router` entries lacking proper `title_role` or `bullet_generic` routing can limit what the Generator has to work with.
- `category_must_answers` in `selling_point_ranking` are force-routed to specific modules and can block other units from fitting within character limits.

## 4. A+ Text Extraction Sparse for Image-Based Content

Amazon A+ modules come in two forms: text-based (headings, paragraphs) and image-based (brand stories with minimal HTML text). The DOM extractor can only capture text from HTML elements. OCR of A+ images is a Phase 4 capability handled by Claude Vision, not the Chrome Extension.

## 5. Screenshot Capture May Fail Intermittently

`chrome.tabs.captureVisibleTab` requires the target window to be focused and the tab to be fully rendered. Browser rendering timing can cause sporadic `image readback failed` errors. Screenshot failures are logged to `data_quality.screenshots.failure_reason` and treated as non-blocking.
