/* ============================================================
   app.js - Main Controller (AI Semantic Understanding Paradigm)

   5-Step Workflow:
   1. 信息收集 → 2. 需求挖掘 → 3. 模块生成 → 4. AI安检 → 5. 最终输出

   Paradigm shift:
   - Old: keyword density → New: AI semantic understanding
   - Old: describe product → New: answer buyer questions
   - Old: repeat keywords → New: one word, one best position
   ============================================================ */

// --- Password Config ---
const HARDCODED_PASSWORD_HASH = '';
const PASSWORD_STORAGE_KEY = 'alg_password_hash';

async function hashPassword(password) {
  const encoder = new TextEncoder();
  const data = encoder.encode(password);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  return Array.from(new Uint8Array(hashBuffer))
    .map(b => b.toString(16).padStart(2, '0'))
    .join('');
}

async function getEffectivePasswordHash() {
  if (HARDCODED_PASSWORD_HASH) return HARDCODED_PASSWORD_HASH;
  try { return localStorage.getItem(PASSWORD_STORAGE_KEY) || ''; } catch { return ''; }
}

async function savePasswordToStorage(password) {
  const hash = await hashPassword(password);
  try { localStorage.setItem(PASSWORD_STORAGE_KEY, hash); return hash; } catch { return ''; }
}

function clearPasswordFromStorage() {
  try { localStorage.removeItem(PASSWORD_STORAGE_KEY); } catch { /* ignore */ }
}

async function checkPassword(input) {
  const hash = await getEffectivePasswordHash();
  if (!hash) return true;
  const inputHash = await hashPassword(input);
  return inputHash === hash;
}

// --- State ---
const state = {
  currentStep: 1,
  mode: 'new', // 'new' | 'optimize'
  productName: '',
  category: 'Hardware & Tools',
  brandTone: 'Professional, trustworthy, direct. Focus on quantified performance.',
  coreKeywords: [],
  competitorASINs: [],
  buyerQuestions: '',
  existingListingText: '',
  // Product details
  specs: [],
  materials: '',
  sizes: [],
  colors: [],
  advantages: '',
  // Step 2 results
  gapAnalysis: null,       // new mode: competitor reverse analysis
  existingAudit: null,     // optimize mode: existing listing audit
  confirmedQuestions: [],  // buyer questions confirmed after analysis
  // Step 3 results
  variants: [],
  activeVariantIndex: 0,
  isGenerating: false,
  conversationMessages: [],
  // Step 4 results
  aiSecurityReport: null,
  // Step 5 results
  qualityReports: [],
  aiReadinessReport: null,
  // Misc
  images: [],
  variantBatch: [],
  isEditing: false
};

// --- DOM Helpers ---
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const stepContainers = {
  1: $('#step1-container'), 2: $('#step2-container'),
  3: $('#step3-container'), 4: $('#step4-container'), 5: $('#step5-container')
};

