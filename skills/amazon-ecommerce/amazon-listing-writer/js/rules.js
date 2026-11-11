/* ============================================================
   rules.js - AI Semantic Understanding Validation
   Paradigm: AI readability > keyword density
   ============================================================ */

// --- Constants ---
const TITLE_MAX_CHARS = 200;
const TITLE_IDEAL_MIN = 80;
const TITLE_IDEAL_MAX = 150;
const BULLET_MIN_CHARS = 10;
const BULLET_MAX_CHARS = 255;
const DESCRIPTION_MIN_CHARS = 150;

// Forbidden characters in titles
const FORBIDDEN_TITLE_CHARS = /[!$?_^{}¬¦]/g;

// Promotional / subjective words (still prohibited by Amazon)
const FORBIDDEN_PROMO_PATTERNS = [
  /\bfree shipping\b/i, /\b100%\s*(satisfaction|guarantee|quality|money)/i,
  /\bbest seller\b/i, /\bhot item\b/i, /\b#1\b/, /\bno\.?1\b/i,
  /\btop rated\b/i, /\bexclusive\b/i, /\blimited time\b/i,
  /\bon sale\b/i, /\bsale price\b/i, /\bbuy now\b/i,
  /\bcheapest\b/i, /\bamazing\b/i, /\bincredible\b/i,
  /\bguaranteed\b/i, /\bpromise\b/i, /\bleading\b/i,
  /\bpremium quality\b/i, /\b50%\s*off\b/i, /\bdiscount\b/i,
  /\bclearance\b/i, /\bbargain\b/i, /\bwonderful\b/i, /\bfantastic\b/i
];

// Stop words for analysis
const STOP_WORDS = new Set([
  'the', 'and', 'for', 'with', 'that', 'this', 'from', 'your',
  'each', 'are', 'was', 'were', 'been', 'its', 'our', 'all',
  'has', 'had', 'not', 'but', 'you', 'can', 'will', 'just',
  'a', 'an', 'in', 'on', 'at', 'to', 'of', 'by', 'or', 'it',
  'is', 'be', 'as', 'no', 'we', 'so', 'if', 'up', 'out', 'then'
]);

// Compliance: blocked terms
const COMPLIANCE_BLOCKED = [
  { pattern: /\bunsafe\b/i, msg: '"unsafe" is strictly prohibited on Amazon' },
  { pattern: /\bno chemicals\b/i, msg: '"no chemicals" claim is not allowed without certification' },
  { pattern: /\bchemical-free\b/i, msg: '"chemical-free" is a prohibited claim on Amazon' },
  { pattern: /\bnon-toxic guarantee\b/i, msg: '"non-toxic guarantee" requires lab test proof' },
  { pattern: /\b100% safe\b/i, msg: '"100% safe" is a prohibited absolute claim' },
  { pattern: /\bnever rust\b/i, msg: '"never rust" cannot be guaranteed; use "rust-resistant" instead' },
  { pattern: /\bunbreakable\b/i, msg: '"unbreakable" is a prohibited absolute claim' },
  { pattern: /\bpermanent\b/i, msg: '"permanent" should be avoided; use "long-lasting" instead' },
  { pattern: /\bAmazon\b(?=\s*(choice|pick|recommend|best))/i, msg: 'Cannot imply Amazon endorsement' },
];

// Compliance: warning terms
const COMPLIANCE_WARN = [
  { pattern: /\bstainless steel\b/i, check: /\b\d{3}\s*stainless/i, msg: '"stainless steel" should specify grade (e.g., "304 stainless steel")' },
  { pattern: /\brust-proof\b/i, check: null, msg: '"rust-proof" should be "rust-resistant" unless verified by lab test' },
  { pattern: /\blead\b/i, check: null, msg: 'Materials mentioning lead may require Prop 65 warning for California' },
  { pattern: /\bbrass\b/i, check: null, msg: 'Brass materials may require Prop 65 warning for California' },
  { pattern: /\bwaterproof\b/i, check: null, msg: '"waterproof" should specify IP rating or be changed to "water-resistant"' },
];

// --- NEW: Module Role Heuristics ---
// Quick client-side checks before AI deep analysis

// Check if title follows "what + who in first 80 chars" rule
function checkTitleRole(title) {
  const issues = [];
  if (!title || !title.trim()) return { valid: false, issues: ['标题为空'], first80: '', whatWhoScore: 0 };

  const t = title.trim();
  const first80 = t.substring(0, 80);

  // Heuristic: does first 80 chars contain product type indicator?
  const hasProductType = /\b(kit|set|tool|wrench|screw|bolt|nut|washer|drill|plier|hammer|cutter|blade|tape|wire|cable|connector|clamp|bracket|mount|holder|stand|rack|shelf|box|case|bag|strap|belt|hook|clip|pin|spring|bearing|seal|gasket|valve|pump|motor|filter|gauge|meter)\b/i.test(first80);

  // Heuristic: does first 80 chars contain audience indicator?
  const hasAudience = /\b(for|professional|contractor|electrician|plumber|carpenter|mechanic|technician|DIY|home|household|beginner|expert)\b/i.test(first80);

  if (!hasProductType) issues.push('前80字符未明确说明产品类型');
  if (!hasAudience) issues.push('前80字符未说明目标用户');

  return {
    valid: issues.length === 0,
    issues,
    first80,
    whatWhoScore: (hasProductType ? 1 : 0) + (hasAudience ? 1 : 0)
  };
}

