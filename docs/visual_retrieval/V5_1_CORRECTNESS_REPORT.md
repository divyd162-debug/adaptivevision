# V5.1 Correctness Report — Evaluation Metric Semantics & Targeted Pair Lookup

**Date:** 29 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Baseline parent commit (`V5`):** `0f9a17b1c2ebfb41a3c5d5a2fa9e3bdbb01b4bbe`
**Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, unchanged)
**Remote `origin/main`:** `2d740014c29d78c5e10d23e25d2a1224cf5539d9` (unchanged; V5.1 committed locally only, **not pushed**)
**Status:** V5.1 complete on local commit; **`V6` has NOT started**

---

## 1. Findings & Narrow Fixes

1. **Benchmark metric semantics (`src/adaptivevision/visual_review/evaluation/benchmark.py`):**
   - Previous protocol (`synthetic_retrieval_bench_v1`) computed an uncapped `mrr` over the entire returned list (not explicitly capped at top-10), lacked separate `conditional_mrr_at_10` and `query_hit_rate_at_10` fields, used the ambiguous field name `relevant_candidate_coverage`, omitted explicit non-missing returned distance/cosine summary stats, and the V5 report table abbreviated `distractor_in_top10_query_rate` as ambiguous `Dist@10`.
   - **Fix (`synthetic_retrieval_bench_v1_1`):**
     - `mrr_at_10`: conventional `MRR@10` — searches `ranked[:10]`, scores `1/rank` on first relevant hit in ranks `1..10`, `0.0` on miss, averaged across **all evaluated queries** (including misses). Satisfies `mrr_at_10 <= query_hit_rate_at_10`.
     - `conditional_mrr_at_10`: diagnostic mean reciprocal rank over **hitting queries in top-10 only** (`null` when `0` queries hit; never called conventional `MRR`).
     - `query_hit_rate_at_10` (with `query_hit_count_at_10`): fraction of queries with at least one relevant target in `ranked[:10]`.
     - `recall_at_k` (`recall@1`, `recall@5`, `recall@10`): mean over all queries of `|ranked[:k] ∩ relevant| / |relevant|` (`single_relevant_target_per_query = false` here because each anchor has `7` relevant targets in Scope A and `5` in Scope B; when `|relevant| == 1`, `recall@10 == query_hit_rate_at_10`).
     - `pair_recall_coverage_in_returned_set`: `covered_relevant_pairs / total_relevant_pairs` over the full returned candidate set (distinct from `query_hit_rate_at_10`).
     - `distractor_in_top5_query_rate` / `distractor_in_top10_query_rate` (reported as **`Distractor@5`** / **`Distractor@10`**, never `Dist@10`): fraction of all queries (`n = 4`) containing ≥1 shared-template distractor (`template_family = "shared_frame_a"`, distinct `source_group_id`) in top-5 / top-10 (**lower is better**, query fraction in `[0, 1]`).
     - `returned_score_or_distance_stats`: reported separately for `dhash_64_s3_v1`/`phash_64_s3_v1` (`unit = "hamming_distance_bits_0_to_64"`, `direction = "lower_is_better"`) and `dinov2_small_cls` (`unit = "cosine_similarity_-1_to_1"`, `direction = "higher_is_better"`), computed strictly over **non-missing returned top-10 candidates** (never imputing `0` for `None`; returns `null` stats when `present_count = 0`).
   - **Historical preservation:** [`v5_benchmark_results.json`](v5_benchmark_results.json) is retained untouched; corrected V5.1 outputs live in [`v5_1_benchmark_results.json`](v5_1_benchmark_results.json). Zero fixture labels or retrieval algorithms were modified.

2. **Bounded existing-pair lookup beyond 200 reviews:**
   - `ComparePage.tsx` previously called `listCurrentReviews(collectionId, 200, 0)` and linearly searched for the pair, which could miss reviewed pairs past row 200.
   - **Fix:** Added targeted endpoint `GET /api/v1/collections/{collection_id}/reviews/lookup?asset_id_1=<uuid>&asset_id_2=<uuid>` backed by `ReviewService.lookup_pair_review_by_assets()`, using `canonicalize_pair()` (order-independent, rejects self-pair with `422 INVALID_PAIR`, enforces collection scoping, returns `404 REVIEW_NOT_FOUND` if unreviewed). Updated `apiClient.lookupPairReview()` (treats `404 REVIEW_NOT_FOUND` as `null`) and `ComparePage.tsx` to use it exclusively. Existing API routes, uniqueness, supersession, idempotency, and append-only triggers are unchanged.

---

## 2. Corrected Benchmark Results (`synthetic_retrieval_bench_v1_1`)

Same fixture (`synthetic_fixture_v1`, `seed=20261229`, `40` `256×256` RGB images, `fixture_manifest_sha256 = c6de16b9b8534b8d3971f1e379a926bb1dbe05ea07d25df6ec2d7a9cbae08bad`), same offline CPU `facebook/dinov2-small` (`ed25f3a31f01632728cabb09d1542f84ab7b0056`, `model.safetensors` SHA-256 `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`), same retrieval configuration (`top_k_per_channel=10`, `top_k_final=10`, `rrf_k=60`, `block_size=16`).

