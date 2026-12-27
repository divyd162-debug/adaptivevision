# Data, Configuration and Artifact Contracts

**Status:** Draft contracts for implementation review.

## 1. Stable identifiers

- `image_id`: SHA-256 or stable canonical ID derived from dataset-relative path and raw file hash; must remain stable across runs.
- `cluster_id`: SHA-256 of canonical category plus sorted member paths.
- `patch_idx`: zero-based stable row-major index in the patch grid.
- `run_id`: deterministic ID from canonical configuration, category, seed and split manifest hash; do not use timestamps as the only identity.
- `entry_id`: deterministic within-run quarantine identifier derived from `(run_id, step_added, origin_image_id, origin_patch_idx)`. *(Tie-break note: document exact string/hash serialization in config because `(distance, entry_id, input_patch_idx)` sorts by `entry_id` on exact distance ties.)*

## 2. Configuration schema

Every run configuration must declare:

- protocol version and approved protocol commit;
- category, split manifest ID/hash, Fit size;
- model architecture, layers, weight enum/hash;
- preprocessing spec and code hash;
- patch extraction and embedding dimensions;
- coreset ratio, sampler source commit, projection details and seed;
- distance metric and dtype;
- `tau0` / `tau_patch` quantile method and values;
- `split_seed` (fixed `0` per owner-approved `OD-10`, 28 December 2026) and category/representative policy (`OD-07`, `OD-18`);
- epsilon estimator (`OD-01`), `alpha_sup` (`0.20` primary; `0.30`/`0.50` sensitivity per `OD-02`), order-statistic method (`method="higher"`), aggregation order (`median` within cluster, `median` across clusters), `epsilon_corr_raw` (FP64) / `epsilon_corr` (FP32), calibration IDs, `M_cal`, `K`, tie counts, and fallback status (`OD-03`);
- arm, noise rates, stream order seed, reviewer seeds, queue mode, immediate sequential review flag (`OD-23`), and review budget (`B=30`);
- quarantine quorum (`m=2` primary; `m=1` sensitivity per `OD-04`), `TTL=15` (`OD-05`), `support_patch_disposal="discard_immediately"`, `Qmax=450`, `Kmax=900`, `candidate_scope="gated_top30"`, rank-then-gate rule, and matching order `(distance, entry_id, input_patch_idx)` (canonical: `02_ALGORITHM_SPECIFICATION.md`);
- software versions, OS, architecture, device and thread configuration.

Reject unknown or missing fields that can change scientific behaviour. Use a schema version and explicit defaults; avoid implicit defaults for research parameters.

## 3. Image feature cache

Each cached image record should include:

- image and cluster IDs;
- source image SHA-256;
- decoded image shape/mode and preprocessing geometry;
- feature tensor/patch matrix dtype and dimensions;
- model/weights/source commit identifiers;
- preprocessing and extractor code hashes;
- relevant package versions and device;
- cache schema version and shard checksum.

Cache key must cover input manifest hash, split manifest hash, upstream commit, checkpoint hash, preprocessing, feature code, layer names, patch size/stride, embedding dims, dtype, coreset config/seed where relevant, platform/OS and package versions. Simulation result cache additionally includes policy code hash, calibration hash, random seed derivation version, stream and noise config, matching/quarantine code hash and metric version.

## 4. Atomic cache writing

- Write to unique temporary file in the same filesystem.
- Flush and `fsync` where supported.
- Calculate SHA-256 sidecar.
- Atomically rename with `os.replace`.
- On load, validate schema, shape, dtype, manifest/config key and checksum.
- Hard-fail on stale, partial or mismatched shards. Never silently concatenate incompatible feature caches.

## 5. Run event log

Append-only structured events, preferably JSONL or an equivalent schema:

- image scored;
- alarm created;
- queue enqueue/dequeue;
- review occurred;
- reviewer draw and reviewer label;
- candidate selection;
- gate result;
- immediate admission;
- quarantine entry creation (`entry_id`, `step_added`, `origin_cluster_id`, `origin_image_id`, `origin_patch_idx`, remaining horizon `E(r0) = min(15, B_used - r0)`);
- geometric support opportunity (pre-competition: `entry_id`, `step`, `incoming_image_id`, `incoming_cluster_id`, `min_distance`, ineligible/repeated-cluster flag);
- ineligible pair excluded during pre-filtering or inline cluster-uniqueness re-check (reason: `origin_cluster` | `already_supported_cluster`);
- accepted support vote (`entry_id`, `step`, `supporting_image_id`, `supporting_cluster_id`, `input_patch_idx`, `distance`, `support_rank_for_entry`);
- consumed support patch record (`input_image_id`, `input_cluster_id`, `input_patch_idx`, `step`, `supported_entry_id`, `disposed=true`, `supported_entry_eventual_fate`: `promoted` | `expired` | `pending`);
- patch-competition loss and split-vote dilution records (eligible pair skipped because patch was consumed by another entry, or sibling entries from same `origin_image_id` holding partial votes from distinct supporting clusters without promoting);
- promotion (`entry_id`, `promotion_step`, `promotion_delay = promotion_step - step_added`, `inter_vote_delays`, `support_cluster_ids`, original-vector hash check);
- expiry (`entry_id`, `expiry_step`, `supports_at_expiry`, `support_cluster_ids`, `geometric_support_opportunity_count`, `assignment_realized_support_count`);
- pending at budget/stream end (`entry_id`, `status=pending`, `supports_at_horizon`, `pending_at_horizon_E_r0`, `geometric_support_opportunity_count`, `assignment_realized_support_count`, right-censored flag);
- step snapshot (`|M_dyn|`, `|Q|` before expiry / after expiry / after insertion, `cumulative_created`, memory state hash);
- offline-only audit fields attached to origin and supporting clusters (ground-truth labels and spatial mask-overlap proxies — strictly marked offline-only and inaccessible to runtime policy);
- run checkpoint and termination (`B_used`, reason: `budget_exhausted` | `stream_exhausted`).

Do not place unnecessary personal data in logs. Ground-truth labels may be retained for offline analysis but must be marked and kept inaccessible to queue/admission functions.

## 6. Required outputs

Per category/seed/arm/noise/queue mode:

- config JSON and hash;
- input/split manifest references;
- calibration artifact;
- initial M0 artifact reference and checksum;
- event log;
- final memory manifest and checksum;
- evaluation score arrays;
- image metrics and pixel metrics;
- cluster-bootstrap output and seed-level deltas;
- telemetry summary;
- warnings, gate outcomes and runtime/resource measurements.

## 7. Data retention and Git policy

Git stores source code and small text documentation/config templates only. Raw data, masks, weights, feature caches, model banks, reports with per-image confidential material and large intermediate artifacts remain outside Git or in a separate owner-approved artifact store. Add conservative `.gitignore` entries before any code work.