// --- Toast ---
function showToast(message, type = 'info', duration = 3500) {
  const container = $('#toast-container');
  const toast = document.createElement('div');
  toast.className = `toast toast--${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0'; toast.style.transform = 'translateX(100%)';
    toast.style.transition = '0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// --- Loading Overlay ---
function showLoading(text = 'Loading...') {
  $('#global-loading-text').textContent = text;
  $('#global-loading-overlay').classList.remove('hidden');
}
function hideLoading() { $('#global-loading-overlay').classList.add('hidden'); }

// --- State Persistence ---
function persistState() { saveState(state); }

// --- Tag Input ---
function setupTagInput(containerId, listId, inputId, maxTags, stateArray) {
  const container = $(containerId);
  const list = $(listId);
  const input = $(inputId);
  if (!container || !list || !input) return;

  const renderTags = () => {
    list.innerHTML = stateArray.map((tag, i) =>
      `<span class="tag">${escapeHTML(tag)}<span class="tag-remove" data-index="${i}">&times;</span></span>`
    ).join('');
    input.style.display = stateArray.length >= maxTags ? 'none' : '';
  };

  list.addEventListener('click', (e) => {
    const removeBtn = e.target.closest('.tag-remove');
    if (removeBtn) {
      stateArray.splice(parseInt(removeBtn.dataset.index), 1);
      renderTags(); persistState();
    }
  });

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      const val = input.value.replace(/,/g, '').trim();
      if (val && stateArray.length < maxTags && !stateArray.includes(val)) {
        stateArray.push(val); input.value = '';
        renderTags(); persistState();
      }
    }
    if (e.key === 'Backspace' && input.value === '' && stateArray.length > 0) {
      stateArray.pop(); renderTags(); persistState();
    }
  });
  renderTags();
}

// --- KV Repeater ---
function setupKVRepeater(repeaterId, addBtnId, stateArray, fields) {
  const repeater = $(repeaterId);
  const addBtn = $(addBtnId);
  if (!repeater || !addBtn) return;

  const render = () => {
    const rows = repeater.querySelectorAll('.kv-row:not(.header-row)');
    rows.forEach(r => r.remove());
    stateArray.forEach((item, i) => {
      const row = document.createElement('div');
      row.className = 'kv-row';
      row.innerHTML = fields.map(f =>
        `<input type="text" class="kv-input" data-field="${f}" data-index="${i}" value="${escapeHTML(item[f] || '')}" placeholder="${f}">`
      ).join('') + '<button class="btn-remove-row" data-index="' + i + '">&times;</button>';
      repeater.appendChild(row);
    });
  };

  repeater.addEventListener('input', (e) => {
    const input = e.target.closest('.kv-input');
    if (input) {
      const idx = parseInt(input.dataset.index);
      const field = input.dataset.field;
      if (stateArray[idx]) { stateArray[idx][field] = input.value; persistState(); }
    }
  });

  repeater.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-remove-row');
    if (btn) { stateArray.splice(parseInt(btn.dataset.index), 1); render(); persistState(); }
  });

  addBtn.addEventListener('click', () => {
    const newItem = {}; fields.forEach(f => { newItem[f] = ''; });
    stateArray.push(newItem); render(); persistState();
  });

  render();
}

// --- Step Navigation ---
function goToStep(step) {
  // Validation
  if (step > state.currentStep) {
    if (state.currentStep === 1) {
      if (!state.productName.trim()) { showToast('请输入产品名称', 'warning'); return; }
      if (state.coreKeywords.length === 0) { showToast('请至少输入1个目标关键词', 'warning'); return; }
      if (!state.buyerQuestions.trim()) { showToast('请填写买家常问问题（新范式核心）', 'warning'); return; }
      if (state.mode === 'optimize' && !state.existingListingText.trim()) {
        showToast('优化模式需要粘贴现有 listing 文案', 'warning'); return;
      }
    }
    if (state.currentStep === 2 && step > 2) {
      if (!state.gapAnalysis && !state.existingAudit) {
        showToast('请先完成需求挖掘分析', 'warning'); return;
      }
    }
  }

  state.currentStep = step;
  Object.values(stepContainers).forEach(c => c.classList.add('hidden'));
  if (stepContainers[step]) stepContainers[step].classList.remove('hidden');
  updateStepIndicator();
  window.scrollTo({ top: 0, behavior: 'smooth' });

  // Auto-triggers
  if (step === 3 && state.variants.length === 0 && !state.isGenerating) {
    generateListings();
  }
  if (step === 4 && !state.aiSecurityReport && state.variants.length > 0) {
    runAISecurityCheck();
  }
  if (step === 5) {
    runAllQualityChecks();
    renderStep5();
  }

  persistState();
}

function updateStepIndicator() {
  const steps = $$('.step');
  const connectors = $$('.step-connector');
  steps.forEach(s => {
    const stepNum = parseInt(s.dataset.step);
    s.classList.remove('step--active', 'step--completed');
    if (stepNum < state.currentStep) s.classList.add('step--completed');
    if (stepNum === state.currentStep) s.classList.add('step--active');
  });
  connectors.forEach((c, i) => {
    c.classList.toggle('step-connector--active', i + 1 < state.currentStep);
  });
}

// --- Mode Switch ---
function switchMode(mode) {
  state.mode = mode;
  $$('.mode-btn').forEach(b => b.classList.remove('mode-btn--active'));
  if (mode === 'new') {
    $('#mode-new').classList.add('mode-btn--active');
    $('#existing-listing-section').classList.add('hidden');
    $('#step2-desc').textContent = '竞品逆向分析：从竞品差评、Q&A缺口、回避话题中提取买家真正关心的问题';
  } else {
    $('#mode-optimize').classList.add('mode-btn--active');
    $('#existing-listing-section').classList.remove('hidden');
    $('#step2-desc').textContent = '现有Listing审计：分析哪些买家问题已被回答、哪些缺失、哪些句子在堆关键词';
  }
  persistState();
}

// --- Step 1: Collect user inputs ---
function collectStep1Inputs() {
  state.productName = $('#product-name').value.trim();
  state.category = $('#category').value.trim() || 'Hardware & Tools';
  state.brandTone = $('#brand-tone').value;
  state.buyerQuestions = $('#buyer-questions').value.trim();
  state.materials = $('#materials').value.trim();
  state.advantages = $('#advantages').value.trim();
  if (state.mode === 'optimize') {
    state.existingListingText = $('#existing-listing-text').value.trim();
  }
  persistState();
}

// --- Step 2: 需求挖掘 (Demand Discovery) ---
async function handleStep1Submit() {
  collectStep1Inputs();

  if (!state.productName) { showToast('请输入产品名称', 'warning'); return; }
  if (state.coreKeywords.length === 0) { showToast('请至少输入1个目标关键词', 'warning'); return; }
  if (!state.buyerQuestions.trim()) { showToast('请填写买家常问问题', 'warning'); return; }
  if (state.mode === 'optimize' && !state.existingListingText.trim()) {
    showToast('优化模式需要粘贴现有 listing', 'warning'); return;
  }

  goToStep(2);

  if (state.mode === 'new') {
    await runCompetitorReverseAnalysis();
  } else {
    await runExistingListingAudit();
  }
}

function showStep2Loading() {
  $('#step2-loading').classList.remove('hidden');
  $$('#step2-content .card, #step2-content .empty-state').forEach(el => {
    if (!el.id || !el.id.startsWith('step2-')) el.classList.add('hidden');
  });
}

async function runCompetitorReverseAnalysis() {
  showStep2Loading();

  const promptConfig = competitorReverseAnalysisPrompt(
    state.productName, state.category, state.coreKeywords, state.competitorASINs
  );

  try {
    const result = await callWithRetry(promptConfig);
    state.gapAnalysis = result;
    state.existingAudit = null;

    // Merge user questions with AI-discovered questions
    const userQuestions = state.buyerQuestions.split('\n').filter(l => l.trim());
    const aiQuestions = (result.marketGapAnalysis?.topBuyerQuestions || []);
    state.confirmedQuestions = [...new Set([...userQuestions, ...aiQuestions])];

    renderStep2GapAnalysis();
    showToast('竞品逆向分析完成！已提取买家问题缺口', 'success');
  } catch (error) {
    showStep2Error(error.message);
  }
}

async function runExistingListingAudit() {
  showStep2Loading();

  const listingText = [
    '=== EXISTING LISTING ===', state.existingListingText,
    '=== USER IDENTIFIED BUYER QUESTIONS ===', state.buyerQuestions
  ].join('\n');

  const context = `Product: ${state.productName}\nCategory: ${state.category}\nKeywords: ${state.coreKeywords.join(', ')}`;

  const promptConfig = existingListingAuditPrompt(listingText, context);

  try {
    const result = await callWithRetry(promptConfig);
    state.existingAudit = result;
    state.gapAnalysis = null;

    // Extract questions from audit
    const auditQuestions = (result.buyerQuestionCoverage?.questionsNotAnswered || []);
    const userQuestions = state.buyerQuestions.split('\n').filter(l => l.trim());
    state.confirmedQuestions = [...new Set([...userQuestions, ...auditQuestions])];

    renderStep2ExistingAudit();
    showToast('现有 Listing 审计完成！', 'success');
  } catch (error) {
    showStep2Error(error.message);
  }
}

function renderStep2GapAnalysis() {
  const ga = state.gapAnalysis;
  if (!ga) return;

  $('#step2-loading').classList.add('hidden');
  $('#step2-empty').classList.add('hidden');

  let html = '';

  // Market gap analysis card
  const mga = ga.marketGapAnalysis || {};
  html += `<div class="card market-summary" style="border-left: 4px solid var(--color-error);">
    <h3>市场缺口分析</h3>
    <div class="market-summary-grid">
      <div class="summary-item"><label>目标人群</label><span>${escapeHTML((mga.targetAudience || []).join('、'))}</span></div>
      <div class="summary-item"><label>使用场景</label><span>${escapeHTML((mga.usageScenarios || []).join('、'))}</span></div>
    </div>
    <div style="margin-top:14px">
      <strong style="font-size:0.9rem">买家最关心但竞品没回答的问题：</strong>
      <ol style="margin:6px 0;padding-left:18px;font-size:0.85rem;color:var(--color-error)">
        ${(mga.topBuyerQuestions || []).map(q => `<li style="margin-bottom:4px"><strong>${escapeHTML(q)}</strong></li>`).join('')}
      </ol>
    </div>
    <div style="margin-top:10px">
      <strong style="font-size:0.85rem">竞品共同的差评主题：</strong>
      <p style="font-size:0.82rem;color:var(--color-text-secondary)">${escapeHTML((mga.commonPainPoints || []).join('；'))}</p>
    </div>
    <div style="margin-top:8px">
      <strong style="font-size:0.85rem">可以量化的卖点机会：</strong>
      <p style="font-size:0.82rem;color:var(--color-success)">${escapeHTML((mga.quantifiedClaimsToMake || []).join('；'))}</p>
    </div>
    <div style="margin-top:8px">
      <strong style="font-size:0.85rem">差异化切入角度：</strong>
      <p style="font-size:0.82rem">${escapeHTML((mga.differentiationAngles || []).join('；'))}</p>
    </div>
  </div>`;

  // Competitor detail cards
  const competitors = ga.competitors || [];
  if (competitors.length > 0) {
    html += `<h4 style="margin:16px 0 8px">竞品逐个分析</h4>
    <div class="competitor-grid">`;
    competitors.forEach(c => {
      html += `<div class="competitor-card" style="border-left-color:var(--color-error)">
        <span class="competitor-rank">#${c.rank} · ${escapeHTML(c.estimatedPriceRange || 'N/A')} · ⭐${escapeHTML(c.estimatedRating || 'N/A')}</span>
        <div class="competitor-title">${escapeHTML((c.estimatedTitle || '').substring(0, 100))}</div>
        <div style="margin-top:8px;font-size:0.82rem">
          <p><strong>差评暴露的问题：</strong></p>
          <ul style="margin:2px 0;padding-left:16px;color:var(--color-error)">${(c.negativeReviewThemes || []).map(t => `<li>${escapeHTML(t)}</li>`).join('')}</ul>
          <p style="margin-top:4px"><strong>Q&A 中未被回答的问题：</strong></p>
          <ul style="margin:2px 0;padding-left:16px;color:var(--color-warning)">${(c.unansweredQA || []).map(q => `<li>${escapeHTML(q)}</li>`).join('')}</ul>
          <p style="margin-top:4px"><strong>刻意回避的话题：</strong></p>
          <ul style="margin:2px 0;padding-left:16px">${(c.avoidedTopics || []).map(t => `<li>${escapeHTML(t)}</li>`).join('')}</ul>
          <p style="margin-top:4px"><strong>缺少量化的表述：</strong></p>
          <ul style="margin:2px 0;padding-left:16px;color:var(--color-warning)">${(c.missingQuantifiers || []).map(m => `<li>${escapeHTML(m)}</li>`).join('')}</ul>
        </div>
        ${c.strengths && c.strengths.length ? `<p style="margin-top:6px;font-size:0.8rem;color:var(--color-success)"><strong>优势（需应对）：</strong> ${escapeHTML(c.strengths.join('；'))}</p>` : ''}
      </div>`;
    });
    html += '</div>';
  }

  // Confirmed buyer questions
  html += `<div class="card" style="margin-top:16px;border-left:4px solid var(--color-primary)">
    <h3>确认的买家问题清单（将作为五点主题）</h3>
    <ol style="margin:8px 0;padding-left:18px;font-size:0.85rem">
      ${state.confirmedQuestions.map(q => `<li style="margin-bottom:3px">${escapeHTML(q)}</li>`).join('')}
    </ol>
    <p class="form-hint">这些问题将在下一步驱动 listing 生成。如有遗漏，请返回上一步补充。</p>
  </div>`;

  $('#step2-content').innerHTML = $('#step2-content').innerHTML.replace(
    $('#step2-loading').outerHTML, ''
  ) + html;

  // Re-bind loading reference
  $('#step2-loading').classList.add('hidden');
}

function renderStep2ExistingAudit() {
  const audit = state.existingAudit;
  if (!audit) return;

  $('#step2-loading').classList.add('hidden');
  $('#step2-empty').classList.add('hidden');

  let html = '';

  // Diagnosis
  html += `<div class="card" style="border-left:4px solid ${audit.score >= 65 ? 'var(--color-success)' : 'var(--color-error)'}">
    <h3>诊断结果：${escapeHTML(audit.overallDiagnosis || '')}</h3>
    <div style="margin-top:10px;font-size:2rem;font-weight:800;color:${audit.score >= 65 ? 'var(--color-success)' : 'var(--color-error)'}">${audit.score || 0} / 100</div>
  </div>`;

  // 4-type extractability
  const fourType = audit.fourTypeExtractability || {};
  html += `<div class="card">
    <h3>AI 可提取性检查</h3>
    <div class="coverage-grid">
      <div class="coverage-item ${fourType.who === 'ok' ? 'coverage-item--covered' : 'coverage-item--missing'}">${fourType.who === 'ok' ? '✅' : '❌'} 目标用户</div>
      <div class="coverage-item ${fourType.where === 'ok' ? 'coverage-item--covered' : 'coverage-item--missing'}">${fourType.where === 'ok' ? '✅' : '❌'} 使用场景</div>
      <div class="coverage-item ${fourType.numbers === 'ok' ? 'coverage-item--covered' : 'coverage-item--missing'}">${fourType.numbers === 'ok' ? '✅' : '❌'} 量化数据</div>
      <div class="coverage-item ${fourType.differentiation === 'ok' ? 'coverage-item--covered' : 'coverage-item--missing'}">${fourType.differentiation === 'ok' ? '✅' : '❌'} 差异化</div>
    </div>
  </div>`;

  // Questions not answered
  if (audit.buyerQuestionCoverage?.questionsNotAnswered?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-error)">
      <h3>未被回答的买家问题</h3>
      <ul style="color:var(--color-error);padding-left:18px;font-size:0.85rem">
        ${audit.buyerQuestionCoverage.questionsNotAnswered.map(q => `<li>${escapeHTML(q)}</li>`).join('')}
      </ul>
    </div>`;
  }

  // Keyword issues
  if (audit.keywordIssues?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-warning)">
      <h3>关键词问题（旧范式痕迹）</h3>
      <ul class="flag-list">
        ${audit.keywordIssues.map(k => `<li class="flag-item flag-item--warning"><span class="flag-icon">⚠️</span><span><strong>${escapeHTML(k.word)}</strong>: ${escapeHTML(k.issue)} → ${escapeHTML(k.fix || '')}</span></li>`).join('')}
      </ul>
    </div>`;
  }

  // Module role violations
  if (audit.moduleRoleViolations?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-warning)">
      <h3>模块角色错位</h3>
      <ul class="flag-list">
        ${audit.moduleRoleViolations.map(v => `<li class="flag-item flag-item--warning"><span class="flag-icon">🔄</span><span><strong>${escapeHTML(v.module)}</strong>: ${escapeHTML(v.violation)} → ${escapeHTML(v.fix || '')}</span></li>`).join('')}
      </ul>
    </div>`;
  }

  // Priority fixes
  if (audit.priorityFixes?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-primary)">
      <h3>优先修改项</h3>
      <ol style="padding-left:18px;font-size:0.85rem">
        ${audit.priorityFixes.map(f => `<li style="margin-bottom:4px">${escapeHTML(f)}</li>`).join('')}
      </ol>
    </div>`;
  }

  $('#step2-content').innerHTML = $('#step2-content').innerHTML.replace(
    $('#step2-loading').outerHTML, ''
  ) + html;

  $('#step2-loading').classList.add('hidden');
}

function showStep2Error(message) {
  $('#step2-loading').classList.add('hidden');
  $('#step2-empty').classList.remove('hidden');
  showToast('需求挖掘失败: ' + message, 'error');
}

// --- Step 3: 模块分工生成 ---
async function generateListings() {
  if (state.isGenerating) return;

  state.isGenerating = true;
  state.conversationMessages = [];
  $('#step3-loading').classList.remove('hidden');
  $$('#step3-content .variant-tabs, #step3-content .variant-content, #step3-content .empty-state').forEach(el => el.classList.add('hidden'));
  $('#conversation-history').innerHTML = '';

  const productData = {
    productName: state.productName, category: state.category,
    coreKeywords: state.coreKeywords, specs: state.specs,
    materials: state.materials, sizes: state.sizes,
    colors: state.colors, advantages: state.advantages,
  };

  // Compile competitor gaps
  const competitorGaps = [];
  if (state.gapAnalysis) {
    const mga = state.gapAnalysis.marketGapAnalysis || {};
    if (mga.commonPainPoints) competitorGaps.push('Pain Points: ' + mga.commonPainPoints.join('; '));
    if (mga.quantifiedClaimsToMake) competitorGaps.push('Quantified Claims: ' + mga.quantifiedClaimsToMake.join('; '));
    if (mga.differentiationAngles) competitorGaps.push('Differentiation: ' + mga.differentiationAngles.join('; '));
  }
  if (state.existingAudit?.priorityFixes) {
    competitorGaps.push('Fixes Needed: ' + state.existingAudit.priorityFixes.join('; '));
  }

  try {
    showToast('正在用 Rufus 改写链生成文案...', 'info', 3000);
    const result = await callWithRetry(moduleGenerationPrompt(
      productData, state.confirmedQuestions, competitorGaps, state.brandTone
    ));

    state.variants = result.variants || [];
    state.activeVariantIndex = 0;

    if (state.variants.length === 0) {
      showToast('AI 未能生成文案，请调整后重试', 'error');
      state.isGenerating = false;
      $('#step3-loading').classList.add('hidden');
      $('#step3-empty').classList.remove('hidden');
      return;
    }

    renderStep3();
    showToast(`已生成 ${state.variants.length} 个版本！每个句子都对应一个买家问题。`, 'success');
  } catch (error) {
    showToast('生成失败: ' + error.message, 'error', 5000);
    $('#step3-loading').classList.add('hidden');
    $('#step3-empty').classList.remove('hidden');
  } finally {
    state.isGenerating = false;
    persistState();
  }
}

function renderStep3() {
  $('#step3-loading').classList.add('hidden');
  if (state.variants.length === 0) {
    $('#step3-empty').classList.remove('hidden');
    return;
  }

  // Variant tabs
  const tabs = $('#variant-tabs');
  tabs.classList.remove('hidden');
  tabs.innerHTML = state.variants.map((v, i) =>
    `<button class="variant-tab ${i === state.activeVariantIndex ? 'variant-tab--active' : ''}" data-index="${i}">
      ${escapeHTML(v.variantName || '版本 ' + (i + 1))}
      <span style="font-size:0.75rem;opacity:0.7;display:block">${escapeHTML(v.angle || '')}</span>
    </button>`
  ).join('');

  tabs.querySelectorAll('.variant-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      state.activeVariantIndex = parseInt(tab.dataset.index);
      renderStep3(); persistState();
    });
  });

  renderVariantContent();
}

function renderVariantContent() {
  const v = state.variants[state.activeVariantIndex];
  if (!v) return;

  const content = $('#variant-content');
  content.classList.remove('hidden');

  // Module role annotations
  const moduleRoles = {
    title: { role: '说清"是什么 + 给谁用"，前80字符最关键', icon: '📌' },
    bullets: { role: '每条回答一个买家问题，量化卖点，冒号前缀 = 搜索词', icon: '📍' },
    description: { role: '场景化体验叙述，帮买家想象"有了之后的生活"', icon: '📝' },
    searchTerms: { role: '只收前端放不下的变体/同义/长尾词', icon: '🔑' }
  };

  content.innerHTML = `
    <div class="paradigm-reminder">
      <strong>新范式提醒：</strong> 一个词只出现一次，放在最对的位置。各模块各司其职，不重复、不堆砌。
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.title.icon} 标题 <span class="role-hint">${moduleRoles.title.role}</span></h3>
        <button class="copy-btn" data-copy="titleEN">复制</button>
      </div>
      <div class="char-count ${(v.titleEN || '').length > 200 ? 'char-count--over' : ''}">${(v.titleEN || '').length} / 200 字符</div>
      <div class="listing-field" contenteditable="true" data-field="titleEN" id="field-titleEN">${escapeHTML(v.titleEN || '')}</div>
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.title.icon} 标题 (中文)</h3>
        <button class="copy-btn" data-copy="titleZH">复制</button>
      </div>
      <div class="listing-field" contenteditable="true" data-field="titleZH" id="field-titleZH">${escapeHTML(v.titleZH || '')}</div>
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.bullets.icon} 五点描述 <span class="role-hint">${moduleRoles.bullets.role}</span></h3>
        <button class="copy-btn" data-copy="bulletsEN">全部复制</button>
      </div>
      ${(v.bulletsEN || []).map((b, i) => {
        const roleCheck = checkBulletRole(b, i);
        let flags = '';
        if (!roleCheck.hasColonFormat) flags += ' <span style="color:var(--color-warning);font-size:0.7rem" title="建议使用关键词前缀格式">[缺前缀]</span>';
        if (!roleCheck.hasNumber) flags += ' <span style="color:var(--color-warning);font-size:0.7rem" title="缺少数值">[缺数字]</span>';
        if (!roleCheck.hasOutcome) flags += ' <span style="color:var(--color-warning);font-size:0.7rem" title="缺少好处/结果表达">[缺结果]</span>';
        const qLabel = (v.buyerQuestionsAnswered || [])[i] || '';
        return `
        <div style="margin-bottom:8px">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:2px">
            <span style="font-size:0.8rem;color:var(--color-text-secondary)">
              要点 ${i + 1} (${b.length} 字符)${flags}
              ${qLabel ? `<br><span style="font-size:0.72rem;color:var(--color-primary)">回答: ${escapeHTML(qLabel)}</span>` : ''}
            </span>
            <button class="copy-btn btn-sm" data-copy="bulletEN-${i}">复制</button>
          </div>
          <div class="listing-field" contenteditable="true" data-field="bulletEN-${i}" id="field-bulletEN-${i}">${escapeHTML(b)}</div>
        </div>`;
      }).join('')}
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.bullets.icon} 五点描述 (中文)</h3>
        <button class="copy-btn" data-copy="bulletsZH">全部复制</button>
      </div>
      ${(v.bulletsZH || []).map((b, i) => `
        <div style="margin-bottom:8px">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:2px">
            <span style="font-size:0.8rem;color:var(--color-text-secondary)">要点 ${i + 1}</span>
            <button class="copy-btn btn-sm" data-copy="bulletZH-${i}">复制</button>
          </div>
          <div class="listing-field" contenteditable="true" data-field="bulletZH-${i}" id="field-bulletZH-${i}">${escapeHTML(b)}</div>
        </div>
      `).join('')}
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.description.icon} 长描述 <span class="role-hint">${moduleRoles.description.role}</span></h3>
        <button class="copy-btn" data-copy="descriptionEN">复制</button>
      </div>
      <div class="char-count ${(v.descriptionEN || '').length < 150 ? 'char-count--over' : ''}">${(v.descriptionEN || '').length} 字符 (最少150)</div>
      <div class="listing-field" contenteditable="true" data-field="descriptionEN" id="field-descriptionEN" style="min-height:100px">${escapeHTML(v.descriptionEN || '')}</div>
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.description.icon} 长描述 (中文)</h3>
        <button class="copy-btn" data-copy="descriptionZH">复制</button>
      </div>
      <div class="listing-field" contenteditable="true" data-field="descriptionZH" id="field-descriptionZH" style="min-height:100px">${escapeHTML(v.descriptionZH || '')}</div>
    </div>

    <div class="listing-section">
      <div class="listing-section-header">
        <h3>${moduleRoles.searchTerms.icon} 后台搜索词 <span class="role-hint">${moduleRoles.searchTerms.role}</span></h3>
        <button class="copy-btn" data-copy="searchTermsEN">复制</button>
      </div>
      <div class="listing-field" contenteditable="true" data-field="searchTermsEN" id="field-searchTermsEN">${escapeHTML((v.searchTermsEN || []).join(', '))}</div>
    </div>

    ${(v.claimsNeedingVerification || []).length > 0 ? `
    <div class="card" style="border-left:4px solid var(--color-warning);margin-top:16px">
      <h3>⚠️ 需要验证的声明</h3>
      <ul style="font-size:0.85rem;color:var(--color-warning)">${v.claimsNeedingVerification.map(c => `<li>${escapeHTML(c)}</li>`).join('')}</ul>
    </div>` : ''}
  `;

  // Wire copy buttons
  content.querySelectorAll('.copy-btn').forEach(btn => {
    btn.addEventListener('click', () => copyField(btn.dataset.copy));
  });

  // Wire editable fields
  content.querySelectorAll('[contenteditable="true"]').forEach(field => {
    field.addEventListener('blur', () => updateVariantField(field.dataset.field, field.textContent));
  });
}

function updateVariantField(fieldPath, value) {
  const v = state.variants[state.activeVariantIndex];
  if (!v) return;

  if (fieldPath.startsWith('bulletEN-')) {
    const idx = parseInt(fieldPath.replace('bulletEN-', ''));
    if (!v.bulletsEN) v.bulletsEN = [];
    v.bulletsEN[idx] = value;
  } else if (fieldPath.startsWith('bulletZH-')) {
    const idx = parseInt(fieldPath.replace('bulletZH-', ''));
    if (!v.bulletsZH) v.bulletsZH = [];
    v.bulletsZH[idx] = value;
  } else if (fieldPath in v) {
    v[fieldPath] = value;
  }
  persistState();
}

// --- Copy ---
function copyField(target) {
  const v = state.variants[state.activeVariantIndex];
  if (!v) return;

  let text = '';
  if (target === 'titleEN') text = v.titleEN || '';
  else if (target === 'titleZH') text = v.titleZH || '';
  else if (target === 'bulletsEN') text = (v.bulletsEN || []).join('\n');
  else if (target === 'bulletsZH') text = (v.bulletsZH || []).join('\n');
  else if (target.startsWith('bulletEN-')) text = (v.bulletsEN || [])[parseInt(target.replace('bulletEN-', ''))] || '';
  else if (target.startsWith('bulletZH-')) text = (v.bulletsZH || [])[parseInt(target.replace('bulletZH-', ''))] || '';
  else if (target === 'descriptionEN') text = v.descriptionEN || '';
  else if (target === 'descriptionZH') text = v.descriptionZH || '';
  else if (target === 'searchTermsEN') text = (v.searchTermsEN || []).join(', ');

  if (text) copyToClipboard(text);
}

async function copyToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast('已复制到剪贴板', 'success', 2000);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.left = '-9999px';
    document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); document.body.removeChild(ta);
    showToast('已复制到剪贴板', 'success', 2000);
  }
}

function copyAllEnglish() {
  if (!state.variants.length) return;
  const v = state.variants[state.activeVariantIndex];
  copyToClipboard([
    v.titleEN || '', '',
    (v.bulletsEN || []).join('\n'), '',
    v.descriptionEN || '', '',
    'Search Terms: ' + (v.searchTermsEN || []).join(', ')
  ].join('\n'));
}

function copyAllChinese() {
  if (!state.variants.length) return;
  const v = state.variants[state.activeVariantIndex];
  copyToClipboard([
    v.titleZH || '', '',
    (v.bulletsZH || []).join('\n'), '',
    v.descriptionZH || '', '',
    '搜索词: ' + (v.searchTermsZH || []).join('、')
  ].join('\n'));
}

// --- Conversation Edit ---
async function handleConversationEdit() {
  const input = $('#conversation-input');
  const btn = $('#btn-conversation-send');
  const message = input.value.trim();
  if (!message || state.variants.length === 0 || state.isEditing) return;

  state.isEditing = true;
  input.value = ''; input.disabled = true; btn.disabled = true;
  btn.textContent = '修改中...';
  state.conversationMessages.push({ role: 'user', content: message });
  renderConversationHistory();

  const v = state.variants[state.activeVariantIndex];
  const listingText = [
    '--- Title (EN) ---', v.titleEN || '',
    '--- Title (ZH) ---', v.titleZH || '',
    '--- Bullets (EN) ---', (v.bulletsEN || []).map((b, i) => `${i + 1}. ${b}`).join('\n'),
    '--- Bullets (ZH) ---', (v.bulletsZH || []).map((b, i) => `${i + 1}. ${b}`).join('\n'),
    '--- Description (EN) ---', v.descriptionEN || '',
    '--- Description (ZH) ---', v.descriptionZH || '',
    '--- Search Terms (EN) ---', (v.searchTermsEN || []).join(', ')
  ].join('\n');

  try {
    const result = await callWithRetry(conversationEditPrompt('listing', listingText, message, state.confirmedQuestions));
    state.conversationMessages.push({ role: 'ai', content: result.explanation || '已根据要求修改' });
    renderConversationHistory();

    let changed = false;
    if (result.titleEN && result.titleEN !== v.titleEN) { v.titleEN = result.titleEN; changed = true; }
    if (result.titleZH && result.titleZH !== v.titleZH) { v.titleZH = result.titleZH; changed = true; }
    if (result.bulletsEN && JSON.stringify(result.bulletsEN) !== JSON.stringify(v.bulletsEN)) { v.bulletsEN = result.bulletsEN; changed = true; }
    if (result.bulletsZH && JSON.stringify(result.bulletsZH) !== JSON.stringify(v.bulletsZH)) { v.bulletsZH = result.bulletsZH; changed = true; }
    if (result.descriptionEN && result.descriptionEN !== v.descriptionEN) { v.descriptionEN = result.descriptionEN; changed = true; }
    if (result.descriptionZH && result.descriptionZH !== v.descriptionZH) { v.descriptionZH = result.descriptionZH; changed = true; }
    if (result.searchTermsEN && JSON.stringify(result.searchTermsEN) !== JSON.stringify(v.searchTermsEN)) { v.searchTermsEN = result.searchTermsEN; changed = true; }

    if (changed) {
      renderStep3();
      showToast('文案已更新', 'success');
    } else {
      showToast('AI 未检测到明显修改，请尝试更具体的描述', 'warning');
    }
  } catch (error) {
    state.conversationMessages.push({ role: 'ai', content: '修改失败: ' + error.message });
    renderConversationHistory();
  } finally {
    state.isEditing = false;
    input.disabled = false; btn.disabled = false;
    btn.textContent = '发送'; input.focus();
  }
}

function renderConversationHistory() {
  const container = $('#conversation-history');
  container.innerHTML = state.conversationMessages.map(m => `
    <div class="convo-msg convo-msg--${m.role}"><strong>${m.role === 'user' ? '你' : 'AI'}:</strong> ${escapeHTML(m.content)}</div>
  `).join('');
  container.scrollTop = container.scrollHeight;
}

// --- Step 4: AI 安检 ---
async function runAISecurityCheck() {
  $('#step4-loading').classList.remove('hidden');
  $('#step4-empty').classList.add('hidden');

  if (state.variants.length === 0) {
    $('#step4-loading').classList.add('hidden');
    $('#step4-empty').classList.remove('hidden');
    return;
  }

  const v = state.variants[state.activeVariantIndex];
  const fullListing = [
    'TITLE: ' + (v.titleEN || ''),
    'BULLETS: ' + (v.bulletsEN || []).join(' | '),
    'DESCRIPTION: ' + (v.descriptionEN || ''),
    'SEARCH TERMS: ' + (v.searchTermsEN || []).join(', ')
  ].join('\n');

  const context = `Product: ${state.productName}\nCategory: ${state.category}\nBuyer Questions to Answer: ${state.confirmedQuestions.join('; ')}`;

  try {
    const result = await callWithRetry(aiSecurityCheckPrompt(fullListing, context));
    state.aiSecurityReport = result;
    renderStep4();
    showToast('AI 安检完成', 'success');
  } catch (error) {
    showToast('AI 安检失败: ' + error.message, 'error');
    $('#step4-loading').classList.add('hidden');
    $('#step4-empty').classList.remove('hidden');
  }
}

function renderStep4() {
  const report = state.aiSecurityReport;
  if (!report) return;

  $('#step4-loading').classList.add('hidden');

  const checks = report.checks || [];
  const ratingColors = {
    'CONFIDENT': 'var(--color-success)',
    'PARTIAL': 'var(--color-warning)',
    'CANNOT ANSWER': 'var(--color-error)'
  };

  let html = '';

  // Overall rating
  html += `<div class="card" style="text-align:center;border-left:4px solid ${report.overallAIRating === 'READY' ? 'var(--color-success)' : report.overallAIRating === 'NEEDS_WORK' ? 'var(--color-warning)' : 'var(--color-error)'}">
    <div style="font-size:1.2rem;font-weight:700;color:${report.overallAIRating === 'READY' ? 'var(--color-success)' : report.overallAIRating === 'NEEDS_WORK' ? 'var(--color-warning)' : 'var(--color-error')}">
      ${report.overallAIRating === 'READY' ? '✅ AI 已能准确理解和推荐该产品' : report.overallAIRating === 'NEEDS_WORK' ? '⚠️ 部分维度需要加强' : '❌ AI 存在明显理解障碍'}
    </div>
  </div>`;

  // 8 questions
  html += `<div class="card"><h3>8 项 AI 安检结果</h3>`;

  checks.forEach((check, i) => {
    const color = ratingColors[check.rating] || 'var(--color-text-secondary)';
    html += `
    <div style="margin-bottom:12px;padding:12px;background:var(--color-bg);border-radius:var(--radius-sm);border-left:3px solid ${color}">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <strong style="font-size:0.9rem">${i + 1}. ${escapeHTML(check.question)}</strong>
        <span style="font-weight:700;color:${color};font-size:0.85rem">${check.rating}</span>
      </div>
      <p style="font-size:0.82rem;color:var(--color-text-secondary);margin:4px 0">AI会回答: "${escapeHTML(check.whatAIWouldSay || '')}"</p>
      ${check.gap ? `<p style="font-size:0.8rem;color:var(--color-error)">缺口: ${escapeHTML(check.gap)}</p>` : ''}
    </div>`;
  });

  html += '</div>';

  // Critical fixes
  if (report.criticalFixes?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-error)">
      <h3>发布前必须修复</h3>
      <ol style="padding-left:18px;color:var(--color-error);font-size:0.85rem">
        ${report.criticalFixes.map(f => `<li style="margin-bottom:4px">${escapeHTML(f)}</li>`).join('')}
      </ol>
    </div>`;
  }

  // Suggested improvements
  if (report.suggestedImprovements?.length) {
    html += `<div class="card" style="border-left:4px solid var(--color-primary)">
      <h3>建议优化</h3>
      <ul style="padding-left:18px;font-size:0.85rem">
        ${report.suggestedImprovements.map(s => `<li style="margin-bottom:4px">${escapeHTML(s)}</li>`).join('')}
      </ul>
    </div>`;
  }

  $('#step4-content').innerHTML = $('#step4-content').innerHTML.replace(
    $('#step4-loading').outerHTML, ''
  ) + html;
  $('#step4-loading').classList.add('hidden');
}

