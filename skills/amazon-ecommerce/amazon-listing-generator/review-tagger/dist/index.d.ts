#!/usr/bin/env node
/**
 * Review Tagger — CLI Entry Point
 *
 * Reads AI-tagged reviews JSON → validates → computes deterministic stats
 * → outputs ReviewStats for Phase 2.5 Step B consumption.
 *
 * Usage:
 *   npx ts-node index.ts --input <tagged_reviews.json> [--output <dir>]
 *
 * Input:  JSON file containing TaggedReview[]
 * Output: *_review_stats.json + *_tag_validation.json
 */
export {};
