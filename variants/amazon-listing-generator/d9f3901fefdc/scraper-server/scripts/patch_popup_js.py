#!/usr/bin/env python3
"""Patch popup.js to add webclaw mode support."""
from pathlib import Path

file_path = Path(r"c:\Users\Administrator\Desktop\项目文件\listing-generator\amazon-scraper-extension\popup.js")
content = file_path.read_text(encoding="utf-8")

# 1. Add webclaw DOM refs to the dom object
old = "  btnDiagnose: $('btn-diagnose'),\n  diagnoseResult: $('diagnose-result'),"
new = """  webclawMode: $('webclaw-mode'),
  webclawStatus: $('webclaw-status'),
  btnDiagnose: $('btn-diagnose'),
  diagnoseResult: $('diagnose-result'),"""
content = content.replace(old, new)

# 2. Add checkWebclawServer() before saveConfig
func_insert = """
// ─── Webclaw Server Check ──────────────────────────────────────────

async function checkWebclawServer() {
  try {
    const resp = await fetch('http://localhost:9401/health', {
      signal: AbortSignal.timeout(2000),
    });
    if (resp.ok) {
      const data = await resp.json();
      dom.webclawStatus.innerHTML = '<span class="webclaw-status-dot online"></span>connected';
      dom.webclawStatus.title = 'Server v' + (data.server || '?') + ', webclaw ' + (data.webclaw_version || '?');
    } else {
      throw new Error('non-ok');
    }
  } catch {
    dom.webclawStatus.innerHTML = '<span class="webclaw-status-dot offline"></span>offline';
    dom.webclawStatus.title = 'scraper-server not running. Start with: scraper-server/run_server.bat';
  }
}

"""
content = content.replace(
    "function saveConfig(config) {",
    func_insert + "function saveConfig(config) {"
)

# 3. Add webclaw_mode to getConfig()
content = content.replace(
    "      enable_screenshots: dom.enableScreenshots.checked,",
    "      enable_screenshots: dom.enableScreenshots.checked,\n      webclaw_mode: dom.webclawMode.checked,"
)

# 4. Add startup code for webclaw server check + preference loading + toggle handler
startup_insert = """
  // Check webclaw server on popup open
  checkWebclawServer();

  // Load saved webclaw mode preference
  chrome.storage.local.get(['webclawMode'], result => {
    if (result.webclawMode !== undefined) {
      dom.webclawMode.checked = result.webclawMode;
    }
  });

  // Save webclaw mode preference on toggle
  dom.webclawMode.addEventListener('change', () => {
    chrome.storage.local.set({ webclawMode: dom.webclawMode.checked });
    checkWebclawServer();
  });

"""
# Find the end of the DOMContentLoaded init block
content = content.replace(
    "  });\n});\n\n// ─── Mode Switching",
    "  });\n" + startup_insert + "});\n\n// ─── Mode Switching"
)

file_path.write_text(content, encoding="utf-8")
print("Done: popup.js updated")