// --- Step 5: Quality Checks & Final Output ---
function runAllQualityChecks() {
  if (state.variants.length === 0) return;

  state.qualityReports = state.variants.map(v => {
    const title = v.titleEN || '';
    const bullets = v.bulletsEN || [];
    const description = v.descriptionEN || '';
    const searchTerms = v.searchTermsEN || [];
    const allText = [title, ...bullets, description].join(' ');

    return {
      title: validateTitle(title),
      bullets: bullets.map((b, i) => validateBullet(b, i)),
      description: validateDescription(description),
      searchTerms: validateSearchTerms(searchTerms, title, bullets),
      keywordPlacement: analyzeKeywordPlacement(state.coreKeywords, [], title, bullets, description, searchTerms),
      repetition: { repeated: [], hasRepetition: false },
      compliance: detectComplianceViolations(allText),
      qualityWarnings: assessQuality(title, bullets, description),
      sectionCoverage: checkSectionCoverage(bullets),
      aiReadiness: calculateAIReadinessScore(title, bullets, description, searchTerms),
      // New: cross-module check
      crossModule: checkCrossModuleRepetition(title, bullets, description, searchTerms),
      aiExtract: quickAIExtractabilityCheck(title, bullets, description),
    };
  });
}

function renderStep5() {
  if (state.qualityReports.length === 0) {
    $('#step5-empty').classList.remove('hidden');
    return;
  }

  const report = state.qualityReports[state.activeVariantIndex];
  if (!report) return;

  $('#step5-empty').classList.add('hidden');

  // AI Readiness Score
  const ar = report.aiReadiness;
  if (ar) {
    const scoreClass = ar.percentage >= 85 ? 'score-circle--green' : (ar.percentage >= 65 ? 'score-circle--yellow' : 'score-circle--red');
    $('#quality-score').classList.remove('hidden');
    $('#quality-score').innerHTML = `
      <div class="score-circle ${scoreClass}">${ar.percentage}</div>
      <div class="score-label">AI 可读性评分：${ar.grade}</div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin-top:12px;font-size:0.8rem">
        ${Object.values(ar.dimensions).map(d =>
          `<div style="text-align:center;padding:8px;background:var(--color-bg);border-radius:var(--radius-sm)">
            <div style="font-weight:600">${d.label}</div>
            <div style="font-size:1.1rem;font-weight:700;color:${d.score >= d.maxScore * 0.7 ? 'var(--color-success)' : d.score >= d.maxScore * 0.4 ? 'var(--color-warning)' : 'var(--color-error)'}">${d.score}/${d.maxScore}</div>
          </div>`
        ).join('')}
      </div>
    `;
  }

  // Cross-module repetition check
  const cm = report.crossModule;
  if (cm) {
    const cmCard = $('#cross-module-card');
    cmCard.classList.remove('hidden');
    const viols = cm.violations || [];
    if (viols.length === 0) {
      $('#cross-module-results').innerHTML = '<p style="color:var(--color-success)">✅ 无跨模块重复，各模块各司其职</p>';
    } else {
      $('#cross-module-results').innerHTML = `
        <p style="margin-bottom:8px;font-size:0.85rem;color:var(--color-text-secondary)">
          新范式要求：一个词只放在最对的位置，不跨模块重复。发现 ${viols.length} 个问题：
        </p>
        <ul class="flag-list">
          ${viols.map(v => `<li class="flag-item ${v.severity === 'error' ? 'flag-item--error' : 'flag-item--warning'}">
            <span class="flag-icon">${v.severity === 'error' ? '❌' : '⚠️'}</span>
            <span><strong>"${escapeHTML(v.word)}"</strong> 同时出现在 ${v.modules.join(' + ')} → ${escapeHTML(v.fix)}</span>
          </li>`).join('')}
        </ul>
      `;
    }

    // Stuffing instances
    const stuffing = cm.stuffingInstances || [];
    if (stuffing.length > 0) {
      $('#cross-module-results').innerHTML += `
        <div style="margin-top:8px;padding:8px;background:var(--color-error-light);border-radius:var(--radius-sm);font-size:0.82rem">
          ⚠️ 检测到关键词堆砌（逗号分隔列表）: ${stuffing.map(s => `${s.location}: "${s.text}"`).join('；')}。新范式要求自然语句。
        </div>
      `;
    }
  }

  // AI Extractability
  const ae = report.aiExtract;
  if (ae) {
    const aeCard = $('#ai-extract-card');
    aeCard.classList.remove('hidden');
    $('#ai-extract-results').innerHTML = `
      <div class="coverage-grid">
        <div class="coverage-item ${ae.who.found ? 'coverage-item--covered' : 'coverage-item--missing'}">${ae.who.found ? '✅' : '❌'} 目标用户 (Who)</div>
        <div class="coverage-item ${ae.where.found ? 'coverage-item--covered' : 'coverage-item--missing'}">${ae.where.found ? '✅' : '❌'} 使用场景 (Where)</div>
        <div class="coverage-item ${ae.numbers.found ? 'coverage-item--covered' : 'coverage-item--missing'}">${ae.numbers.found ? '✅' : '❌'} 量化数据 (Numbers) <span style="font-size:0.75rem">(${ae.numbers.count}处)</span></div>
        <div class="coverage-item ${ae.differentiation.found ? 'coverage-item--covered' : 'coverage-item--missing'}">${ae.differentiation.found ? '✅' : '❌'} 差异化 (Differentiation)</div>
      </div>
      ${ae.missingDimensions.length > 0 ? `<p style="margin-top:8px;color:var(--color-error);font-size:0.82rem">缺失: ${ae.missingDimensions.join('、')} — AI购物助手需要这些信息来做推荐</p>` : ''}
    `;
  }

  // Compliance
  const comp = report.compliance;
  const compCard = $('#compliance-card');
  compCard.classList.remove('hidden');
  const allFlags = [
    ...(comp.violations || []).map(v => ({ ...v, severity: 'error' })),
    ...(comp.warnings || []).map(w => ({ ...w, severity: 'warning' }))
  ];
  if (allFlags.length === 0) {
    $('#compliance-results').innerHTML = '<p style="color:var(--color-success)">✅ 未检测到合规问题</p>';
  } else {
    $('#compliance-results').innerHTML = '<ul class="flag-list">' + allFlags.map(f =>
      `<li class="flag-item flag-item--${f.severity === 'error' ? 'error' : 'warning'}">
        <span class="flag-icon">${f.severity === 'error' ? '🚫' : '⚠️'}</span>
        <span>${escapeHTML(f.msg)}</span>
      </li>`
    ).join('') + '</ul>';
  }

  // Quality warnings
  const qw = report.qualityWarnings || [];
  const qwCard = $('#quality-warnings-card');
  qwCard.classList.remove('hidden');
  if (qw.length === 0) {
    $('#quality-warnings-list').innerHTML = '<p style="color:var(--color-success)">✅ 未检测到质量问题</p>';
  } else {
    $('#quality-warnings-list').innerHTML = '<ul class="flag-list">' + qw.map(w =>
      `<li class="flag-item flag-item--warning"><span class="flag-icon">💡</span><span>${escapeHTML(w.msg)}</span></li>`
    ).join('') + '</ul>';
  }

  // Section coverage
  const sc = report.sectionCoverage;
  const scCard = $('#section-coverage-card');
  scCard.classList.remove('hidden');
  let scHTML = '<div class="coverage-grid">';
  if (sc.coverage) {
    for (const [, val] of Object.entries(sc.coverage)) {
      scHTML += `<div class="coverage-item ${val.covered ? 'coverage-item--covered' : 'coverage-item--missing'}">${val.covered ? '✅' : '❌'} ${escapeHTML(val.label)}</div>`;
    }
  }
  scHTML += '</div>';
  if (sc.missing && sc.missing.length > 0) {
    scHTML += `<p style="margin-top:8px;font-size:0.82rem;color:var(--color-error)">缺少覆盖: ${escapeHTML(sc.missing.join('、'))}</p>`;
  }
  $('#section-coverage-grid').innerHTML = scHTML;
}

