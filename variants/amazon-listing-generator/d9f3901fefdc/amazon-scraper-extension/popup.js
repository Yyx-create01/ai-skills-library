/**
 * Amazon Scraper — Popup Controller
 *
 * Handles UI state, user input, mode switching, progress updates,
 * and communication with the background service worker.
 */

// ─── DOM Refs ───────────────────────────────────────────────────────

const $ = id => document.getElementById(id);

const dom = {
  modeTabs: document.querySelectorAll('.mode-tab'),
  fieldKeyword: $('field-keyword'),
  fieldAttrs: $('field-attrs'),
  fieldAsin: $('field-asin'),
  keyword: $('keyword'),
  attrs: $('attrs'),
  asin: $('asin'),
  searchTarget: $('search-target'),
  detailTarget: $('detail-target'),
  marketplace: $('marketplace'),
  enableScreenshots: $('enable-screenshots'),
  btnStart: $('btn-start'),
  btnLoad: $('btn-load'),
  btnRestore: $('btn-restore'),
  btnCancel: $('btn-cancel'),
  btnDownloadJSON: $('btn-download-json'),
  btnDownloadCSV: $('btn-download-csv'),
  btnDownloadZIP: $('btn-download-zip'),
  btnReset: $('btn-reset'),
  webclawMode: $('webclaw-mode'),
  webclawStatus: $('webclaw-status'),
  btnDiagnose: $('btn-diagnose'),
  diagnoseResult: $('diagnose-result'),
  progressWrap: $('progress-wrap'),
  progressPhase: $('progress-phase'),
  progressCount: $('progress-count'),
  progressBarFill: $('progress-bar-fill'),
  progressMsg: $('progress-msg'),
  statusBadge: $('status-badge'),
  summary: $('summary'),
  errorList: $('error-list'),
  btnRowStart: $('btn-row-start'),
  btnRowCancel: $('btn-row-cancel'),
  btnRowDone: $('btn-row-done'),
};

// ─── State ──────────────────────────────────────────────────────────

let currentMode = 'A';
let isRunning = false;

// ─── Init ───────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  // Load saved config
  chrome.storage.local.get(['lastConfig'], result => {
    if (result.lastConfig) {
      const c = result.lastConfig;
      if (c.keyword) dom.keyword.value = c.keyword;
      if (c.marketplace) dom.marketplace.value = c.marketplace;
      if (c.searchTarget) dom.searchTarget.value = String(c.searchTarget);
      if (c.detailTarget) dom.detailTarget.value = String(c.detailTarget);
      if (c.mode) setMode(c.mode);
    }
  });

  // Check if a scrape is running or already completed
  chrome.runtime.sendMessage({ action: 'get_status' }, async status => {
    if (!status) return;
    if (status.status === 'done') {
      showDoneUI(status);
    } else if (status.status === 'idle' || status.status === 'error' || status.status === 'cancelled') {
      // Check storage for saved session
      const result = await chrome.runtime.sendMessage({ action: 'restore_session' });
      if (result && result.restored) {
        const s = await chrome.runtime.sendMessage({ action: 'get_status' });
        if (s && s.search_count > 0) {
          showDoneUI(s);
        }
      }
    } else if (status.status !== 'idle') {
      updateUIForRunning(status);
    }
  });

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

});

// ─── Mode Switching ─────────────────────────────────────────────────

dom.modeTabs.forEach(tab => {
  tab.addEventListener('click', () => setMode(tab.dataset.mode));
});

function setMode(mode) {
  currentMode = mode;
  dom.modeTabs.forEach(t => t.classList.toggle('active', t.dataset.mode === mode));

  dom.fieldKeyword.style.display = (mode === 'A' || mode === 'B') ? '' : 'none';
  dom.fieldAttrs.style.display = mode === 'B' ? '' : 'none';
  dom.fieldAsin.style.display = mode === 'C' ? '' : 'none';

  // Adjust defaults for different modes
  if (mode === 'B') {
    if (dom.searchTarget.value === '48') dom.searchTarget.value = '36';
  } else if (mode === 'C') {
    dom.searchTarget.value = '36';
  }
}

// ─── Start Scraping ─────────────────────────────────────────────────

dom.btnStart.addEventListener('click', async () => {
  const config = getConfig();
  if (!validateConfig(config)) return;

  saveConfig(config);

  isRunning = true;
  updateUIForStart();

  try {
    const response = await chrome.runtime.sendMessage({
      action: 'start_scrape',
      config: config,
    });

    // Response may come after scrape completes, or immediately if error
    if (response && response._meta) {
      onScrapeComplete(response);
    }
  } catch (err) {
    console.error('[Popup] Start error:', err);
    updateUIForError(err.message);
  }
});

