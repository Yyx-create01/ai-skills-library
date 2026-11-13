/**
 * A+ CSS Noise Regression Test
 *
 * Validates that extractAPlusText() correctly filters CSS contamination.
 *
 * Run in browser console on any Amazon product page with A+ content:
 *   1. Open amazon.com/dp/B000TEST01 (or any product with A+)
 *   2. F12 → Console
 *   3. Paste this entire file
 *   4. Check output for FAIL markers
 *
 * Or: run as automated test with the test fixtures below.
 */

// ═══════════════════════════════════════════════════════════════
// Test Fixture: Simulated dirty A+ HTML
// ═══════════════════════════════════════════════════════════════

const DIRTY_APLUS_HTML = `
<div id="aplus_feature_div">
  <style>
    .aplus-v2 .a-section { display: block; font-size: 14px; }
    .aplus-module-wrapper { margin: 0; padding: 0; }
    .aplus-h1 { font-size: 24px; color: #333; }
    @media (max-width: 768px) { .aplus-v2 { width: 100% !important; } }
    .aplus-v2 .container-with-background-image {
      width: 100%; height: 100%;
      background-repeat: no-repeat; background-size: cover;
    }
  </style>

  <div class="aplus-module-wrapper">
    <h3>Premium Quality Connectors</h3>
    <p>Our spade connectors are built with tinned copper for maximum conductivity and corrosion resistance.</p>
  </div>

  <div class="aplus-module-wrapper" style="display:none">
    <p>This should not appear in output.</p>
  </div>

  <div class="aplus-module-wrapper">
    <h3>Specifications</h3>
    <ul>
      <li>AWG 22-10 compatibility</li>
      <li>UL Listed — independently tested</li>
      <li>Heat-resistant nylon insulation</li>
      <li>120, 220, 420, 650, 1000 piece kits available</li>
    </ul>
  </div>

  <script>console.log('this should not appear');</script>

  <div class="aplus-module-wrapper">
    <p style="color: #333; font-size: 14px;">Engineered for automotive and marine applications.</p>
    <svg><rect width="10" height="10"/></svg>
  </div>
</div>
`;

// ═══════════════════════════════════════════════════════════════
// CSS Noise Patterns (must be filtered)
// ═══════════════════════════════════════════════════════════════

const MUST_NOT_APPEAR = [
  // CSS properties
  'display:',
  'font-size:',
  'font-weight:',
  'font-family:',
  'margin:',
  'padding:',
  'color:',
  'background:',
  'border:',
  'width:',
  'height:',
  'position:',
  'top:',
  'left:',
  'right:',
  'bottom:',
  'z-index:',
  'overflow:',
  'opacity:',
  'transform:',
  'transition:',
  'animation:',
  'box-shadow:',
  'text-align:',
  'line-height:',
  'letter-spacing:',
  'white-space:',
  'flex:',
  'grid:',
  'gap:',
  // CSS at-rules
  '@media',
  '@import',
  '@keyframes',
  '@supports',
  '@font-face',
  '@charset',
  // CSS class/selector fragments
  '.aplus-v2',
  '.aplus-module-wrapper',
  '.a-section',
  '.aplus-h1',
  '.aplus-h2',
  '.aplus-h3',
  '.container-with-background-image',
  // CSS tokens
  'px;',
  '!important',
  '{',
  '}',
];

const MUST_APPEAR = [
  'Premium Quality Connectors',
  'tinned copper',
  'AWG 22-10',
  'UL Listed',
  'Heat-resistant nylon',
  '120, 220, 420, 650, 1000',
  'automotive and marine',
];

// ═══════════════════════════════════════════════════════════════
// Test Runner
// ═══════════════════════════════════════════════════════════════