// --- Export CSV ---
function exportToCSV() {
  if (state.variants.length === 0) { showToast('没有可导出的文案', 'warning'); return; }

  const rows = [['Version', 'Type', 'Language', 'Content']];
  state.variants.forEach((v, vi) => {
    const vName = v.variantName || `Variant ${vi + 1}`;
    rows.push([vName, 'Title', 'EN', v.titleEN || '']);
    rows.push([vName, 'Title', 'ZH', v.titleZH || '']);
    (v.bulletsEN || []).forEach((b, i) => rows.push([vName, `Bullet ${i + 1}`, 'EN', b]));
    (v.bulletsZH || []).forEach((b, i) => rows.push([vName, `Bullet ${i + 1}`, 'ZH', b]));
    rows.push([vName, 'Description', 'EN', v.descriptionEN || '']);
    rows.push([vName, 'Description', 'ZH', v.descriptionZH || '']);
    rows.push([vName, 'Search Terms', 'EN', (v.searchTermsEN || []).join(', ')]);
  });

  const csvContent = rows.map(row =>
    row.map(cell => {
      const str = String(cell || '');
      if (str.includes(',') || str.includes('"') || str.includes('\n')) return '"' + str.replace(/"/g, '""') + '"';
      return str;
    }).join(',')
  ).join('\n');

  const filename = `${state.productName.replace(/[^a-zA-Z0-9一-龥]/g, '_')}_listing_${new Date().toISOString().slice(0, 10)}.csv`;
  downloadCSV(csvContent, filename);
  showToast('CSV 已下载', 'success');
}

// --- Save to History ---
function saveCurrentToHistory() {
  if (state.variants.length === 0) { showToast('没有可保存的文案', 'warning'); return; }

  const entry = {
    id: 'hist_' + Date.now(),
    timestamp: new Date().toISOString(),
    productName: state.productName,
    category: state.category,
    mode: state.mode,
    coreKeywords: state.coreKeywords,
    buyerQuestions: state.confirmedQuestions,
    variants: state.variants,
    qualityReports: state.qualityReports,
    aiSecurityReport: state.aiSecurityReport,
    activeVariantIndex: state.activeVariantIndex
  };

  if (saveToHistory(entry)) {
    showToast('已保存到历史记录', 'success');
  } else {
    showToast('保存失败，存储可能已满', 'error');
  }
}

// --- History Modal ---
function renderHistoryModal(filter = '') {
  let history = getHistory();
  if (filter) {
    const q = filter.toLowerCase();
    history = history.filter(h => h.productName && h.productName.toLowerCase().includes(q));
  }

  const tbody = $('#history-table-body');
  const empty = $('#history-empty');

  if (history.length === 0) {
    tbody.innerHTML = ''; empty.classList.remove('hidden'); return;
  }

  empty.classList.add('hidden');
  tbody.innerHTML = history.map(h => {
    const preview = (h.variants && h.variants[0] && h.variants[0].titleEN)
      ? h.variants[0].titleEN.substring(0, 50) + '...'
      : 'N/A';
    return `<tr>
      <td>${escapeHTML((h.savedAt || h.timestamp || '').substring(0, 10))}</td>
      <td>${escapeHTML(h.productName || '')}</td>
      <td>${escapeHTML(h.mode === 'optimize' ? '优化' : '新链接')}</td>
      <td>${(h.variants || []).length}</td>
      <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escapeHTML(preview)}</td>
      <td><div class="history-actions">
        <button class="btn btn-ghost btn-sm restore-history" data-id="${h.id}">恢复</button>
        <button class="btn btn-ghost btn-sm delete-history" data-id="${h.id}" style="color:var(--color-error)">删除</button>
      </div></td>
    </tr>`;
  }).join('');

  tbody.querySelectorAll('.restore-history').forEach(btn => {
    btn.addEventListener('click', () => restoreFromHistory(btn.dataset.id));
  });
  tbody.querySelectorAll('.delete-history').forEach(btn => {
    btn.addEventListener('click', () => {
      if (confirm('确定删除该记录？')) {
        deleteHistory(btn.dataset.id);
        renderHistoryModal($('#history-search').value);
      }
    });
  });
}

function restoreFromHistory(id) {
  const entry = getHistoryById(id);
  if (!entry) return;

  state.productName = entry.productName || '';
  state.category = entry.category || 'Hardware & Tools';
  state.mode = entry.mode || 'new';
  state.coreKeywords = entry.coreKeywords || [];
  state.variants = entry.variants || [];
  state.activeVariantIndex = entry.activeVariantIndex || 0;
  state.qualityReports = entry.qualityReports || [];
  state.aiSecurityReport = entry.aiSecurityReport || null;
  state.confirmedQuestions = entry.buyerQuestions || [];
  state.gapAnalysis = null;
  state.existingAudit = null;

  $('#product-name').value = state.productName;
  $('#category').value = state.category;
  switchMode(state.mode);

  closeModal('history');
  goToStep(3);
  renderStep3();
  showToast('已恢复历史记录，可直接编辑或生成', 'success');
}

// --- API Key Modal ---
async function handleTestApiKey() {
  const key = $('#api-key-input').value.trim();
  if (!key) { showToast('请输入 API Key', 'warning'); return; }

  const statusEl = $('#api-key-status');
  statusEl.textContent = '正在测试连接...';
  statusEl.className = 'api-key-status';

  const result = await testApiKey(key);
  if (result.valid) {
    statusEl.textContent = '✅ 连接成功！API Key 有效';
    statusEl.className = 'api-key-status api-key-status--valid';
  } else {
    statusEl.textContent = '❌ ' + (result.error || '连接失败');
    statusEl.className = 'api-key-status api-key-status--invalid';
  }
}

function handleSaveApiKey() {
  const key = $('#api-key-input').value.trim();
  if (!key) { showToast('请输入 API Key', 'warning'); return; }
  saveApiKey(key);
  closeModal('api-key');
  showToast('API Key 已保存', 'success');
}

async function handleSetPassword() {
  const pw = $('#password-set-input').value.trim();
  if (!pw) { showToast('请输入密码', 'warning'); return; }
  if (pw.length < 4) { showToast('密码至少4位', 'warning'); return; }
  const hash = await savePasswordToStorage(pw);
  $('#password-hash-display').innerHTML = `密码已设置 ✓<br><span style="font-size:0.75rem">如需硬编码，将 app.js 中的 <code>HARDCODED_PASSWORD_HASH</code> 设为: <code style="word-break:break-all;user-select:all">${hash}</code></span>`;
  $('#password-set-input').value = '';
  showToast('访问密码已设置', 'success');
}

async function handleClearPassword() {
  clearPasswordFromStorage();
  $('#password-hash-display').textContent = '未设置密码';
  $('#password-set-input').value = '';
  showToast('密码已移除', 'success');
}

// --- Modals ---
function openModal(type) {
  if (type === 'api-key') {
    $('#modal-api-key').classList.remove('hidden');
    const existingKey = getApiKey();
    if (existingKey) $('#api-key-input').value = existingKey;
    $('#api-key-status').textContent = '';
    $('#api-key-status').className = 'api-key-status';
    updatePasswordStatus();
  } else if (type === 'history') {
    $('#modal-history').classList.remove('hidden');
    $('#history-search').value = '';
    renderHistoryModal();
  }
}

async function updatePasswordStatus() {
  const hash = await getEffectivePasswordHash();
  const display = $('#password-hash-display');
  if (display) display.textContent = hash ? '当前已设置密码 ✓' : '未设置密码';
}

function closeModal(type) {
  if (type === 'api-key') $('#modal-api-key').classList.add('hidden');
  else if (type === 'history') $('#modal-history').classList.add('hidden');
}

// --- Collapsibles ---
function setupCollapsibles() {
  $$('.collapsible-toggle').forEach(btn => {
    btn.addEventListener('click', () => {
      const body = btn.nextElementSibling;
      const icon = btn.querySelector('.toggle-icon');
      body.classList.toggle('hidden');
      if (icon) icon.classList.toggle('open');
    });
  });
}

// --- Escape HTML ---
function escapeHTML(str) {
  if (!str) return '';
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// --- Password Lock ---
async function checkPasswordLock() {
  const hash = await getEffectivePasswordHash();
  const overlay = $('#password-lock-overlay');
  const form = $('#password-form');
  const input = $('#password-input');
  const error = $('#password-error');

  if (!hash) { if (overlay) overlay.classList.add('hidden'); return; }

  if (overlay) overlay.classList.remove('hidden');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const pw = input.value.trim();
    if (!pw) return;
    const valid = await checkPassword(pw);
    if (valid) { overlay.classList.add('hidden'); }
    else { error.classList.remove('hidden'); input.value = ''; input.focus(); }
  });
}

