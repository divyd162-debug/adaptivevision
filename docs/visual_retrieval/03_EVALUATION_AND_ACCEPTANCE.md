# Evaluation & Acceptance — Visual Retrieval & Review

**Version:** 0.3 (V5-updated baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md), [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md), [`V5_IMPLEMENTATION_REPORT.md`](V5_IMPLEMENTATION_REPORT.md))

**Status:** Evaluation harness and dataset-suitability baseline implemented. `V2`–`V5` deterministic synthetic backend tests (`67` tests in `tests/visual_review/`, plus repeatable `synthetic_retrieval_bench_v1` 40-image offline DINOv2-small CPU benchmark), S1 regression tests (`53` tests), and `apps/visual_review_web/` Vitest/RTL tests (`7` suites) are passing as of [`V5_IMPLEMENTATION_REPORT.md`](V5_IMPLEMENTATION_REPORT.md). See [`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md) for Target A/B/C eligibility. No real dataset evaluation, VisA/TWIN ingestion, or identity-accuracy claim is authorized here.

## 1. Separate engineering validation from scientific identity claims

The project has two distinct evaluation layers:

1. **Engineering validation:** imports, hashes, descriptors, deterministic retrieval, data integrity, review workflow, audit history, exports, resource behavior and security. These can be tested with deterministic synthetic fixtures.
2. **Retrieval/relationship evaluation:** candidate recall and ranking quality against a labelled pair set whose relationship labels and construct are explicitly defined. This requires suitable ground truth and must not be inferred from VisA or TWIN beyond their documented constructs.

Passing engineering tests does not validate physical-unit identity recognition.

## 2. Dataset and ground-truth eligibility

### Existing project artifacts

- **VisA:** suitable for testing pipeline scale, repeated industrial templates, category-level similarity and failure modes. Existing P8.3 analyses show that perceptual hashes can collapse shared-template photography, and global DINOv2 similarity can be high for distinct images. The project did not complete manual physical-instance adjudication. Therefore VisA is **not an identity-ground-truth dataset** for this application.
- **TWIN:** `OD-31` documents four distinct evidence layers: (1) author-defined *"same physical object instance"* construct, (2) operational construction from de-duplicated Amazon product listings, customer-review imagery, and CLIP/DreamBooth negatives, (3) binary GRPO `yes/no` supervision, and (4) released Parquet row identifiers that do **not** expose ASIN/listing/reviewer/serial IDs needed to independently verify serial-level physical-unit identity (`1,836` vs. `1,212` gap `624` unmapped). It is neither *"SKU-only"* nor independently verified physical-unit ground truth; its three license surfaces require care and TWIN data must not be bundled or redistributed.
- **v3 1,602-pair packet:** enriched candidate sample; 0/1,602 manually adjudicated in the P8.6 handoff context. It is not a labelled identity benchmark.

### Acceptable future evaluation data

At least one of these is required before reporting physical-unit retrieval accuracy:
- an owner-controlled dataset with explicit unit/serial identity labels and documented provenance/rights;
- a public dataset whose documentation and released identifiers establish the exact identity level being evaluated;
- a newly curated, manually adjudicated pair set with trained reviewers, written adjudication rules, independent review and conflict resolution.

Do not download/acquire any new dataset as part of documentation or implementation specification work. Dataset selection and acquisition require a separate rights review and owner gate.

## 3. Deterministic engineering fixtures

Build a small synthetic fixture suite with known relationships:

- exact byte duplicate (same bytes under two fixture paths);
- decoded-pixel duplicate with different container metadata or encoding where deterministic canonical pixels match;
- same capture under resize/recompression/crop/brightness variants, with fixture labels defined by the fixture generator;
- similar-looking but distinct images sharing background/template/color/shape;
- visibly different images;
- malformed, truncated, oversized, decompression-bomb and unsupported files;
- image path traversal/archive traversal attempts;
- missing/corrupted model or descriptor artifact;
- duplicate candidate pair emitted by multiple channels;
- contradictory human review decisions and supersession chains.

Synthetic fixtures validate software invariants only. Do not present their results as real industrial accuracy.

## 4. Retrieval metrics (only on eligible labelled pair sets)

Report per retrieval channel and any explicitly versioned fusion policy:
- `Recall@K` / candidate recall at a declared review budget;
- `Precision@K` and candidate yield;
- mean reciprocal rank (MRR) where each query has a defined relevant-set;
- pairwise AUROC/AP only when the sampling design and class prevalence support meaningful interpretation;
- coverage vs. reviewer workload, including the fraction of queries with no useful candidate;
- per-category/source/condition breakdowns and confidence intervals appropriate to the sampling design.

Report exact duplicate retrieval separately from near-duplicate, same-model and same-physical-unit retrieval. Never pool these constructs into one headline accuracy.

A sampled pair set drawn from only high-similarity candidates cannot estimate full-population pairwise precision or prevalence without a sampling design and weights. Record inclusion probabilities and source strata where relevant.

## 5. Reviewer workflow metrics

If a real reviewer study is eventually conducted, measure:
- review time per pair;
- abstention/uncertainty rate;
- inter-reviewer agreement by relation level;
- disagreement resolution rate;
- correction/supersession frequency;
- reviewer-visible evidence use.

Synthetic reviewer labels or one developer's own decisions do not establish real operator error rates or production usability.

## 6. Mandatory software acceptance tests

### A. Import and provenance

- Supported image files ingest; unsupported or malformed files produce explicit per-file failures.
- Every accepted asset has a stable ID, byte SHA-256, canonicalization profile and immutable storage reference.
- Re-importing the same source under the same profile is idempotent or creates an explicitly linked import event; it must not silently create inconsistent content records.
- Path traversal, symlink escape and oversized file/pixel attempts fail closed.
- Original bytes are never modified by canonicalization, thumbnail generation or embedding extraction.

### B. Retrieval correctness

- Exact byte duplicates always appear in the exact-hash result channel.
- Decoded-pixel duplicates appear under the same canonicalization profile.
- pHash, dHash and DINOv2 evidence remain separate and reproducibly ordered.
- Candidate union never contains self-pairs or duplicate unordered pair keys.
- Chunked exact cosine ranking matches a small, independent reference implementation within a documented numerical tolerance and preserves deterministic tie-breaks.
- Index manifest, descriptor rows and asset order reconcile exactly.
- Missing, stale, mismatched or corrupt descriptors fail closed.

### C. Review and audit

- All `VR-ADR-018` four-dimension ontology values (`assessment_quality`, `physical_unit_relationship`, `product_model_relationship`, `visual_relationship`) and controlled evidence codes validate; invalid combinations are rejected.
- `physical_unit_relationship = same` cannot be saved without `sufficient` quality, supporting evidence code (excluding `insufficient_reference_evidence`), and non-empty rationale.
- `unknown` and `insufficient_image_quality` remain valid first-class outcomes; `insufficient_image_quality` forces all three relationship dimensions to `unknown`.
- A decision save creates one immutable review event and one audit record transactionally.
- Superseding a decision creates a new event and preserves the previous row and rationale.
- The UI never offers automatic merge or delete based on similarity.

### D. Export

- Exported schema version and checksums validate.
- All exported retrieval evidence maps to a real retrieval run and immutable index generation.
- Supersession history is complete.
- Default exports contain no absolute home-directory paths, usernames, credentials, tokens or other configured sensitive fields.

### E. User-interface smoke tests

- Import result displays accepted/rejected counts and reasons.
- Candidate detail shows both images and each retrieval channel separately.
- Review form surfaces required identity-level/evidence/rationale constraints.
- Review history shows superseded entries and current effective decision.
- Search, pagination, empty states and error recovery work without losing completed decisions.

## 7. Performance and resource acceptance

Do not guess hardware performance targets. V1 recorded fresh read-only baseline measurements at `2026-12-29T16:18:08Z` in [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md) §6 (macOS `26.6.2` arm64 `Mac14,2`, `8` CPUs, `8.0 GiB` physical RAM, `3,625.62 / 4,096.00 MiB` swap used, `81.071 GB` decimal free disk on `/System/Volumes/Data`). MPS was not re-probed in V1 (avoided importing `torch`). Throughput and latency targets must be measured once V2/V3 workloads exist:
- import throughput and peak memory;
- embedding throughput per device/batch size;
- exact Top-K query latency at several collection sizes;
- index build duration and disk overhead;
- UI thumbnail loading and pagination latency.

Initial engineering target collection is the existing 10,821-image VisA inventory as a scale fixture, but using it does not validate identity accuracy. Do not materialize all pairwise similarities: 10,821 images imply 58,541,610 unordered pairs. Use per-query Top-K and bounded-memory blocks.

## 8. Evaluation separation and leakage controls

- Candidate retrieval code must not read evaluation relation labels.
- Do not tune thresholds or channel fusion on the final held-out pair set.
- Split by underlying source/product/physical-unit group where available, not by individual pair row, to avoid the same source images leaking between train/calibration/test partitions.
- Keep query images and candidate gallery images disjoint where the evaluation question requires it; state clearly when retrieval is within one shared gallery.
- Preserve hard negatives from similar templates and categories; do not overfit only to easy random negatives.
- Report the exact candidate-generation method and review budget.

## 9. Release gates

A local portfolio demo may be considered after software acceptance passes and all included images/weights have verified rights. A public hosted demo requires additional security, data-retention, cost, privacy, and license review. No public release/announcement is authorized by this spec.