function runAPlusNoiseTest() {
  const results = [];
  let passed = 0;
  let failed = 0;

  console.log('══════════════════════════════════════');
  console.log('  A+ CSS Noise Regression Test');
  console.log('══════════════════════════════════════\n');

  // ── Setup: inject test HTML ──
  const testContainer = document.createElement('div');
  testContainer.innerHTML = DIRTY_APLUS_HTML;
  testContainer.id = 'aplus_feature_div';
  document.body.appendChild(testContainer);

  try {
    // ── Run extraction ──
    const rawText = extractAPlusText();

    // ── Test 1: CSS patterns must NOT appear ──
    console.log('── Test 1: CSS noise absent ──');
    for (const pattern of MUST_NOT_APPEAR) {
      const found = rawText.includes(pattern);
      const status = found ? 'FAIL' : 'PASS';
      if (found) {
        failed++;
        console.log(`  ${status}: "${pattern}" found in output`);
      } else {
        passed++;
      }
    }
    console.log(`  → ${passed} patterns checked, ${failed} failures\n`);

    // ── Test 2: Real content MUST appear ──
    console.log('── Test 2: Real content preserved ──');
    let contentPassed = 0;
    let contentFailed = 0;
    for (const phrase of MUST_APPEAR) {
      const found = rawText.includes(phrase);
      if (found) {
        contentPassed++;
        console.log(`  PASS: "${phrase}"`);
      } else {
        contentFailed++;
        console.log(`  FAIL: "${phrase}" MISSING`);
      }
    }
    passed += contentPassed;
    failed += contentFailed;
    console.log(`  → ${contentPassed}/${MUST_APPEAR.length} content items found\n`);

    // ── Test 3: Metadata fields ──
    console.log('── Test 3: Extraction metadata ──');
    const noiseRemoved = rawText._noiseRemoved || 0;
    const status = rawText._extractionStatus || 'unknown';
    const rawBlocks = rawText._rawBlockCount || 0;
    const cleanBlocks = rawText._cleanBlockCount || 0;

    console.log(`  extraction_status: ${status}`);
    console.log(`  noise_removed_count: ${noiseRemoved}`);
    console.log(`  raw_block_count: ${rawBlocks}`);
    console.log(`  clean_block_count: ${cleanBlocks}`);

    if (status === 'success') { passed++; } else { failed++; console.log('  FAIL: status should be "success"'); }
    if (noiseRemoved > 0) { passed++; } else { failed++; console.log('  FAIL: noise_removed_count should be >0'); }
    if (cleanBlocks >= 3) { passed++; } else { failed++; console.log('  FAIL: clean_block_count should be >=3'); }
    console.log();

    // ── Test 4: Empty/module extraction path ──
    console.log('── Test 4: Blocks are meaningful ──');
    const blocks = rawText.split('\n\n').filter(b => b.length > 5);
    console.log(`  Block count: ${blocks.length}`);
    for (let i = 0; i < Math.min(blocks.length, 8); i++) {
      console.log(`  [${i + 1}] ${blocks[i].substring(0, 100)}`);
    }
    const anyTooShort = blocks.some(b => b.length < 6);
    if (!anyTooShort) { passed++; } else { failed++; console.log('  FAIL: Some blocks are too short'); }
    console.log();

  } catch (err) {
    console.error('TEST ERROR:', err.message);
    failed += 10;
  } finally {
    // ── Cleanup ──
    document.body.removeChild(testContainer);
  }

  // ── Summary ──
  console.log('══════════════════════════════════════');
  console.log(`  Results: ${passed} PASSED, ${failed} FAILED`);
  console.log(`  Total:   ${passed + failed} assertions`);
  if (failed === 0) {
    console.log('  Status:  ✅ ALL PASSED');
  } else {
    console.log(`  Status:  ❌ ${failed} FAILURES`);
  }
  console.log('══════════════════════════════════════\n');

  return { passed, failed, total: passed + failed };
}

// ── Auto-run if in browser context ──
if (typeof window !== 'undefined' && typeof document !== 'undefined') {
  // Defer to let the page settle
  setTimeout(() => {
    const result = runAPlusNoiseTest();
    window.__APLUS_NOISE_TEST_RESULT = result;
    console.log('Test result stored at: window.__APLUS_NOISE_TEST_RESULT');
  }, 100);
}

// ── Export for Node.js test runner ──
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    runAPlusNoiseTest,
    MUST_NOT_APPEAR,
    MUST_APPEAR,
    DIRTY_APLUS_HTML,
  };
}