// --- Keyboard Shortcuts ---
function setupKeyboardShortcuts() {
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (!$('#modal-api-key').classList.contains('hidden')) closeModal('api-key');
      if (!$('#modal-history').classList.contains('hidden')) closeModal('history');
    }
  });
}

// --- Initialization ---
async function init() {
  await checkPasswordLock();

  // Setup mode toggle
  $('#mode-new').addEventListener('click', () => switchMode('new'));
  $('#mode-optimize').addEventListener('click', () => switchMode('optimize'));

  // Setup tag inputs
  setupTagInput('#keywords-tag-input', '#keywords-tag-list', '#keywords-input', 3, state.coreKeywords);
  setupTagInput('#asin-tag-input', '#asin-tag-list', '#asin-input', 20, state.competitorASINs);

  // Setup KV repeaters
  setupKVRepeater('#specs-repeater', '#btn-add-spec', state.specs, ['key', 'value', 'unit']);
  setupKVRepeater('#sizes-repeater', '#btn-add-size', state.sizes, ['name', 'dimensions']);
  setupKVRepeater('#colors-repeater', '#btn-add-color', state.colors, ['name', 'hex']);

  setupCollapsibles();
  setupKeyboardShortcuts();

  // Form field bindings
  const productNameEl = $('#product-name');
  productNameEl.addEventListener('input', () => { state.productName = productNameEl.value; persistState(); });
  const categoryEl = $('#category');
  categoryEl.addEventListener('input', () => { state.category = categoryEl.value; persistState(); });
  const brandToneEl = $('#brand-tone');
  brandToneEl.addEventListener('change', () => { state.brandTone = brandToneEl.value; persistState(); });
  const buyerQuestionsEl = $('#buyer-questions');
  buyerQuestionsEl.addEventListener('input', () => { state.buyerQuestions = buyerQuestionsEl.value; persistState(); });

  const materialsEl = $('#materials');
  materialsEl.value = state.materials;
  materialsEl.addEventListener('input', () => { state.materials = materialsEl.value; persistState(); });

  const advantagesEl = $('#advantages');
  advantagesEl.value = state.advantages;
  advantagesEl.addEventListener('input', () => { state.advantages = advantagesEl.value; persistState(); });

  const existingListingEl = $('#existing-listing-text');
  if (existingListingEl) {
    existingListingEl.addEventListener('input', () => { state.existingListingText = existingListingEl.value; persistState(); });
  }

  // Step 1 → 2
  $('#btn-step1-next').addEventListener('click', handleStep1Submit);

  // Step 2 navigation
  $('#btn-step2-back').addEventListener('click', () => goToStep(1));
  $('#btn-step2-next').addEventListener('click', () => goToStep(3));
  $('#btn-step2-rerun-btn').addEventListener('click', () => {
    if (state.mode === 'new') runCompetitorReverseAnalysis();
    else runExistingListingAudit();
  });

  // Step 3 navigation
  $('#btn-step3-back').addEventListener('click', () => goToStep(2));
  $('#btn-step3-next').addEventListener('click', () => goToStep(4));
  $('#btn-step3-regenerate').addEventListener('click', () => {
    state.conversationMessages = [];
    $('#conversation-history').innerHTML = '';
    generateListings();
  });
  $('#btn-conversation-send').addEventListener('click', handleConversationEdit);
  $('#conversation-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') handleConversationEdit();
  });

  // Step 4 navigation
  $('#btn-step4-back').addEventListener('click', () => goToStep(3));
  $('#btn-step4-next').addEventListener('click', () => goToStep(5));
  $('#btn-step4-recheck').addEventListener('click', async () => {
    await runAISecurityCheck();
    $('#step4-container').scrollIntoView({ behavior: 'smooth' });
  });

  // Step 5 navigation and actions
  $('#btn-step5-back').addEventListener('click', () => goToStep(4));
  $('#btn-step5-recheck').addEventListener('click', () => {
    runAllQualityChecks();
    renderStep5();
    $('#step5-container').scrollIntoView({ behavior: 'smooth' });
    showToast('质量检测已刷新', 'success');
  });
  $('#btn-copy-all-en').addEventListener('click', copyAllEnglish);
  $('#btn-copy-all-zh').addEventListener('click', copyAllChinese);
  $('#btn-export-csv').addEventListener('click', exportToCSV);
  $('#btn-save-history').addEventListener('click', saveCurrentToHistory);

  // API Key modal
  $('#btn-api-key').addEventListener('click', () => openModal('api-key'));
  $('#btn-close-api-modal').addEventListener('click', () => closeModal('api-key'));
  $('#btn-test-api').addEventListener('click', handleTestApiKey);
  $('#btn-save-api').addEventListener('click', handleSaveApiKey);
  $('#btn-toggle-key-vis').addEventListener('click', () => {
    const inp = $('#api-key-input');
    inp.type = inp.type === 'password' ? 'text' : 'password';
  });
  $('#btn-set-password').addEventListener('click', handleSetPassword);
  $('#btn-clear-password').addEventListener('click', handleClearPassword);

  // History modal
  $('#btn-history').addEventListener('click', () => openModal('history'));
  $('#btn-close-history-modal').addEventListener('click', () => closeModal('history'));
  $('#history-search').addEventListener('input', (e) => renderHistoryModal(e.target.value));

  // Click outside modal
  document.querySelectorAll('.modal-overlay').forEach(overlay => {
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        if (overlay.id === 'modal-api-key') closeModal('api-key');
        if (overlay.id === 'modal-history') closeModal('history');
      }
    });
  });

  // Restore state
  const saved = loadState();
  if (saved && saved.productName) {
    restoreSavedState(saved);
  }

  updateStepIndicator();
}

