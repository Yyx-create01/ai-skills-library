/* ============================================================
   prompts.js - AI Prompt Templates (Rufus Rewrite Chain Paradigm)

   底层逻辑：
   1. 算法变了：旧 = 关键词密度竞赛，新 = AI 语义理解度
   2. Listing = 回答买家问题，不是描述产品
   3. 一个词只出现一次，放在最对的位置

   模块分工：
   标题 → 自然语句，2-3最高意图词，前80字符说明"是什么、给谁用"
   五点 → 每条回答一个买家问题，量化卖点，冒号前缀=搜索高频词
   描述 → 场景化体验叙述，帮买家想象"有了之后的生活"
   Search Terms → 只收前端放不下的变体/同义/长尾词
   ============================================================ */

// --- New Paradigm Rules (replaces old keyword-density rules) ---
const LISTING_PARADIGM = `
CRITICAL LISTING PARADIGM — Follow this, NOT old keyword-stuffing logic:

【FIRST PRINCIPLE: Listing = Answers to Buyer Questions】
Every sentence in the listing must be a direct answer to a real buyer question.
Buyer questions come from: competitor negative reviews, competitor Q&A gaps,
and what competitors' listings deliberately avoid saying.

【SECOND PRINCIPLE: AI Semantic Understanding > Keyword Density】
Amazon's algorithm (Rufus, Alexa Shopping) now uses semantic matching.
It reads your listing like a human would. CDQ penalizes keyword stuffing.
Old logic: "mention this keyword 3+ times across modules"
New logic: "make sure AI can confidently extract and answer this question from your listing"
Write in natural, flowing sentences. Keywords must be embedded organically.

【THIRD PRINCIPLE: One Word, One Best Position】
Keywords do NOT need to appear in multiple modules. Instead:
- Title: 2-3 highest-intent core keywords, natural sentence structure
- Bullets: differentiation terms, scenario keywords, pain-point words
- Description: scene/experience words, emotional benefit terms
- Search Terms: ONLY words not fitting anywhere above (variants, synonyms, misspellings, alternate names)
A word that appears in title should NOT be repeated in bullets or description.

【MODULE ROLES — Each module answers different buyer questions】
TITLE:
- Natural sentence (not keyword list)
- Structure: [What it is] + [Who it's for] + [Key differentiator] + [Quantified spec]
- First 80 characters must answer "what is this and who is it for"
- Contains 2-3 highest-intent core keywords only
- Max 200 characters, Title Case

BULLETS (5 bullets):
- Each bullet answers ONE specific buyer question
- Format: SEARCHABLE_TERM: quantified benefit statement
- The colon prefix IS a high-frequency search term (e.g., "RUST PROTECTION:", "HEAVY LOADS:", "EASY SETUP:")
- Each bullet includes a NUMBER whenever possible (holds X lbs, lasts Y years, fits Z sizes)
- Connect feature → outcome: what the buyer GETS, not just what the product HAS
- No period at end, no ALL CAPS, 10-255 characters each
- Each bullet covers a DIFFERENT dimension (don't say the same thing twice)

DESCRIPTION:
- Scenario-based experience narrative (NOT parameter list)
- Help buyer imagine "life with this product"
- Use natural phrases: "Whether you're...", "Imagine...", "No more..."
- Plain paragraph, ≥150 chars, no HTML, no bullet points

SEARCH TERMS:
- STRICTLY only words NOT already present in Title or Bullets
- Include: spelling variants, abbreviations, synonyms, alternate names
- Do NOT repeat any word from front-end modules
- If unsure, DON'T include — less is more

【WRITING STYLE: Rufus Rewrite Chain】
For each sentence, follow this chain:
1. Identify the buyer question this sentence answers
2. Write a direct answer to that question
3. Extract key noun phrases → these become your search terms
4. Connect feature to outcome: "[feature] means you get [outcome]"
5. Decide which module this sentence belongs in
6. Mark any unverifiable claims for review

【CRITICAL CONSTRAINTS】
- No comma-separated keyword lists anywhere
- No repeating the same keyword across modules
- Numbers beat adjectives: "holds 1200 lbs" > "very strong"
- Natural language beats keyword stacking
- If a sentence doesn't answer a buyer question, delete it
`.trim();