// ─── Cancel ─────────────────────────────────────────────────────────

dom.btnCancel.addEventListener('click', async () => {
  await chrome.runtime.sendMessage({ action: 'cancel_scrape' });
  isRunning = false;
  updateUIForIdle();
});

// ─── Download ───────────────────────────────────────────────────────

// All downloads now trigger directly from popup to preserve user gesture.
// Filename is built locally — no background round-trip needed.

dom.btnDownloadJSON.addEventListener('click', async () => {
  dom.btnDownloadJSON.textContent = '...';
  dom.btnDownloadJSON.disabled = true;
  try {
    const resp = await chrome.runtime.sendMessage({ action: 'get_results' });
    const json = JSON.stringify(resp, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    chrome.downloads.download({ url: url, filename: downloadFilename('json'), saveAs: true });
    showToast('JSON downloaded', 'success');
  } catch (err) {
    showToast('Download failed: ' + err.message, 'error');
  }
  dom.btnDownloadJSON.textContent = 'JSON';
  dom.btnDownloadJSON.disabled = false;
});

dom.btnDownloadCSV.addEventListener('click', async () => {
  dom.btnDownloadCSV.textContent = '...';
  dom.btnDownloadCSV.disabled = true;
  try {
    const resp = await chrome.runtime.sendMessage({ action: 'get_csv_data' });
    if (resp && resp.search_csv) {
      // Merge search + detail into one CSV with a separator
      const merged = resp.search_csv + '\n\n--- Detail Pages ---\n\n' + (resp.detail_csv || '');
      const blob = new Blob([merged], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      chrome.downloads.download({ url: url, filename: downloadFilename('csv'), saveAs: true });
      showToast('CSV downloaded', 'success');
    } else {
      showToast('No CSV data available', 'error');
    }
  } catch (err) {
    showToast('Download failed: ' + err.message, 'error');
  }
  dom.btnDownloadCSV.textContent = 'CSV';
  dom.btnDownloadCSV.disabled = false;
});

dom.btnDownloadZIP.addEventListener('click', async () => {
  dom.btnDownloadZIP.textContent = '...';
  dom.btnDownloadZIP.disabled = true;
  try {
    const data = await chrome.runtime.sendMessage({ action: 'get_results' });
    const csvs = await chrome.runtime.sendMessage({ action: 'get_csv_data' });
    const kw = (dom.keyword.value || 'export').replace(/[^a-zA-Z0-9_-]/g, '_').substring(0, 25);

    if (typeof JSZip === 'undefined') {
      showToast('JSZip not loaded', 'error');
    } else {
      const zip = new JSZip();
      zip.file(`${kw}_search.json`, JSON.stringify(data.search_results, null, 2));
      (data.detail_pages || []).forEach((d, i) => {
        const asin = d.asin || `detail_${i}`;
        const copy = JSON.parse(JSON.stringify(d));
        if (copy.screenshots) copy.screenshots = copy.screenshots.map(s => ({ ...s, data_url: '[stripped]' }));
        zip.file(`${kw}_${asin}.json`, JSON.stringify(copy, null, 2));
      });
      if (csvs) {
        zip.file(`${kw}_search.csv`, csvs.search_csv || '');
        zip.file(`${kw}_detail.csv`, csvs.detail_csv || '');
      }
      zip.file(`${kw}_full.json`, JSON.stringify(data, null, 2));

      const blob = await zip.generateAsync({ type: 'blob' });
      const url = URL.createObjectURL(blob);
      chrome.downloads.download({ url: url, filename: downloadFilename('zip'), saveAs: true });
      showToast('ZIP downloaded', 'success');
    }
  } catch (err) {
    showToast('Download failed: ' + err.message, 'error');
  }
  dom.btnDownloadZIP.textContent = 'ZIP';
  dom.btnDownloadZIP.disabled = false;
});

function downloadFilename(ext) {
  const kw = (dom.keyword.value || 'export').replace(/[^a-zA-Z0-9_-]/g, '_').replace(/_+/g, '_').substring(0, 25);
  const ts = new Date().toISOString().replace(/[:.]/g, '-').substring(0, 19);
  return `listing-generator/data/${kw}_${ts}.${ext}`;
}

// ─── Toast ──────────────────────────────────────────────────────────

function showToast(msg, type) {
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.className = 'toast toast-' + (type || 'success');
  toast.textContent = msg;
  toast.style.cssText = `
    position:fixed; bottom:16px; left:16px; right:16px; z-index:9999;
    padding:10px 14px; border-radius:6px; font-size:12px; font-weight:600;
    text-align:center; pointer-events:none;
    background:${type === 'error' ? '#fce4ec' : '#e8f5e9'};
    color:${type === 'error' ? '#c62828' : '#2e7d32'};
    border:1px solid ${type === 'error' ? '#ffcdd2' : '#c8e6c9'};
    opacity:0; transition:opacity 0.2s;
  `;
  document.body.appendChild(toast);
  requestAnimationFrame(() => { toast.style.opacity = '1'; });
  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 250);
  }, 1800);
}

