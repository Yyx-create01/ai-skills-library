#!/usr/bin/env python3
"""Add Export Cookies button handler to popup.js"""
from pathlib import Path

path = Path(r"c:\Users\Administrator\Desktop\项目文件\listing-generator\amazon-scraper-extension\popup.js")
content = path.read_text(encoding="utf-8")

cookies_handler = """
// ─── Export Cookies for scraper-server ──────────────────────────

document.getElementById('btn-export-cookies').addEventListener('click', async (e) => {
  e.preventDefault();
  try {
    const cookies = await chrome.cookies.getAll({ domain: '.amazon.com' });
    if (!cookies || cookies.length === 0) {
      alert('No Amazon cookies found. Make sure you are logged into Amazon in this browser.');
      return;
    }
    const json = JSON.stringify(cookies, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const ts = new Date().toISOString().replace(/[:.]/g, '-').substring(0, 19);
    await chrome.downloads.download({
      url: url,
      filename: 'listing-generator/data/amazon_cookies_' + ts + '.json',
      saveAs: true,
    });
    showToast('Cookies exported! Set WEBCLAW_COOKIE_FILE=path/to/cookies.json', 'success');
  } catch (err) {
    showToast('Export failed: ' + err.message, 'error');
  }
});

"""

# Insert before btn-diagnose-aplus handler
old_marker = "document.getElementById('btn-diagnose-aplus').addEventListener('click'"
content = content.replace(old_marker, cookies_handler + old_marker)

path.write_text(content, encoding="utf-8")
print("Done: popup.js cookies handler added")