// --- Prompt 1: Competitor Reverse Analysis (for new listings) ---
// Extract buyer questions from competitor gaps
function competitorReverseAnalysisPrompt(productName, category, keywords, asinList) {
  const asinContext = asinList && asinList.length
    ? `User-identified competitor ASINs: ${asinList.join(', ')}. Analyze these specifically.`
    : `Based on your training data, identify the top 5-8 competitors in this exact niche on Amazon.com.`;

  return {
    systemPrompt: `You are an expert Amazon marketplace reverse-analyst. Your job is to find what competitors are NOT saying — the gaps, the avoided questions, the pain points buried in negative reviews. You don't describe what competitors do right; you hunt for what they leave unanswered.

This analysis drives listing strategy: every unanswered buyer question is a differentiation opportunity.

Respond ONLY with a valid JSON object. No markdown, no explanations outside JSON.`,
    userPrompt: `Reverse-analyze the competitive landscape for:

PRODUCT: ${productName}
CATEGORY: ${category}
CORE KEYWORDS: ${keywords.join(', ')}

${asinContext}

Your task: find the GAPS that a new listing can exploit.

For each competitor, analyze:
1. What buyer questions do their 1-2 star reviews reveal as UNANSWERED?
2. What does their Q&A section show buyers asking that the listing doesn't address?
3. What do their bullet points deliberately AVOID saying? (e.g., they say "durable" but avoid specifying material grade)
4. What quantified claims do they SKIP? (e.g., they say "holds a lot" without giving weight capacity)

Then aggregate into a market-level gap analysis.

Return JSON:
{
  "competitors": [
    {
      "rank": 1,
      "estimatedTitle": "their title (first 100 chars)",
      "estimatedPriceRange": "$X-$Y",
      "estimatedRating": "X.X (N reviews)",
      "negativeReviewThemes": [
        "what 1-2 star reviews complain about — be specific, quote the complaint theme",
        ...
      ],
      "unansweredQA": [
        "questions buyers ask in Q&A that their listing doesn't answer",
        ...
      ],
      "avoidedTopics": [
        "what the listing deliberately avoids saying (missing specs, vague claims)",
        ...
      ],
      "missingQuantifiers": [
        "claims that should have numbers but don't (e.g., 'heavy duty' with no weight rating)",
        ...
      ],
      "strengths": ["what they actually do well — to avoid or counter-position"],
      "commonKeywords": ["keywords they target"]
    }
  ],
  "marketGapAnalysis": {
    "topBuyerQuestions": [
      "the 8-12 most important buyer questions NO competitor answers well",
      "These become your listing's bullet point topics"
    ],
    "commonPainPoints": [
      "themes that appear across multiple competitors' negative reviews"
    ],
    "quantifiedClaimsToMake": [
      "specific numbers your listing should claim (based on gaps found)",
      "e.g., 'Competitors say heavy duty but none state weight capacity — claim yours'"
    ],
    "differentiationAngles": [
      "3-5 concrete angles your listing can take that competitors leave open"
    ],
    "targetAudience": ["primary buyer personas"],
    "usageScenarios": ["where/how buyers actually use this product"]
  }
}

Be ruthless in gap analysis. Don't just summarize — hunt for what's missing.`,
    temperature: 0.7,
    maxTokens: 2500
  };
}

