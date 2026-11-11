/* ============================================================
   storage.js - LocalStorage Persistence Layer
   All keys prefixed "alg_" to avoid collision.
   ============================================================ */

// --- Constants ---
const STORAGE_PREFIX = 'alg_';
const MAX_HISTORY = 50;
let storageAvailable = true;

// --- Initialize ---
(function checkStorage() {
  try {
    const testKey = STORAGE_PREFIX + 'test';
    localStorage.setItem(testKey, '1');
    localStorage.removeItem(testKey);
    storageAvailable = true;
  } catch (e) {
    storageAvailable = false;
    console.warn('LocalStorage unavailable. History and state will not be saved.');
  }
})();

function isStorageAvailable() {
  return storageAvailable;
}

// --- API Key ---
function saveApiKey(key) {
  if (!storageAvailable) return false;
  try {
    localStorage.setItem(STORAGE_PREFIX + 'api_key', btoa(key || ''));
    return true;
  } catch (e) { return false; }
}

function getApiKey() {
  if (!storageAvailable) return null;
  try {
    const encoded = localStorage.getItem(STORAGE_PREFIX + 'api_key');
    if (!encoded) return null;
    return atob(encoded);
  } catch (e) { return null; }
}

// --- Wizard State ---
function saveState(state) {
  if (!storageAvailable) return false;
  try {
    const data = { ...state, _lastSaved: new Date().toISOString() };
    localStorage.setItem(STORAGE_PREFIX + 'state', JSON.stringify(data));
    return true;
  } catch (e) {
    // Quota exceeded: try trimming history
    try {
      trimHistory(10);
      localStorage.setItem(STORAGE_PREFIX + 'state', JSON.stringify({ ...state, _lastSaved: new Date().toISOString() }));
      return true;
    } catch (e2) {
      console.warn('Failed to save state: storage full');
      return false;
    }
  }
}

function loadState() {
  if (!storageAvailable) return null;
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + 'state');
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (e) { return null; }
}

function clearState() {
  if (!storageAvailable) return;
  localStorage.removeItem(STORAGE_PREFIX + 'state');
}

// --- History ---
function saveToHistory(entry) {
  if (!storageAvailable) return false;
  try {
    const history = getHistoryRaw();

    // Remove duplicate by id if exists
    const existingIdx = history.findIndex(h => h.id === entry.id);
    if (existingIdx >= 0) history.splice(existingIdx, 1);

    // Add to front
    history.unshift({
      ...entry,
      savedAt: new Date().toISOString()
    });

    // Cap
    if (history.length > MAX_HISTORY) history.length = MAX_HISTORY;

    localStorage.setItem(STORAGE_PREFIX + 'history', JSON.stringify(history));
    return true;
  } catch (e) {
    console.warn('Failed to save history:', e.message);
    return false;
  }
}

function getHistory() {
  return getHistoryRaw();
}

function getHistoryById(id) {
  return getHistoryRaw().find(h => h.id === id) || null;
}

function deleteHistory(id) {
  if (!storageAvailable) return false;
  try {
    let history = getHistoryRaw();
    history = history.filter(h => h.id !== id);
    localStorage.setItem(STORAGE_PREFIX + 'history', JSON.stringify(history));
    return true;
  } catch (e) { return false; }
}

function getHistoryRaw() {
  if (!storageAvailable) return [];
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + 'history');
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch (e) { return []; }
}

function trimHistory(count) {
  const history = getHistoryRaw();
  if (history.length > count) {
    history.length = count;
    localStorage.setItem(STORAGE_PREFIX + 'history', JSON.stringify(history));
  }
}

// --- Settings ---
function saveSettings(settings) {
  if (!storageAvailable) return false;
  try {
    const current = getSettings();
    const merged = { ...current, ...settings };
    localStorage.setItem(STORAGE_PREFIX + 'settings', JSON.stringify(merged));
    return true;
  } catch (e) { return false; }
}

function getSettings() {
  if (!storageAvailable) return { defaultCategory: 'Hardware & Tools', temperature: 0.8, maxTokens: 3000 };
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + 'settings');
    if (!raw) return { defaultCategory: 'Hardware & Tools', temperature: 0.8, maxTokens: 3000 };
    return JSON.parse(raw);
  } catch (e) {
    return { defaultCategory: 'Hardware & Tools', temperature: 0.8, maxTokens: 3000 };
  }
}

// --- Export Helpers ---
function exportHistoryAsCSV() {
  const history = getHistory();
  if (!history.length) return '';

  const headers = ['Date', 'Product Name', 'Category', 'Variants', 'Title (EN)', 'Bullets (EN)', 'Description (EN)', 'Search Terms (EN)'];

  const rows = history.map(h => {
    const v = (h.variants && h.variants[0]) || {};
    return [
      h.savedAt || h.timestamp || '',
      h.productName || '',
      h.category || '',
      (h.variants || []).length,
      v.titleEN || '',
      (v.bulletsEN || []).join(' | '),
      v.descriptionEN || '',
      (v.searchTermsEN || []).join(', ')
    ];
  });

  const csvContent = [headers, ...rows]
    .map(row => row.map(cell => {
      const str = String(cell || '');
      // Escape commas and quotes
      if (str.includes(',') || str.includes('"') || str.includes('\n')) {
        return '"' + str.replace(/"/g, '""') + '"';
      }
      return str;
    }).join(','))
    .join('\n');

  return csvContent;
}

function downloadCSV(csvContent, filename) {
  const blob = new Blob(['﻿' + csvContent], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function getStorageUsage() {
  if (!storageAvailable) return 0;
  let bytes = 0;
  for (let i = 0; i < localStorage.length; i++) {
    const key = localStorage.key(i);
    if (key && key.startsWith(STORAGE_PREFIX)) {
      bytes += localStorage.getItem(key).length * 2; // approximate UTF-16
    }
  }
  return bytes;
}