// Check if bullets follow "SEARCHABLE_TERM: quantified benefit" format
function checkBulletRole(bullet, index) {
  const issues = [];
  const warnings = [];
  if (!bullet || !bullet.trim()) {
    issues.push(`第${index + 1}条要点为空`);
    return { valid: false, issues, warnings, hasColonFormat: false, hasNumber: false, hasOutcome: false };
  }

  const b = bullet.trim();

  // Check colon format
  const hasColonFormat = /^[A-Z][A-Za-z\s/-]+:/.test(b);
  if (!hasColonFormat) {
    warnings.push(`第${index + 1}条要点建议使用"关键词前缀: 量化好处"格式`);
  }

  // Check for quantified claims
  const hasNumber = /\d+/.test(b);
  if (!hasNumber) {
    warnings.push(`第${index + 1}条要点缺少量化数据（建议加入数字：容量/尺寸/数量/寿命等）`);
  }

  // Check for outcome language (feature → benefit connection)
  const outcomePatterns = [
    /\b(means|ensures|allows|helps|lets|enables|provides|delivers|gives|offers)\b/i,
    /\b(no more|without|prevent|protect|reduce|eliminate|save)\b/i,
    /\b(easy|effortless|quick|simple|convenient|comfortable|reliable)\b/i,
    /\b(you('ll| will)|your)\b/i
  ];
  const hasOutcome = outcomePatterns.some(p => p.test(b));
  if (!hasOutcome) {
    warnings.push(`第${index + 1}条要点缺少"好处/结果"表达（feature → outcome），建议补充用户能获得什么`);
  }

  return { valid: issues.length === 0, issues, warnings, hasColonFormat, hasNumber, hasOutcome };
}

// Check if description is scenario narrative (not spec list)
function checkDescriptionRole(description) {
  const issues = [];
  const warnings = [];
  if (!description || !description.trim()) {
    issues.push('描述为空');
    return { valid: false, issues, warnings, isNarrative: false, isSpecList: false };
  }

  const d = description.trim();

  // Check for bullet-like patterns (indicates spec list, not narrative)
  const bulletPatterns = [
    /^[-•*#]\s/m,
    /\n\s*[-•*#]\s/,
    /<[^>]+>/  // HTML tags
  ];
  const isSpecList = bulletPatterns.some(p => p.test(d));
  if (isSpecList) {
    issues.push('描述疑似参数列表格式，应改为场景化叙述');
  }

  // Check for narrative language
  const narrativePatterns = [
    /\b(whether you|imagine|picture this|think about)\b/i,
    /\b(no more|say goodbye|never again|at last)\b/i,
    /\b(every time|each morning|in your|around the|across the)\b/i,
    /\b(perfect for|ideal for|great for|designed for)\b/i
  ];
  const isNarrative = narrativePatterns.some(p => p.test(d));
  if (!isNarrative) {
    warnings.push('描述缺少场景化叙述语言，建议加入"Whether you\'re..."或"Imagine..."等自然过渡');
  }

  return { valid: issues.length === 0, issues, warnings, isNarrative, isSpecList };
}

// --- Cross-Module Keyword Repetition Check ---
// New paradigm: a keyword should appear in AT MOST ONE module
function checkCrossModuleRepetition(title, bullets, description, searchTerms) {
  const extractWords = (text) => {
    if (!text) return new Set();
    return new Set(
      text.toLowerCase().replace(/[^\w\s]/g, ' ').split(/\s+/)
        .filter(w => w.length > 3 && !STOP_WORDS.has(w))
    );
  };

  const titleWords = extractWords(title);
  const allBulletWords = new Set();
  (bullets || []).forEach(b => {
    extractWords(b).forEach(w => allBulletWords.add(w));
  });
  const descWords = extractWords(description);
  const stWords = extractWords((searchTerms || []).join(' '));

  const violations = [];

  // Check title words appearing in bullets
  titleWords.forEach(w => {
    if (allBulletWords.has(w)) {
      violations.push({ word: w, modules: ['Title', 'Bullets'], severity: 'warning', fix: `移除标题或五点中的"${w}"，保留一处即可` });
    }
  });

  // Check title words appearing in description
  titleWords.forEach(w => {
    if (descWords.has(w) && w.length > 4) {
      violations.push({ word: w, modules: ['Title', 'Description'], severity: 'info', fix: `"${w}"已出现在标题中，描述可考虑替换表达` });
    }
  });

  // Check bullet words appearing in search terms (Amazon rule violation)
  allBulletWords.forEach(w => {
    if (stWords.has(w)) {
      violations.push({ word: w, modules: ['Bullets', 'Search Terms'], severity: 'error', fix: `"${w}"已在五点中出现，应从Search Terms中移除` });
    }
  });

  // Check title words appearing in search terms
  titleWords.forEach(w => {
    if (stWords.has(w)) {
      violations.push({ word: w, modules: ['Title', 'Search Terms'], severity: 'error', fix: `"${w}"已在标题中出现，应从Search Terms中移除` });
    }
  });

  // Check for comma-separated keyword lists (stuffing indicator)
  const commaSeparatedPattern = /(?:^|\s)([a-z]+,\s*[a-z]+,\s*[a-z]+)/gi;
  const stuffingInstances = [];
  [title, ...(bullets || []), description].forEach((text, i) => {
    if (!text) return;
    const matches = text.match(commaSeparatedPattern);
    if (matches) {
      const labels = ['Title', ...(bullets || []).map((_, j) => `Bullet ${j + 1}`), 'Description'];
      stuffingInstances.push({ location: labels[i], text: matches[0], fix: '将逗号分隔的关键词改为自然语句' });
    }
  });

  return {
    violations,
    stuffingInstances,
    isClean: violations.filter(v => v.severity === 'error').length === 0,
    totalIssues: violations.length
  };
}

// --- NEW: AI Extractability Quick Check ---
// Client-side heuristic before AI deep analysis
function quickAIExtractabilityCheck(title, bullets, description) {
  const allText = [title, ...(bullets || []), description].join(' ').toLowerCase();

  // Who: audience indicators
  const audiencePatterns = [
    /professional|contractor|electrician|plumber|carpenter|mechanic|technician/i,
    /DIY|homeowner|household|beginner|hobbyist|enthusiast/i,
    /for\s+(men|women|kids|children|adults|seniors|everyone|anyone)/i
  ];
  const whoScore = audiencePatterns.filter(p => p.test(allText)).length;

  // Where: scenario indicators
  const scenePatterns = [
    /workshop|garage|construction|jobsite|site|project/i,
    /home|household|kitchen|bathroom|garden|outdoor|indoor/i,
    /office|studio|shop|warehouse|factory|industrial/i,
    /repair|maintenance|install|upgrade|renovation|build/i
  ];
  const whereScore = scenePatterns.filter(p => p.test(allText)).length;

  // Numbers: quantified claims
  const numberPattern = /\b\d+(\.\d+)?\s*(inch|in|mm|cm|ml|oz|lb|lbs|kg|g|ft|feet|°|#|pack|pc|pcs|set|piece|year|hour|day)\b/i;
  const numberMatches = allText.match(new RegExp(numberPattern.source, 'gi')) || [];
  const numberCount = numberMatches.length;

  // Differentiation: comparison/uniqueness indicators
  const diffPatterns = [
    /unlike|compared|while others|most|typical|standard|ordinary|conventional/i,
    /exclusive|patented|proprietary|unique|only|specially|specifically/i,
    /upgraded|enhanced|improved|advanced|premium|professional.grade/i,
    /unlike|vs\.|versus|instead of|rather than/i
  ];
  const diffScore = diffPatterns.filter(p => p.test(allText)).length;

  return {
    who: { found: whoScore > 0, indicators: whoScore },
    where: { found: whereScore > 0, indicators: whereScore },
    numbers: { found: numberCount > 0, count: numberCount },
    differentiation: { found: diffScore > 0, indicators: diffScore },
    allPassed: whoScore > 0 && whereScore > 0 && numberCount > 0 && diffScore > 0,
    missingDimensions: [
      ...(whoScore === 0 ? ['目标用户 (Who)'] : []),
      ...(whereScore === 0 ? ['使用场景 (Where)'] : []),
      ...(numberCount === 0 ? ['量化数据 (Numbers)'] : []),
      ...(diffScore === 0 ? ['差异化 (Differentiation)'] : [])
    ]
  };
}

// --- Validation Functions ---

function validateTitle(text) {
  const errors = [];
  const warnings = [];
  if (!text || !text.trim()) {
    errors.push('标题不能为空');
    return { valid: false, errors, warnings, charCount: 0 };
  }
  const t = text.trim();
  const charCount = t.length;

  if (charCount > TITLE_MAX_CHARS) errors.push(`标题 ${charCount} 字符，超过上限 ${TITLE_MAX_CHARS} 字符`);
  if (charCount > TITLE_IDEAL_MAX) warnings.push(`建议标题控制在 ${TITLE_IDEAL_MAX} 字符以内（当前 ${charCount}）`);
  if (charCount < TITLE_IDEAL_MIN) warnings.push(`标题偏短（${charCount} 字符），建议至少 ${TITLE_IDEAL_MIN} 字符以覆盖核心信息`);

  const forbiddenMatch = t.match(FORBIDDEN_TITLE_CHARS);
  if (forbiddenMatch) errors.push(`标题含禁用字符: ${[...new Set(forbiddenMatch)].join(' ')}`);

  if (t === t.toUpperCase() && t.length > 10) errors.push('标题不能全部使用大写字母');

  for (const pattern of FORBIDDEN_PROMO_PATTERNS) {
    if (pattern.test(t)) {
      errors.push(`标题含促销/主观用语: "${t.match(pattern)[0]}"`);
      break;
    }
  }

  // NEW: Check for keyword stuffing (comma-separated lists)
  const commaKWPattern = /(?:^|\s)([a-z]+,\s*[a-z]+,\s*[a-z]+)/gi;
  if (commaKWPattern.test(t)) {
    warnings.push('标题疑似有关键词堆砌（逗号分隔的多个关键词），建议改为自然语句');
  }

  // NEW: Check first 80 chars clarity
  const roleCheck = checkTitleRole(text);
  roleCheck.issues.forEach(i => warnings.push(i));

  // Number words check
  const numberWords = /\b(one|two|three|four|five|six|seven|eight|nine|ten)\b/gi;
  if (numberWords.test(t)) {
    warnings.push(`建议使用阿拉伯数字代替英文数字: ${t.match(numberWords).join(', ')}`);
  }

  return { valid: errors.length === 0, errors, warnings, charCount, role: roleCheck };
}

function validateBullet(text, index) {
  const errors = [];
  const warnings = [];
  if (!text || !text.trim()) {
    errors.push(`第 ${index + 1} 条要点不能为空`);
    return { valid: false, errors, warnings, charCount: 0 };
  }
  const t = text.trim();
  const charCount = t.length;

  if (charCount < BULLET_MIN_CHARS) errors.push(`第 ${index + 1} 条要点 ${charCount} 字符，低于下限 ${BULLET_MIN_CHARS}`);
  if (charCount > BULLET_MAX_CHARS) errors.push(`第 ${index + 1} 条要点 ${charCount} 字符，超过上限 ${BULLET_MAX_CHARS}`);

  if (/^[a-z]/.test(t)) warnings.push(`第 ${index + 1} 条要点应以大写字母开头`);
  if (/[.!]$/.test(t)) warnings.push(`第 ${index + 1} 条要点结尾不应使用标点符号`);

  for (const pattern of FORBIDDEN_PROMO_PATTERNS) {
    if (pattern.test(t)) {
      errors.push(`第 ${index + 1} 条要点含促销用语: "${t.match(pattern)[0]}"`);
      break;
    }
  }

  if (/\bguaranteed\b/i.test(t)) errors.push(`第 ${index + 1} 条要点含保证类声明`);
  if (/\b(competitor|other brand|vs|compared to|better than)\b/i.test(t))
    errors.push(`第 ${index + 1} 条要点含竞品比较`);
  if (/\b(visit|website|call us|email|contact|www\.)\b/i.test(t))
    errors.push(`第 ${index + 1} 条要点含外部联系信息`);

  // NEW: Check bullet role (SEARCHABLE_TERM: quantified benefit)
  const roleCheck = checkBulletRole(text, index);
  roleCheck.warnings.forEach(w => warnings.push(w));

  return { valid: errors.length === 0, errors, warnings, charCount, role: roleCheck };
}

function validateDescription(text) {
  const errors = [];
  const warnings = [];
  if (!text || !text.trim()) {
    errors.push('长描述不能为空');
    return { valid: false, errors, warnings, charCount: 0 };
  }
  const t = text.trim();
  const charCount = t.length;

  if (charCount < DESCRIPTION_MIN_CHARS) errors.push(`长描述 ${charCount} 字符，少于 ${DESCRIPTION_MIN_CHARS} 字符要求`);

  if (/^[\s]*[-•*#]/.test(t) || /\n[\s]*[-•*#]/.test(t))
    errors.push('长描述不能使用项目符号，应为纯文本段落');

  if (/<[^>]+>/.test(t)) errors.push('长描述不能使用 HTML 标签');

  for (const pattern of FORBIDDEN_PROMO_PATTERNS) {
    if (pattern.test(t)) {
      warnings.push(`长描述含促销用语: "${t.match(pattern)[0]}"`);
      break;
    }
  }

  // NEW: Check description role (narrative vs spec list)
  const roleCheck = checkDescriptionRole(text);
  roleCheck.warnings.forEach(w => warnings.push(w));
  roleCheck.issues.forEach(i => errors.push(i));

  return { valid: errors.length === 0, errors, warnings, charCount, role: roleCheck };
}

function validateSearchTerms(terms, title, bullets) {
  const errors = [];
  const warnings = [];
  if (!terms || terms.length === 0) {
    warnings.push('搜索词为空，建议添加至少5个变体/同义词/拼写变体');
    return { valid: true, errors, warnings, duplicates: [] };
  }

  const existingWords = new Set();
  const addWords = (text) => {
    if (!text) return;
    text.toLowerCase().replace(/[^\w\s]/g, ' ').split(/\s+/)
      .filter(w => w.length > 2 && !STOP_WORDS.has(w))
      .forEach(w => existingWords.add(w));
  };
  addWords(title);
  (bullets || []).forEach(addWords);

  const duplicates = [];
  for (const term of terms) {
    const words = term.toLowerCase().replace(/[^\w\s]/g, ' ').split(/\s+/).filter(w => w.length > 2);
    const dupWords = words.filter(w => existingWords.has(w));
    if (dupWords.length > 0 || existingWords.has(term.toLowerCase())) {
      duplicates.push({ term, overlapping: dupWords.length > 0 ? dupWords : [term] });
    }
  }

  if (duplicates.length > 0) {
    warnings.push(`${duplicates.length} 个搜索词与标题/五点重复，应移除（新范式：Search Terms只收前端未出现的词）`);
  }

  return { valid: errors.length === 0, errors, warnings, duplicates };
}

function detectComplianceViolations(allText) {
  const violations = [];
  const warnings = [];
  if (!allText) return { violations, warnings };

  for (const item of COMPLIANCE_BLOCKED) {
    if (item.pattern.test(allText)) {
      violations.push({ type: 'error', text: allText.match(item.pattern)[0], msg: item.msg });
    }
  }

  for (const item of COMPLIANCE_WARN) {
    if (item.pattern.test(allText)) {
      if (item.check && item.check.test(allText)) continue;
      warnings.push({ type: 'warning', text: allText.match(item.pattern)[0], msg: item.msg });
    }
  }

  return { violations, warnings };
}

// --- NEW: AI Readiness Score (replaces old keyword placement analysis) ---
function calculateAIReadinessScore(title, bullets, description, searchTerms) {
  const dimensions = {
    titleClarity: { score: 0, maxScore: 15, label: '标题清晰度' },
    bulletQuestionAnswering: { score: 0, maxScore: 20, label: '五点回答问题能力' },
    moduleDivision: { score: 0, maxScore: 15, label: '模块分工（不重复）' },
    aiExtractability: { score: 0, maxScore: 15, label: 'AI可提取性' },
    quantifiedClaims: { score: 0, maxScore: 10, label: '量化卖点' },
    scenarioCoverage: { score: 0, maxScore: 10, label: '场景覆盖' },
    compliance: { score: 0, maxScore: 10, label: '合规性' },
    searchTermHygiene: { score: 0, maxScore: 5, label: 'Search Terms清洁度' },
  };

  // 1. Title clarity (15 pts)
  const titleCheck = validateTitle(title);
  if (titleCheck.valid) {
    const warningCount = (titleCheck.warnings || []).length;
    dimensions.titleClarity.score = Math.round(dimensions.titleClarity.maxScore * Math.max(0.3, 1 - warningCount * 0.15));

    // Bonus for good what+who in first 80
    const role = checkTitleRole(title);
    if (role.whatWhoScore === 2) dimensions.titleClarity.score = Math.min(15, dimensions.titleClarity.score + 2);
  } else {
    dimensions.titleClarity.score = Math.round(dimensions.titleClarity.maxScore * 0.2);
  }

  // 2. Bullet question-answering ability (20 pts)
  if (bullets && bullets.length > 0) {
    const bulletScores = bullets.map((b, i) => {
      const v = validateBullet(b, i);
      const r = checkBulletRole(b, i);
      let s = v.valid ? 1 : 0.3;
      if (r.hasColonFormat) s += 0.3;
      if (r.hasNumber) s += 0.4;
      if (r.hasOutcome) s += 0.3;
      return Math.min(1, s);
    });
    const avgBulletScore = bulletScores.reduce((a, b) => a + b, 0) / bulletScores.length;
    dimensions.bulletQuestionAnswering.score = Math.round(dimensions.bulletQuestionAnswering.maxScore * avgBulletScore);
  }

  // 3. Module division — no repetition (15 pts)
  const crossCheck = checkCrossModuleRepetition(title, bullets, description, searchTerms);
  const errorCount = crossCheck.violations.filter(v => v.severity === 'error').length;
  const warnCount = crossCheck.violations.filter(v => v.severity === 'warning').length;
  dimensions.moduleDivision.score = Math.round(dimensions.moduleDivision.maxScore * Math.max(0, 1 - errorCount * 0.3 - warnCount * 0.1));
  if (crossCheck.stuffingInstances.length > 0) {
    dimensions.moduleDivision.score = Math.max(0, dimensions.moduleDivision.score - crossCheck.stuffingInstances.length * 3);
  }

  // 4. AI extractability (15 pts) — quick heuristic
  const aiCheck = quickAIExtractabilityCheck(title, bullets, description);
  const passedDims = [aiCheck.who.found, aiCheck.where.found, aiCheck.numbers.found, aiCheck.differentiation.found].filter(Boolean).length;
  dimensions.aiExtractability.score = Math.round(dimensions.aiExtractability.maxScore * (passedDims / 4));

  // 5. Quantified claims (10 pts)
  const allText = [title, ...(bullets || []), description].join(' ');
  const numberPattern = /\b\d+(\.\d+)?\s*(inch|in|mm|cm|ml|oz|lb|lbs|kg|g|ft|feet|°|#|pack|pc|pcs|set|piece|year|hour|day|count)\b/gi;
  const numCount = (allText.match(numberPattern) || []).length;
  dimensions.quantifiedClaims.score = Math.round(dimensions.quantifiedClaims.maxScore * Math.min(1, numCount / 5));

  // 6. Scenario coverage (10 pts)
  const scenePatterns = [
    /workshop|garage|construction|jobsite/i,
    /home|household|kitchen|bathroom|garden|outdoor|indoor/i,
    /office|studio|shop|warehouse|factory/i,
    /DIY|project|repair|maintenance|install/i,
    /professional|contractor|beginner|hobby/i,
  ];
  const sceneCount = scenePatterns.filter(p => p.test(allText)).length;
  dimensions.scenarioCoverage.score = Math.round(dimensions.scenarioCoverage.maxScore * (sceneCount / scenePatterns.length));

  // 7. Compliance (10 pts)
  const comp = detectComplianceViolations(allText);
  const compPenalty = (comp.violations || []).length * 0.4 + (comp.warnings || []).length * 0.1;
  dimensions.compliance.score = Math.round(dimensions.compliance.maxScore * Math.max(0, 1 - compPenalty));

  // 8. Search Term hygiene (5 pts)
  const stCheck = validateSearchTerms(searchTerms, title, bullets);
  dimensions.searchTermHygiene.score = stCheck.duplicates.length === 0
    ? dimensions.searchTermHygiene.maxScore
    : Math.round(dimensions.searchTermHygiene.maxScore * Math.max(0, 1 - stCheck.duplicates.length * 0.2));

  const totalScore = Object.values(dimensions).reduce((sum, d) => sum + d.score, 0);
  const maxPossible = Object.values(dimensions).reduce((sum, d) => sum + d.maxScore, 0);
  const percentage = Math.round((totalScore / maxPossible) * 100);

  return {
    dimensions,
    totalScore,
    maxPossible,
    percentage,
    grade: percentage >= 85 ? '优秀 — AI 可准确理解和推荐' : percentage >= 65 ? '一般 — 部分维度需要加强' : '需改进 — AI 理解存在明显障碍'
  };
}

// --- Legacy wrappers for backward compatibility ---
function analyzeKeywordPlacement(coreKeywords, longTailKeywords, title, bullets, description, searchTerms) {
  // Simplified: just check if keywords appear anywhere in a natural way
  const titleText = (title || '').toLowerCase();
  const bulletsText = (bullets || []).join(' ').toLowerCase();
  const descText = (description || '').toLowerCase();
  const allText = [titleText, bulletsText, descText].join(' ');

  const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const checkInText = (kw, text) => {
    if (!text || !kw) return false;
    return new RegExp('\\b' + escapeRegex(kw.toLowerCase()) + '\\b', 'i').test(text);
  };

  const coreResults = (coreKeywords || []).map(kw => {
    const inTitle = checkInText(kw, titleText);
    const inBullets = checkInText(kw, bulletsText);
    const inDescription = checkInText(kw, descText);
    const found = inTitle || inBullets || inDescription;
    // New paradigm: in title = good, in bullets = also fine (no penalty)
    const placement = inTitle ? 'good' : (inBullets ? 'ok' : 'bad');
    return { keyword: kw, priority: 'title', inTitle, inBullets, inDescription, found, placement };
  });

  const longTailResults = (longTailKeywords || []).slice(0, 20).map(kw => ({
    keyword: kw, priority: 'bullets',
    inTitle: checkInText(kw, titleText),
    inBullets: checkInText(kw, bulletsText),
    inDescription: checkInText(kw, descText),
    found: checkInText(kw, allText),
    placementOk: checkInText(kw, bulletsText) || checkInText(kw, descText)
  }));

  // NEW: Check cross-module repetition
  const crossCheck = checkCrossModuleRepetition(title, bullets, description, searchTerms);

  const coreBad = coreResults.filter(r => r.placement === 'bad');
  const coreInBulletsOnly = coreResults.filter(r => r.placement === 'ok');
  const coreInTitle = coreResults.filter(r => r.placement === 'good');

  // NEW: flag keywords appearing in multiple modules
  const multiModuleKeywords = crossCheck.violations
    .filter(v => v.severity === 'error' || v.severity === 'warning')
    .map(v => ({ keyword: v.word, modules: v.modules.join(' + '), severity: v.severity }));

  return {
    coreResults,
    longTailResults,
    coreBad,
    coreInBulletsOnly,
    coreInTitle,
    longTailMissing: longTailResults.filter(r => !r.found),
    multiModuleKeywords,
    crossModuleViolations: crossCheck.violations,
    stuffingInstances: crossCheck.stuffingInstances,
    stIssues: [],
    inBothTitleAndBullets: crossCheck.violations.filter(v => v.modules.includes('Title') && v.modules.includes('Bullets')),
    totalCore: (coreKeywords || []).length,
    totalLongTail: Math.min((longTailKeywords || []).length, 20),
    found: [...coreResults, ...longTailResults].filter(r => r.found),
    missing: [...coreResults, ...longTailResults].filter(r => !r.found),
    stuffing: crossCheck.stuffingInstances,
    totalWords: allText.split(/\s+/).filter(w => w.length > 1).length
  };
}

function assessQuality(title, bullets, description) {
  const warnings = [];
  const allText = [title, ...(bullets || []), description].join(' ');

  // NEW: Check for keyword stuffing pattern
  const commaKWPattern = /(?:^|\s)([a-z]+,\s*[a-z]+,\s*[a-z]+)/gi;
  if (commaKWPattern.test([title, ...(bullets || [])].join(' '))) {
    warnings.push({ type: 'stuffing', msg: '检测到逗号分隔的关键词堆砌，这是旧范式的做法。新范式要求关键词自然融入句子，一个词只出现一次。' });
  }

  // Check word repetition across modules
  const crossCheck = checkCrossModuleRepetition(title, bullets, description, []);
  const errors = crossCheck.violations.filter(v => v.severity === 'error');
  if (errors.length > 0) {
    warnings.push({ type: 'cross-module', msg: `${errors.length} 个词在多个模块中重复出现。新范式：每个词只放在最对的位置，不跨模块重复。` });
  }

  // Check natural language presence
  const naturalPatterns = [
    /\bno more\b/i, /\byou('ll| will)\b/i, /\bimagine\b/i, /\bwhether\b/i,
    /\bperfect for\b/i, /\bdesigned for\b/i, /\b(makes|making) it\b/i,
    /\bsay goodbye\b/i, /\bworry-free\b/i, /\bwithout\b/i, /\beven if\b/i,
  ];
  const naturalCount = naturalPatterns.filter(p => p.test(allText)).length;
  if (naturalCount < 2) {
    warnings.push({ type: 'stiff', msg: '文案缺少自然过渡和场景化语言。新范式要求自然语句，让AI像人一样理解。建议加入"Whether you..."、"No more..."等表达。' });
  }

  // Check for quantified claims
  const numberCount = (allText.match(/\b\d+\s*(inch|in|mm|cm|ml|oz|lb|lbs|kg|g|ft|feet|°|#|pack|pc|pcs|set|piece|year|hour|day|count)\b/gi) || []).length;
  if (numberCount < 3) {
    warnings.push({ type: 'missing-numbers', msg: '量化卖点不足。新范式：数字胜于形容词。"holds 500 lbs" 远胜于 "very strong"。' });
  }

  // Check bullet count
  const actualBulletCount = (bullets || []).filter(b => b && b.trim()).length;
  if (actualBulletCount < 5) warnings.push({ type: 'bullet-count', msg: `要点数量不足（${actualBulletCount}/5），建议写满5条要点` });

  // Check measurement formatting
  if (/\d+(inch|in|mm|cm|ml|oz|lb|lbs|kg|g|ft)[a-z]/i.test((bullets || []).join(' '))) {
    warnings.push({ type: 'measurement', msg: '数字与单位之间需要加空格（例如："60 ml" 而非 "60ml"）' });
  }

  // NEW: AI extractability pre-warning
  const aiCheck = quickAIExtractabilityCheck(title, bullets, description);
  if (aiCheck.missingDimensions.length > 0) {
    warnings.push({ type: 'ai-extractability', msg: `AI 可能无法提取以下维度: ${aiCheck.missingDimensions.join('、')}。这些是AI购物助手推荐产品的关键信息。` });
  }

  return warnings;
}

function checkSectionCoverage(bullets) {
  // Simplified from old 5-dimension check — now checks bullet role diversity
  if (!bullets || !bullets.length) {
    return { covered: [], missing: ['所有维度'], coverage: {}, isBalanced: false };
  }

  const combinedText = bullets.join(' ').toLowerCase();

  const dimensions = {
    function: {
      label: '核心功能/使用效果',
      patterns: [/\bfunction\b/i, /\bused for\b/i, /\bworks with\b/i, /\ballows\b/i, /\bhelps\b/i,
        /\bprovides\b/i, /\bdelivers\b/i, /\bensures\b/i, /\b(easy|effortless|quick)\b/i]
    },
    quality: {
      label: '材质/工艺/耐用性',
      patterns: [/\bmaterial\b/i, /\bmade of\b/i, /\bgrade\b/i, /\bsteel\b/i, /\bmetal\b/i,
        /\bcoating\b/i, /\bfinish\b/i, /\bdurable\b/i, /\bheavy-duty\b/i, /\breinforced\b/i,
        /\brust-resistant\b/i, /\bcorrosion\b/i, /\blasts?\b/i]
    },
    capacity: {
      label: '规格/容量/尺寸',
      patterns: [/\b\d+\s*(inch|in|mm|cm|ml|oz|lb|lbs|kg|g|ft)\b/i,
        /\bholds?\b/i, /\bcapacity\b/i, /\bsize\b/i, /\bdimension\b/i, /\bfits?\b/i]
    },
    contents: {
      label: '包装内容/配件',
      patterns: [/\bincludes?\b/i, /\bcomes with\b/i, /\bpackage\b/i, /\bset of\b/i, /\bcontain\b/i,
        /\bkit\b/i, /\bpack\b/i, /\bpieces?\b/i, /\beach order\b/i, /\byou('ll| will) get\b/i]
    },
    scenario: {
      label: '适用场景/售后',
      patterns: [/\bfor\b/i, /\bperfect for\b/i, /\bideal for\b/i, /\bsuitable for\b/i,
        /\bwarranty\b/i, /\bsupport\b/i, /\bDIY\b/i, /\bproject\b/i, /\bworkshop\b/i,
        /\bgarage\b/i, /\bhome\b/i, /\bprofessional\b/i, /\bcontractor\b/i]
    }
  };

  const coverage = {};
  const covered = [];
  const missing = [];

  for (const [key, dim] of Object.entries(dimensions)) {
    const isCovered = dim.patterns.some(p => p.test(combinedText));
    coverage[key] = { label: dim.label, covered: isCovered };
    if (isCovered) covered.push(dim.label);
    else missing.push(dim.label);
  }

  return { covered, missing, coverage, isBalanced: missing.length <= 1 };
}

function calculateOverallScore(reports) {
  // Use the new AI Readiness Score if available
  if (reports.aiReadiness) {
    return reports.aiReadiness.percentage;
  }

  // Fallback to old calculation
  const weights = {
    titleCompliance: 15, bulletCompliance: 20, descriptionCompliance: 10,
    keywordCoverage: 15, noRepetition: 10, complianceClean: 10,
    sectionCoverage: 5, qualityAssessment: 10, aiExtractability: 5,
  };

  let score = 0;

  if (reports.title) {
    if (reports.title.valid) {
      const warningCount = (reports.title.warnings || []).length;
      score += weights.titleCompliance * Math.max(0.3, 1 - warningCount * 0.15);
    } else {
      score += weights.titleCompliance * 0.2;
    }
  }

  if (reports.bullets && reports.bullets.length > 0) {
    const validCount = reports.bullets.filter(b => b.valid).length;
    score += weights.bulletCompliance * (validCount / reports.bullets.length);
  }

  if (reports.description) {
    if (reports.description.valid) {
      const warningCount = (reports.description.warnings || []).length;
      score += weights.descriptionCompliance * Math.max(0.3, 1 - warningCount * 0.2);
    } else {
      score += weights.descriptionCompliance * 0.2;
    }
  }

  if (reports.keywordPlacement) {
    const kp = reports.keywordPlacement;
    if (kp.totalCore > 0) {
      const coreInTitle = (kp.coreInTitle || []).length;
      const coreInBulletsOnly = (kp.coreInBulletsOnly || []).length;
      score += 8 * ((coreInTitle * 1.0 + coreInBulletsOnly * 0.5) / kp.totalCore);
    }
    if (kp.totalLongTail > 0) {
      const ltFound = kp.longTailResults.filter(r => r.found).length;
      score += 7 * (ltFound / kp.totalLongTail);
    }
  }

  if (reports.repetition) {
    const repeatedCount = (reports.repetition.repeated || []).length;
    score += weights.noRepetition * Math.max(0, 1 - repeatedCount * 0.15);
  }

  if (reports.compliance) {
    const violationCount = (reports.compliance.violations || []).length;
    const warningCount = (reports.compliance.warnings || []).length;
    score += weights.complianceClean * Math.max(0, 1 - violationCount * 0.3 - warningCount * 0.1);
  }

  if (reports.sectionCoverage) {
    const total = (reports.sectionCoverage.covered || []).length + (reports.sectionCoverage.missing || []).length;
    if (total > 0) {
      score += weights.sectionCoverage * ((reports.sectionCoverage.covered || []).length / total);
    }
  }

  if (reports.qualityWarnings) {
    score += weights.qualityAssessment * Math.max(0, 1 - reports.qualityWarnings.length * 0.2);
  }

  return Math.round(Math.min(100, score));
}

// --- Exports to window ---
window.checkTitleRole = checkTitleRole;
window.checkBulletRole = checkBulletRole;
window.checkDescriptionRole = checkDescriptionRole;
window.checkCrossModuleRepetition = checkCrossModuleRepetition;
window.quickAIExtractabilityCheck = quickAIExtractabilityCheck;
window.calculateAIReadinessScore = calculateAIReadinessScore;
window.validateTitle = validateTitle;
window.validateBullet = validateBullet;
window.validateDescription = validateDescription;
window.validateSearchTerms = validateSearchTerms;
window.detectComplianceViolations = detectComplianceViolations;
window.assessQuality = assessQuality;
window.checkSectionCoverage = checkSectionCoverage;
window.calculateOverallScore = calculateOverallScore;
window.analyzeKeywordPlacement = analyzeKeywordPlacement;