// --- Prompt 2: Four-Type Information Completeness Check ---
// Verify listing can answer 4 questions: who, where, numbers, differentiation
function fourTypeCheckPrompt(listingText, productContext) {
  return {
    systemPrompt: `You are an AI shopping assistant auditor. Your job: check whether an AI (Rufus, Alexa Shopping) can extract 4 critical types of information from a listing.

If AI cannot extract all 4 types, it CANNOT recommend this product to the right buyer.

Respond ONLY with a valid JSON object.`,
    userPrompt: `Audit this listing for AI information extractability:

=== LISTING TEXT ===
${listingText}

=== PRODUCT CONTEXT ===
${productContext}

Check 4 dimensions. For each, determine if AI can extract a clear answer:

1. WHO is this for? (target user/audience)
2. WHERE is it used? (scenarios, environments, applications)
3. WHAT are the NUMBERS? (quantified specs — weight, capacity, size, lifespan, count)
4. WHAT makes it DIFFERENT? (vs similar products in the market)

For each dimension: "extractable" (AI can clearly answer) or "missing" (AI cannot).

Also identify:
- Which specific buyer questions CAN AI answer from this listing?
- Which buyer questions CANNOT be answered?

Return JSON:
{
  "dimensions": {
    "who": { "extractable": true/false, "whatAIWouldSay": "exact answer AI would give", "gap": "what's missing if false" },
    "where": { "extractable": true/false, "whatAIWouldSay": "...", "gap": "..." },
    "numbers": { "extractable": true/false, "whatAIWouldSay": "...", "gap": "...", "allNumbersFound": ["list all quantified claims AI can extract"] },
    "differentiation": { "extractable": true/false, "whatAIWouldSay": "...", "gap": "..." }
  },
  "answerableQuestions": ["buyer questions this listing can answer"],
  "unanswerableQuestions": ["buyer questions this listing CANNOT answer — these are CRITICAL to add"],
  "overallCompleteness": 0-100,
  "priorityFixes": ["top 3 fixes needed"]
}`,
    temperature: 0.3,
    maxTokens: 1500
  };
}