// ─── Restore Session ────────────────────────────────────────────────

dom.btnRestore.addEventListener('click', async () => {
  dom.btnRestore.disabled = true;
  dom.btnRestore.textContent = '...';
  try {
    const result = await chrome.runtime.sendMessage({ action: 'restore_session' });
    if (result && result.restored) {
      dom.summary.innerHTML = `
        <strong>Session Restored</strong><br>
        ${result.message}<br>
        Search: ${result.search_count} | Detail: ${result.detail_count} | Review: ${result.review_count}
      `;
      dom.summary.classList.add('show');
      updateUIForDone();
    } else {
      alert(result?.message || 'No saved session.');
    }
  } catch (err) {
    alert('Restore failed: ' + err.message);
  }
  dom.btnRestore.disabled = false;
  dom.btnRestore.textContent = 'Restore';
});

// ─── Diagnose Review Lite ──────────────────────────────────────────

dom.btnDiagnose.addEventListener('click', async (e) => {
  e.preventDefault();
  dom.btnDiagnose.textContent = '...';
  dom.diagnoseResult.style.display = 'block';
  dom.diagnoseResult.innerHTML = 'Sending diagnostic to active tab...';

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.id || !tab.url?.includes('amazon.com')) {
      dom.diagnoseResult.innerHTML = '⚠ Open an Amazon product page first, then click Diagnose.';
      dom.btnDiagnose.textContent = '🔍 Diagnose Review';
      return;
    }

    // Ping first to verify content script is loaded
    try {
      const ping = await chrome.tabs.sendMessage(tab.id, { action: 'ping' });
      if (!ping || !ping.ready) throw new Error('ping failed');
    } catch (pingErr) {
      dom.diagnoseResult.innerHTML = `❌ Content script not loaded on this tab.<br><small>Try: F5 refresh the Amazon page, then click Diagnose again.<br>Tab: ${tab.url}</small>`;
      dom.btnDiagnose.textContent = '🔍 Diagnose Review';
      return;
    }

    const result = await chrome.tabs.sendMessage(tab.id, { action: 'diagnose_review_lite' });
    let html = `<b>ASIN:</b> ${result.asin}<br>`;
    html += `<b>Hit rate:</b> ${result.summary.present}/${result.summary.total} selectors found<br>`;
    html += `<b>Status:</b> `;
    for (const [key, check] of Object.entries(result.checks)) {
      html += check.found ? '✅' : '❌';
    }
    html += '<br><small>';
    for (const [key, check] of Object.entries(result.checks)) {
      if (!check.found) html += `<span style="color:#c62828">❌ ${key}</span><br>`;
    }
    html += '</small>';
    if (result._text_dump) {
      html += '<br><b>Review area elements:</b><br><small>';
      result._text_dump.forEach(function(line) { html += line + '<br>'; });
      html += '</small>';
    }
    if (result.suggestions.length > 0) {
      html += `<b>Suggestions:</b><br><small>${result.suggestions.join('<br>')}</small>`;
    }
    dom.diagnoseResult.innerHTML = html;
  } catch (err) {
    dom.diagnoseResult.innerHTML = `❌ ${err.message}<br><small>Make sure the extension is refreshed and you're on an Amazon product page.</small>`;
  }
  dom.btnDiagnose.textContent = '🔍 Diagnose Review';
});

// ─── Diagnose A+ ───────────────────────────────────────────────────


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

document.getElementById('btn-diagnose-aplus').addEventListener('click', async (e) => {
  e.preventDefault();
  dom.diagnoseResult.style.display = 'block';
  dom.diagnoseResult.innerHTML = 'Diagnosing A+...';

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.id || !tab.url?.includes('amazon.com')) {
      dom.diagnoseResult.innerHTML = '⚠ Open an Amazon product page first.';
      return;
    }
    // Ping
    await chrome.tabs.sendMessage(tab.id, { action: 'ping' });
    const result = await chrome.tabs.sendMessage(tab.id, { action: 'diagnose_aplus' });
    if (!result.found) {
      dom.diagnoseResult.innerHTML = '❌ No A+ container found on this page.';
      return;
    }
    var html = '<b>A+ Headings:</b><br><small>';
    result.headings.forEach(function(h) { html += h + '<br>'; });
    html += '</small><br><b>A+ Classes:</b><br><small>';
    result.classes.forEach(function(c) { html += c + '<br>'; });
    html += '</small>';
    dom.diagnoseResult.innerHTML = html;
  } catch (err) {
    dom.diagnoseResult.innerHTML = '❌ ' + err.message;
  }
});

