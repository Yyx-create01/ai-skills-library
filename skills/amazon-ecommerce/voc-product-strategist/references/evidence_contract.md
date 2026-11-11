# Evidence and output contract

## Evidence item

Each important conclusion must carry:

- `review_ids`: independent source reviews
- `source_text`: exact quote or a short excerpt
- `asin_coverage`: ASINs explicitly supported
- `primary_task`: at most one per review
- `evidence_status`: `direct`, `cross_source_validated`, `inferred`, or `insufficient`
- `proof_needed`: unresolved facts or tests

## Positioning option

Required fields:

- target user and task
- scene and constraints
- current failure and consequence
- root-cause status
- proposed product response
- exclusion boundary
- independent review support
- competitor/category status
- confidence and proof needed

## Bundle option

Required fields:

- bundle archetype and target task
- component candidates with evidence per component
- compatibility boundary
- quantity ratio and `quantity_status`
- tool ownership assumption
- independent review support
- validation sequence
- release status

Use `quantity_status: unproven` unless evidence directly supports a ratio. Use
`release_status: concept_only` until all validation gates pass.

## Sample disclosure

Always state whether the review library is a full set, random sample, star-stratified sample,
or targeted collection. For a stratified or targeted sample, do not interpret star mix, pain
share, or ASIN lift as real-world rates.