// --- Prompt 3: Module Generation (Rufus Rewrite Chain) ---
// Generate each module following the new paradigm
function moduleGenerationPrompt(productData, buyerQuestions, competitorGaps, brandTone) {
  const {
    productName, category, coreKeywords,
    specs, materials, sizes, colors, advantages
  } = productData;

  let specsText = '';
  if (specs && specs.length) {
    specsText = specs.map(s => `${s.key}: ${s.value}${s.unit ? ' ' + s.unit : ''}`).join('; ');
  }

  let sizesText = '';
  if (sizes && sizes.length) {
    sizesText = sizes.map(s => `${s.name}: ${s.dimensions || s.value || ''}`).join('; ');
  }

  let colorsText = '';
  if (colors && colors.length) {
    colorsText = colors.map(c => `${c.name}${c.hex ? ' (' + c.hex + ')' : ''}`).join(', ');
  }

  return {
    systemPrompt: `You are an expert Amazon copywriter who writes listings that AI shopping assistants (Rufus, Alexa) can UNDERSTAND, TRUST, and RECOMMEND. You follow the Rufus Rewrite Chain paradigm — every sentence is an answer to a buyer question.

${LISTING_PARADIGM}

CRITICAL RUFUS REWRITE CHAIN — apply to EVERY sentence you write:
1. What buyer question does this sentence answer?
2. Write a direct, natural answer
3. Extract key noun phrases → these inform keyword placement
4. Connect feature to outcome: "[what it has] means [what buyer gets]"
5. Assign to the right module (Title/Bullets/Description)
6. Flag if a claim needs verification (e.g., if you wrote "holds 1200 lbs" but source only said "heavy duty")

Generate BOTH English and Chinese (中文) versions. Chinese should be natural localized translations, not literal.

Respond ONLY with a valid JSON object.`,
    userPrompt: `Generate a complete Amazon listing for:

=== PRODUCT ===
Name: ${productName}
Category: ${category}
Core Keywords: ${coreKeywords.join(', ')}
Specs: ${specsText || 'Standard'}
Materials: ${materials || 'Standard'}
Sizes: ${sizesText || 'Standard'}
Colors: ${colorsText || 'Standard'}
Key Advantages: ${advantages && advantages.length ? advantages.join('; ') : 'High quality'}

=== BUYER QUESTIONS TO ANSWER (use these as bullet topics) ===
${(buyerQuestions || []).map((q, i) => `${i + 1}. ${q}`).join('\n') || 'Generate likely buyer questions from context'}

=== COMPETITOR GAPS TO EXPLOIT ===
${(competitorGaps || []).map(g => `- ${g}`).join('\n') || 'None provided'}

=== BRAND TONE ===
${brandTone || 'Professional, trustworthy, direct. Focus on quantified performance.'}

=== GENERATION REQUIREMENTS ===

TITLE (English + Chinese):
- Natural sentence, NOT keyword list
- First 80 chars: what is this + who is it for
- 2-3 core keywords only, naturally embedded
- Include 1 quantified differentiator
- ≤200 characters, Title Case
- Example structure: "[Product Type] for [Target User] — [Key Spec] [Differentiator]"

BULLETS (5 bullets, English + Chinese):
- EACH bullet answers ONE buyer question from the list above
- EACH bullet starts with a SEARCHABLE_TERM colon prefix (the term IS a buyer search phrase)
- EACH bullet includes a NUMBER (spec, capacity, count, lifespan, etc.) whenever supported by data
- EACH bullet connects feature → outcome
- EACH bullet covers a DIFFERENT dimension
- Format: "SEARCHABLE PHRASE: quantified benefit that answers a buyer question"
- 10-255 characters each, no ending punctuation
- Do NOT repeat words already in the title

DESCRIPTION (English + Chinese):
- Scenario-based narrative, ≥150 chars
- "Whether you're... Imagine... No more..." style
- Help buyer visualize life with the product
- NOT a spec list — it's an experience description
- Do NOT repeat bullet content

SEARCH TERMS (English + Chinese):
- ONLY words/synonyms/variants NOT in title or bullets
- Spelling variants, abbreviations, alternate names
- If a word appears above, DON'T put it here

IMPORTANT:
- Numbers beat adjectives: "supports 800 lbs" > "very strong"
- Natural sentences beat keyword lists
- Don't repeat yourself across modules
- Mark [NEEDS VERIFICATION] on any quantified claim not explicitly supported by the product data provided

Return JSON:
{
  "variants": [
    {
      "variantName": "Primary",
      "angle": "one-line positioning statement",
      "titleEN": "...",
      "titleZH": "...",
      "bulletsEN": ["QUESTION_TERM: quantified benefit answer", ...5 total],
      "bulletsZH": ["问题关键词：量化好处回答", ...5 total],
      "descriptionEN": "...",
      "descriptionZH": "...",
      "searchTermsEN": ["only terms NOT in title/bullets", ...],
      "searchTermsZH": ["未出现在标题/五点的搜索词", ...],
      "buyerQuestionsAnswered": ["which buyer question each bullet answers"],
      "claimsNeedingVerification": ["claims marked [NEEDS VERIFICATION]"]
    }
  ]
}`,
    temperature: 0.8,
    maxTokens: 3500
  };
}