// ─── Reset ──────────────────────────────────────────────────────────

dom.btnReset.addEventListener('click', async () => {
  await chrome.runtime.sendMessage({ action: 'reset' });
  isRunning = false;
  updateUIForIdle();
  dom.summary.classList.remove('show');
  dom.errorList.classList.remove('show');
});

// ─── Load JSON (manual file upload for offline mode) ────────────────

dom.btnLoad.addEventListener('click', () => {
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = '.json';
  input.onchange = e => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result);
        // Store for later download/use
        chrome.storage.local.set({ manualData: data }, () => {
          dom.summary.innerHTML = `
            <strong>JSON Loaded ✓</strong><br>
            Keyword: ${data.keyword || '—'}<br>
            Search Results: ${data.search_results?.length || 0}<br>
            Detail Pages: ${data.detail_pages?.length || 0}<br>
            Review Lite: ${data.review_lite?.length || 0}
          `;
          dom.summary.classList.add('show');
          dom.btnRowDone.style.display = 'flex';
        });
      } catch (err) {
        alert('Invalid JSON file: ' + err.message);
      }
    };
    reader.readAsText(file);
  };
  input.click();
});

// ─── Progress Listener ──────────────────────────────────────────────

chrome.runtime.onMessage.addListener(message => {
  if (message.action === 'progress_update') {
    updateProgressUI(message.progress, message.status);
  }
  if (message.action === 'error_report') {
    addErrorToList(message.error);
  }
  if (message.action === 'scrape_complete') {
    onScrapeComplete(message.summary);
  }
});

// ─── UI State Management ────────────────────────────────────────────

function updateUIForStart() {
  dom.btnRowStart.style.display = 'none';
  dom.btnRowCancel.style.display = 'flex';
  dom.btnRowDone.style.display = 'none';
  dom.progressWrap.style.display = 'block';
  dom.summary.classList.remove('show');
  dom.errorList.classList.remove('show');
  dom.errorList.innerHTML = '';

  dom.progressBarFill.style.width = '0%';
  dom.progressPhase.textContent = 'Initializing';
  dom.progressCount.textContent = '—';
  dom.progressMsg.textContent = 'Starting browser automation...';
  updateStatusBadge('searching');

  // Disable config changes
  setConfigEnabled(false);
}

function updateUIForRunning(status) {
  isRunning = true;
  dom.btnRowStart.style.display = 'none';
  dom.btnRowCancel.style.display = 'flex';
  dom.btnRowDone.style.display = 'none';
  dom.progressWrap.style.display = 'block';
  setConfigEnabled(false);

  // Restore progress
  if (status.progress) {
    updateProgressUI(status.progress, status.status);
  }
}

function updateUIForDone() {
  dom.btnRowStart.style.display = 'none';
  dom.btnRowCancel.style.display = 'none';
  dom.btnRowDone.style.display = 'flex';
  setConfigEnabled(false);
}

function showDoneUI(status) {
  updateUIForDone();
  updateStatusBadge('done');
  dom.progressWrap.style.display = 'block';
  dom.progressBarFill.style.width = '100%';
  dom.progressPhase.textContent = 'done';
  dom.progressCount.textContent = `${status.detail_count || 0} / ${status.detail_count || 0}`;
  dom.progressMsg.textContent = `Complete — ${status.search_count || 0} search, ${status.detail_count || 0} detail`;
  dom.summary.innerHTML = `
    <strong>Scrape Complete ✓</strong><br>
    Search: <strong>${status.search_count || 0}</strong> | Detail: <strong>${status.detail_count || 0}</strong> | Review: <strong>${status.review_count || 0}</strong><br>
    Errors: ${status.errors || 0} | Elapsed: ${formatDuration(status.elapsed_seconds)}
  `;
  dom.summary.classList.add('show');
}

function updateUIForError(msg) {
  dom.btnRowStart.style.display = 'none';
  dom.btnRowCancel.style.display = 'none';
  dom.btnRowDone.style.display = 'flex';
  updateStatusBadge('error');
  dom.progressMsg.textContent = 'Error: ' + msg;
  setConfigEnabled(true);
}