- **Repeat-run determinism (2 independent runs):** `deterministic_output_sha256 = c538389dc101a21065525f83be1e53251fc15395b4b81e7163ef962f71157087` (**exact match**; Run 1 `5.8659s`, `peak_rss=430,424,064 B`; Run 2 `4.8196s`, `peak_rss=414,842,880 B`).
- **Comparison vs. V5 (`v5_benchmark_results.json`):** Because `exact_raw_sha256` and `canonical_pixel_sha256` had `<=2` candidates per query and all other channels were already capped at `10`, all numeric `recall@1/5/10`, `pair_recall_coverage`, and `distractor_in_top5/10_query_rate` values match V5 identically; the changes are protocol hardening (`mrr_at_10` strictly capped at top-10, explicit `conditional_mrr_at_10` = `null` on all-miss channels instead of `0.0`, explicit `query_hit_rate_at_10`, non-ambiguous `Distractor@10` header, and non-missing `returned_score_or_distance_stats`).

### Scope A — All same-digital-source-group variants (`28` relevant pairs, `7`/query; `single_relevant_target_per_query = false`)

| Channel | Recall@10 | MRR@10 | cond. MRR@10 | Hit@10 | Pair Cov. | Distractor@10 | Returned metric stats (non-missing top-10) |
|---|---:|---:|---:|---:|---:|---:|---|
| `exact_raw_sha256` | `0.142857` | `1.000000` | `1.000000` | `1.00` | `4/28` | `0.00` | — |
| `canonical_pixel_sha256` | `0.285714` | `1.000000` | `1.000000` | `1.00` | `8/28` | `0.00` | — |
| `dhash_64_s3_v1` | `0.785714` | `1.000000` | `1.000000` | `1.00` | `22/28` | `0.25` | `mean=8.8`, `min=0.0`, `max=20.0` bits (`40/40`, lower better) |
| `phash_64_s3_v1` | `0.892857` | `1.000000` | `1.000000` | `1.00` | `25/28` | `0.75` | `mean=10.05`, `min=0.0`, `max=28.0` bits (`40/40`, lower better) |
| `dinov2_small_cls` | `0.928571` | `1.000000` | `1.000000` | `1.00` | `26/28` | `0.75` | `mean=0.933179`, `min=0.763908`, `max=1.0` cos (`40/40`, higher better) |
| `hybrid_rrf_k60_v1` | `0.928571` | `1.000000` | `1.000000` | `1.00` | `26/28` | `0.50` | — (rank-fusion display order only) |

### Scope B — Transformed variants only, excluding exact-byte & lossless WebP (`20` relevant pairs, `5`/query)

| Channel | Recall@10 | MRR@10 | cond. MRR@10 | Hit@10 | Pair Cov. | Distractor@10 |
|---|---:|---:|---:|---:|---:|---:|
| `exact_raw_sha256` | `0.000000` | `0.000000` | `null` | `0.00` | `0/20` | `0.00` |
| `canonical_pixel_sha256` | `0.000000` | `0.000000` | `null` | `0.00` | `0/20` | `0.00` |
| `dhash_64_s3_v1` | `0.700000` | `0.541667` | `0.541667` | `1.00` | `14/20` | `0.25` |
| `phash_64_s3_v1` | `0.850000` | `0.666667` | `0.666667` | `1.00` | `17/20` | `0.75` |
| `dinov2_small_cls` | `0.900000` | `0.333333` | `0.333333` | `1.00` | `18/20` | `0.75` |
| `hybrid_rrf_k60_v1` | `0.900000` | `0.333333` | `0.333333` | `1.00` | `18/20` | `0.50` |

*Reminder:* `source_group_id` means *"derived from the same generated digital source image"* — **not** physical-unit identity ground truth, calibrated confidence, or identity probability.

---

## 3. Regression Verification & Tooling Status

- **New tests (`tests/visual_review/test_v5_1_metrics_and_lookup.py`):** rank 1 / rank 3 / rank 11 (outside top-10 miss) / zero-hit (`conditional_mrr_at_10 = None`), `mrr_at_10 <= query_hit_rate_at_10`, single-target equivalence, multi-target recall vs. returned-set coverage, non-missing distance stats (no zero imputation), and **205-review backend lookup test** (confirms target pair absent from first 200 rows, found symmetrically via `/reviews/lookup` in forward & reversed order, `404` on unreviewed/wrong-collection, `422` on self-pair, supersession succeeds cleanly).
- **Frontend test (`apps/visual_review_web/src/test/app.test.tsx`):** verifies `ComparePage` calls `/reviews/lookup` (never `listCurrentReviews`), loads existing review beyond 200 pairs, and enters supersession flow.
- **Python vulnerability scanning:** confirmed neither `.runtime/visual-review-venv` nor `.venv` contains `pip-audit`, `osv-scanner`, `cyclonedx-py`, or `safety`. **Status: Python dependency vulnerability scan not performed** (no global install performed, no zero-vulnerability claim made, no dependencies updated).

---

## 4. Exclusions & Remaining Caveats

- No remote push, release tag, visibility change (`PUBLIC` unchanged), dataset/model download, VisA/TWIN ingestion, persistent `$DATA_ROOT/visual_review/` data, retrieval-algorithm change, ontology redesign, or PatchCore `S4–S14` / `OD-01`–`OD-31` edits.
- **`V6` has not started.**