// --- Prompt 4: AI Security Check (8 Questions) ---
function aiSecurityCheckPrompt(fullListing, productContext) {
  return {
    systemPrompt: `You are an AI shopping quality auditor. You simulate how Rufus / Alexa Shopping would read and understand a listing. Your job: answer 8 critical questions about the listing's AI-readability.

Be honest and direct. Flag problems without mercy. This determines whether the product gets recommended or buried.

Respond ONLY with a valid JSON object.`,
    userPrompt: `Simulate AI shopping assistant behavior on this listing:

=== FULL LISTING ===
${fullListing}

=== PRODUCT CONTEXT ===
${productContext}

Answer these 8 questions as if you are Rufus:

1. WHAT IS THE PRODUCT? Can you clearly identify it in one sentence?
2. WHO IS IT FOR? Can you name the specific target user?
3. WHAT PROBLEM DOES IT SOLVE? Can you articulate the buyer's pain point?
4. WHAT ARE THE KEY SPECS? Can you extract quantified dimensions, weights, capacities, materials?
5. WHAT MAKES IT DIFFERENT? Can you explain how it differs from similar products?
6. ARE REVIEW CONCERNS ADDRESSED? Do the bullets/description preemptively address common complaints?
7. CAN YOU CONFIDENTLY RECOMMEND THIS? If a buyer asks "which [product type] should I buy?", can you recommend this with specific reasons?
8. WOULD A NATURAL LANGUAGE SEARCH FIND THIS? If a buyer asks "what's a good [product] for [specific scenario]?", would this listing match?

For each question, rate: CONFIDENT / PARTIAL / CANNOT ANSWER

Return JSON:
{
  "checks": [
    {
      "question": "What is the product?",
      "rating": "CONFIDENT|PARTIAL|CANNOT ANSWER",
      "whatAIWouldSay": "exact answer AI would give",
      "gap": "what's missing if not CONFIDENT"
    },
    ...all 8 questions
  ],
  "overallAIRating": "READY|NEEDS_WORK|NOT_READY",
  "criticalFixes": ["must-fix items before publishing"],
  "suggestedImprovements": ["nice-to-have improvements"]
}`,
    temperature: 0.3,
    maxTokens: 2000
  };
}

// --- Prompt 5: Conversation Edit (updated paradigm) ---
function conversationEditPrompt(sectionType, currentContent, userMessage, buyerQuestions) {
  return {
    systemPrompt: `You are an Amazon listing editor. The user asks you to modify their listing. Apply the change while maintaining the Rufus Rewrite Chain paradigm:
- Every sentence answers a buyer question
- Numbers beat adjectives
- Natural language, no keyword stuffing
- No repeating words across modules

${LISTING_PARADIGM}

Respond ONLY with a valid JSON object. Return the COMPLETE updated listing, not just changed parts.`,
    userPrompt: `CURRENT LISTING:
${currentContent}

BUYER QUESTIONS THIS LISTING SHOULD ANSWER:
${(buyerQuestions || []).join('\n') || 'Not specified — infer from content'}

USER REQUEST: ${userMessage}

Apply the change. Return the COMPLETE updated listing:

{
  "titleEN": "...",
  "titleZH": "...",
  "bulletsEN": ["TERM: quantified benefit", ...5],
  "bulletsZH": ["关键词：量化好处", ...5],
  "descriptionEN": "...",
  "descriptionZH": "...",
  "searchTermsEN": ["...", ...],
  "explanation": "中文说明改了什么，为什么这样改"
}

IMPORTANT:
- Keep unchanged parts exactly as-is
- Return FULL content for every field
- Ensure no keyword repetition across modules
- Maintain natural, AI-readable language`,
    temperature: 0.3,
    maxTokens: 2500
  };
}

