/**
 * computeStats.ts — Deterministic stats computation from tagged reviews
 *
 * Takes TaggedReview[] → produces ReviewStats ready for Phase 2.5 Step B.
 * All 9 computation steps are deterministic — no AI, no randomness.
 */
import { TaggedReview, ReviewStats } from './types';
export declare function computeStats(reviews: TaggedReview[]): ReviewStats;