function updateUIForIdle() {
  dom.btnRowStart.style.display = 'flex';
  dom.btnRowCancel.style.display = 'none';
  dom.btnRowDone.style.display = 'none';
  dom.progressWrap.style.display = 'none';
  updateStatusBadge('idle');
  setConfigEnabled(true);
}

function setConfigEnabled(enabled) {
  dom.keyword.disabled = !enabled;
  dom.attrs.disabled = !enabled;
  dom.asin.disabled = !enabled;
  dom.searchTarget.disabled = !enabled;
  dom.detailTarget.disabled = !enabled;
  dom.marketplace.disabled = !enabled;
  if (dom.enableScreenshots) dom.enableScreenshots.disabled = !enabled;
  dom.modeTabs.forEach(t => t.disabled = !enabled);
}

function updateProgressUI(progress, status) {
  if (!progress) return;

  dom.progressPhase.textContent = progress.phase || status || '—';
  dom.progressMsg.textContent = progress.message || '';

  if (progress.total > 0) {
    const pct = Math.round((progress.current / progress.total) * 100);
    dom.progressBarFill.style.width = pct + '%';
    dom.progressCount.textContent = `${progress.current} / ${progress.total}`;
  } else {
    dom.progressBarFill.style.width = '0%';
    dom.progressCount.textContent = progress.current ? String(progress.current) : '—';
  }

  updateStatusBadge(status || progress.phase);
}

function updateStatusBadge(status) {
  dom.statusBadge.textContent = status || 'idle';
  dom.statusBadge.className = 'status-badge ' + (status || 'idle');
}

function addErrorToList(error) {
  dom.errorList.classList.add('show');
  const div = document.createElement('div');
  div.className = 'err-item';
  div.textContent = `[${error.layer || '?'}] ${error.message}`;
  dom.errorList.appendChild(div);
}

function onScrapeComplete(response) {
  isRunning = false;
  updateUIForDone();
  updateStatusBadge('done');

  const meta = response._meta || response;
  const sr = meta.search_results_count || (response.search_results?.length || 0);
  const dp = meta.detail_pages_count || (response.detail_pages?.length || 0);
  const rl = meta.review_lite_count || (response.review_lite?.length || 0);
  const errs = (response.errors?.length || meta.errors || 0);
  const elapsed = meta.elapsed_seconds || 0;

  dom.progressBarFill.style.width = '100%';
  dom.progressCount.textContent = `${dp} / ${dp}`;
  dom.progressMsg.textContent = `Done in ${formatDuration(elapsed)}`;

  dom.summary.innerHTML = `
    <strong>Scrape Complete ✓</strong><br>
    Search results: <strong>${sr}</strong> &nbsp;|&nbsp;
    Detail pages: <strong>${dp}</strong> &nbsp;|&nbsp;
    Review Lite: <strong>${rl}</strong><br>
    Errors: ${errs} &nbsp;|&nbsp;
    Elapsed: ${formatDuration(elapsed)}
  `;
  dom.summary.classList.add('show');

  if (errs > 0) {
    dom.errorList.classList.add('show');
    (response.errors || []).forEach(e => addErrorToList(e));
  }
}

// ─── Config ─────────────────────────────────────────────────────────

function getConfig() {
  let keyword = '';
  const mode = currentMode;

  if (mode === 'A') {
    keyword = dom.keyword.value.trim();
  } else if (mode === 'B') {
    const base = dom.keyword.value.trim();
    const attrs = dom.attrs.value.trim();
    keyword = attrs ? `${base}, ${attrs}` : base;
  } else if (mode === 'C') {
    keyword = dom.asin.value.trim();
  }

  return {
    keyword: keyword,
    mode: mode,
    marketplace: dom.marketplace.value,
    search_target: parseInt(dom.searchTarget.value),
    detail_target: parseInt(dom.detailTarget.value),
    enable_screenshots: dom.enableScreenshots.checked,
  };
}

function validateConfig(config) {
  if (!config.keyword) {
    alert('Please enter a keyword or ASIN.');
    return false;
  }
  if (currentMode === 'C' && !/^B0[A-Z0-9]{8}$/i.test(config.keyword)) {
    // Warn but allow — might be a different marketplace ASIN format
    if (!confirm('ASIN format looks unusual. Continue anyway?')) return false;
  }
  return true;
}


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

function saveConfig(config) {
  chrome.storage.local.set({ lastConfig: config });
}

// ─── Helpers ────────────────────────────────────────────────────────

function formatDuration(seconds) {
  if (!seconds || seconds === 0) return '—';
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}