// --- Prompt 6: Existing Listing Audit (for optimization, not new creation) ---
function existingListingAuditPrompt(listingText, productContext) {
  return {
    systemPrompt: `You are an Amazon listing auditor using the AI Semantic Understanding paradigm. Audit existing listings against the new rules (not old keyword-density rules).

Your audit framework:
1. Is every sentence answering a buyer question?
2. Can AI shopping assistants extract the 4 critical info types (who/where/numbers/differentiation)?
3. Are keywords naturally embedded (no stuffing)?
4. Are modules properly divided (no repetition)?
5. Do the 8 AI security questions pass?

Be specific, actionable, and ruthless.

Respond ONLY with a valid JSON object.`,
    userPrompt: `Audit this existing Amazon listing:

=== LISTING ===
${listingText}

=== PRODUCT CONTEXT ===
${productContext}

Analyze against the AI Semantic Understanding paradigm:

1. BUYER QUESTION ANALYSIS: For each bullet/section, identify whether it answers a buyer question. Flag sections that "describe features" without answering a question.

2. 4-TYPE EXTRACTABILITY: Can AI extract who/where/numbers/differentiation?

3. KEYWORD AUDIT (NEW RULES):
   - Flag any keyword appearing in 3+ modules (stuffing risk)
   - Flag any comma-separated keyword lists
   - Check if search terms repeat title/bullet words

4. MODULE ROLE CHECK: Is each module doing its proper job?
   - Title: clear what+who in first 80 chars?
   - Bullets: each answers a different question? quantified?
   - Description: scenario narrative or just spec list?
   - Search Terms: only gap-fill words?

5. 8 AI SECURITY QUESTIONS: Quick pass/fail estimate

Return JSON:
{
  "overallDiagnosis": "3-5 sentence assessment",
  "score": 0-100,
  "buyerQuestionCoverage": {
    "questionsAnswered": [...],
    "questionsNotAnswered": [...],
    "sectionsWithoutQuestions": [...]
  },
  "fourTypeExtractability": { "who": "ok|missing", "where": "ok|missing", "numbers": "ok|missing|weak", "differentiation": "ok|missing" },
  "keywordIssues": [{ "word": "...", "issue": "appears in N modules", "fix": "keep in [module], remove from [module]" }],
  "moduleRoleViolations": [{ "module": "...", "violation": "...", "fix": "..." }],
  "aiSecurityEstimate": "READY|NEEDS_WORK|NOT_READY",
  "priorityFixes": ["top 5 fixes, ordered by impact"],
  "rewrittenSections": {
    "titleEN": "suggested rewrite (optional, only if major issues)",
    "bulletsEN": ["suggested rewrite", ...]
  }
}`,
    temperature: 0.5,
    maxTokens: 2500
  };
}

// --- Prompt 7: Buyer Question Extraction (from reviews / competitor data) ---
function buyerQuestionExtractionPrompt(reviewText, qaText, productType) {
  return {
    systemPrompt: `You extract actionable buyer questions from Amazon review and Q&A data. Your output drives listing strategy: every extracted question becomes a bullet point topic or description element.

Focus on questions that:
- Reveal what buyers ACTUALLY care about (not what sellers think matters)
- Expose gaps in existing listings
- Can be answered with quantifiable claims

Respond ONLY with a valid JSON object.`,
    userPrompt: `Extract buyer questions from:

=== REVIEW EXCERPTS ===
${reviewText || 'Not provided'}

=== Q&A EXCERPTS ===
${qaText || 'Not provided'}

=== PRODUCT TYPE ===
${productType}

Extract:
1. Top 10-15 buyer questions (ranked by frequency/importance)
2. For each question: is it answered by TYPICAL listings in this category?
3. Which questions reveal quantifiable claims opportunities? (e.g., "how much weight?" → opportunity to state "holds X lbs")
4. Which questions are about differentiation? (e.g., "how is this different from brand X?")
5. Which questions are about usage scenarios? (e.g., "can I use this outdoors?")

Return JSON:
{
  "buyerQuestions": [
    {
      "question": "exact buyer question",
      "frequency": "HIGH|MEDIUM|LOW (how often asked)",
      "typicallyAnswered": true/false,
      "quantifiableOpportunity": "what number to claim" or null,
      "suggestedModule": "title|bullet|description",
      "suggestedAnswer": "how the listing should answer this"
    }
  ],
  "top5MustAnswer": ["the 5 most critical questions to answer"],
  "differentiationQuestions": ["questions that reveal how to stand out"],
  "scenarioQuestions": ["questions about where/how to use"]
}`,
    temperature: 0.4,
    maxTokens: 1500
  };
}

// Expose to window
window.competitorReverseAnalysisPrompt = competitorReverseAnalysisPrompt;
window.fourTypeCheckPrompt = fourTypeCheckPrompt;
window.moduleGenerationPrompt = moduleGenerationPrompt;
window.aiSecurityCheckPrompt = aiSecurityCheckPrompt;
window.conversationEditPrompt = conversationEditPrompt;
window.existingListingAuditPrompt = existingListingAuditPrompt;
window.buyerQuestionExtractionPrompt = buyerQuestionExtractionPrompt;
