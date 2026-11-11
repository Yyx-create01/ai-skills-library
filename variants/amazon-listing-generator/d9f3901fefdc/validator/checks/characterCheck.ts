/** Check 1: Character count validation */
import { ListingPack, Stage3Contract, Rules, CheckResult, FailedItem } from '../types';

export function characterCheck(
  pack: ListingPack,
  contract: Stage3Contract,
  rules: Rules
): { result: CheckResult; failures: FailedItem[] } {
  const limits = rules.char_limits;
  const failures: FailedItem[] = [];
  const evidence: string[] = [];

  const titleChars = pack.title.length;
  const titleMax = limits.title;
  const titleOk = titleChars <= titleMax;
  evidence.push(`Title: ${titleChars}/${titleMax} chars ${titleOk ? '✓' : '✗'}`);
  if (!titleOk) {
    failures.push({ check_id: 'C001', module: 'title', issue: 'Title exceeds char limit', found: `${titleChars} chars`, suggestion: `Reduce to ≤${titleMax} chars. Check compression rules.` });
  }

  const hlChars = pack.item_highlights.length;
  const hlMax = limits.item_highlights;
  const hlOk = hlChars <= hlMax;
  evidence.push(`Highlights: ${hlChars}/${hlMax} chars ${hlOk ? '✓' : '✗'}`);
  if (!hlOk) {
    failures.push({ check_id: 'C001', module: 'item_highlights', issue: 'Highlights exceed char limit', found: `${hlChars} chars`, suggestion: `Reduce to ≤${hlMax} chars. Drop lowest-priority phrase.` });
  }

  for (const b of pack.bullet_points) {
    const full = `${b.decision_label}: ${b.body}`;
    const ok = full.length >= limits.bullet_min && full.length <= limits.bullet_max;
    evidence.push(`Bullet ${b.number}: ${full.length}/${limits.bullet_max} chars ${ok ? '✓' : '✗'}`);
    if (!ok) {
      failures.push({ check_id: 'C001', module: `bullet_${b.number}`, issue: 'Bullet outside char range', found: `${full.length} chars`, suggestion: `Must be ${limits.bullet_min}-${limits.bullet_max} chars.` });
    }
  }

  const stBytes = Buffer.byteLength(pack.backend_search_terms, 'utf-8');
  const stOk = stBytes <= limits.search_terms_bytes;
  evidence.push(`Search Terms: ${stBytes}/${limits.search_terms_bytes} bytes ${stOk ? '✓' : '✗'}`);
  if (!stOk) {
    failures.push({ check_id: 'C001', module: 'backend_search_terms', issue: 'Search Terms exceed byte limit', found: `${stBytes} bytes`, suggestion: 'Drop long-byte terms; keep short high-frequency terms.' });
  }

  const allOk = titleOk && hlOk && stOk && failures.length === 0;

  return {
    result: { check_id: 'C001', name: 'Character Count Validation', description: `Title ≤${titleMax}, Highlights ≤${hlMax}, Bullets ${limits.bullet_min}-${limits.bullet_max}, Search Terms ≤${limits.search_terms_bytes} bytes`, passed: allOk, severity: 'blocking', evidence },
    failures,
  };
}