function restoreSavedState(saved) {
  Object.keys(saved).forEach(key => {
    if (key in state && key !== '_lastSaved') state[key] = saved[key];
  });

  if (state.productName) $('#product-name').value = state.productName;
  if (state.category) $('#category').value = state.category;
  if (state.brandTone) $('#brand-tone').value = state.brandTone;
  if (state.buyerQuestions) $('#buyer-questions').value = state.buyerQuestions;
  if (state.materials) $('#materials').value = state.materials;
  if (state.advantages) $('#advantages').value = state.advantages;
  if (state.mode) switchMode(state.mode);
  if (state.mode === 'optimize' && state.existingListingText) {
    const el = $('#existing-listing-text');
    if (el) el.value = state.existingListingText;
  }

  const targetStep = Math.min(state.currentStep, 5);
  goToStep(targetStep);

  if (targetStep >= 2) {
    if (state.gapAnalysis) renderStep2GapAnalysis();
    else if (state.existingAudit) renderStep2ExistingAudit();
  }
  if (targetStep >= 3 && state.variants.length > 0) renderStep3();
  if (targetStep >= 4 && state.aiSecurityReport) renderStep4();
  if (targetStep >= 5 && state.qualityReports.length > 0) renderStep5();
}

// --- Boot ---
document.addEventListener('DOMContentLoaded', init);
