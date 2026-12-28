# Data, Configuration and Artifact Contracts

**Status:** Data, configuration, and artifact contracts under the **published `S0` pre-data baseline** (`protocol-v0.9-pre-data`, signed annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge). `S0` accepted, `S1` accepted (`.gitignore` hardening for `.bin`, `.h5`, `.hdf5`, `.pkl`, `.joblib`, `/logs/` and atomic cache completed in `S1`), `S2` completed, `S3` not started. **Scientific protocol remains pre-data and is NOT fully frozen.**

## 1. Stable identifiers

- `image_id`: SHA-256 or stable canonical ID derived from dataset-relative POSIX path and raw file hash; stable across runs.
- `cluster_id`: SHA-256 of canonical UTF-8 JSON `{category, members}` (sorted keys, compact separators `(",", ":")`, sorted POSIX relative paths).
- `patch_idx`: zero-based stable row-major index in the patch grid.
- `run_id`: deterministic ID from canonical configuration, category, seed, queue mode, and split manifest hash; never rely on timestamps as the only identity.
- `entry_id` (**owner-approved `OD-25`, 28 December 2026**): cross-run stable digest that **excludes `run_id`**:

  `entry_id = SHA256(json.dumps([step_added, origin_image_id, origin_patch_idx], separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()`

  - `step_added`: 1-based integer.
  - `origin_image_id`: canonical stable string.
  - `origin_patch_idx`: 0-based integer.
  - Lowercase SHA-256 hexadecimal output (64 chars).
  - Persist `run_id` independently; the **composite persistence key is `(run_id, entry_id)`**. Hard-fail on duplicate `(run_id, entry_id)`.

## 2. Configuration schema

Every run configuration must declare:

- staged protocol version tag and commit SHA;
- category, split manifest ID/hash, Fit size (`OD-13`);
- model architecture, layers, weight enum/SHA-256, pinned 40-char upstream PatchCore commit (`S5`);
- preprocessing spec (`OD-11`, `OD-19`) and code hash;
- patch extraction and embedding dimensions, per-canvas `RescaleSegmentor` config;
- coreset ratio, sampler source commit, legacy NumPy + Torch seeds;
- distance metric (`sqeuclidean`, no `sqrt`), FP32 dtype, `min(d2_M0, d2_Mdyn)` guard;
- `tau0` / `tau_patch` quantile method (`method="higher"`) and values;
- `split_seed` (`0`, `OD-10`), representative policy (`OD-07`), duplicate clustering & descriptor pin (`OD-18`, `OD-26`);
- epsilon estimator (`OD-01`), `alpha_sup` (`0.20` primary; `0.30`/`0.50` sensitivity, `OD-02`), `method="higher"`, median within cluster then across clusters, `epsilon_corr_raw` (FP64), `epsilon_corr` (FP32), `M_cal`, `K`, tie counts, and fail-closed `OD-03` validity/ineligibility status and reason (never a fallback multiplier);
- arm, noise rates, stream order seed, independent domain-separated `PCG64` reviewer seeds, queue mode (`closed_loop` vs `common_queue` Frozen-A per `OD-27`), immediate sequential review flag (`OD-23`), and review budget (`B=30`);
- `M_dyn` policy (`append_only`, no dedup/eviction, `OD-24`), quarantine quorum (`m=2` primary; `m=1` sensitivity, `OD-04`), `TTL=15` (`OD-05`), `support_patch_disposal="discard_immediately"`, `Qmax=450`, `Kmax=900`, `candidate_scope="gated_top30"`, rank-then-gate rule, `OD-25` `entry_id` schema, and match order `(distance, entry_id, input_patch_idx)` (canonical: `02_ALGORITHM_SPECIFICATION.md`);
- mask spatial telemetry settings (`OD-12`: binary `8×8`, positive fraction in `8×8`, labelled `3×3` neighbourhood proxy);
- evaluation settings: AU-PRO excluded (`OD-21`), strict `score > threshold` ROC rule, exact bounded-memory external-sort Pixel AP parameters (temp dir outside Git), `OD-16` aggregation, `OD-28` bootstrap (`B_boot=2000`, `PCG64`, seed domain);
- software versions, OS, architecture, device, and thread configuration.

Reject unknown or missing fields that can change scientific behaviour. No implicit defaults for research parameters.

## 3. Image feature cache

Each cached image shard record must include:

- `image_id` and `cluster_id`;
- source image SHA-256;
- decoded image shape/mode and preprocessing canvas `(H, W)` / patch grid `(H_g, W_g)`;
- feature tensor/patch matrix dtype (FP32) and dimensions `[P, 1024]`;
- model/weights/upstream commit identifiers;
- preprocessing and extractor code hashes;
- package versions and device (`CPU` or `MPS` — never mixed within a study);
- cache schema version and SHA-256 shard checksum.

Cache key covers input manifest hash, split manifest hash, upstream commit, checkpoint hash, preprocessing, feature code, layer names, patch size/stride, embedding dims, dtype, coreset config/seeds where relevant, platform/OS, and package versions. Simulation result cache additionally covers policy code hash, calibration hash, `OD-03` status, seed derivation version, stream/noise config, queue mode (`closed_loop` vs `common_queue`), matching/quarantine code hash, and metric version.

## 4. Atomic cache writing

- Write to unique temporary file on the same filesystem.
- Flush and `fsync` where supported.
- Calculate SHA-256 sidecar.
- Atomically rename with `os.replace`.
- On load, validate schema, shape, dtype, manifest/config key, and checksum.
- Hard-fail on stale, partial, or mismatched shards. Never silently concatenate incompatible feature caches.

## 5. Run event log

Append-only structured JSONL events (every quarantine entry record keyed by composite `(run_id, entry_id)`):

- image scored (`d2_M0`, `d2_Mdyn`, `score_t`, alarm flag);
- alarm created & queue enqueue/dequeue (identifying `closed_loop` vs Frozen-A `common_queue`);
- review occurred (`r`, `B_used`);
- reviewer draw metadata and reviewer label (`N` | `D`);
- candidate selection (`top30`, `gated_top30`, rank-then-gate distances vs `M0` and `M_t`);
- gate result;
- immediate admission (B/C): **attempted admission event count** vs **actual appended vector count**, plus exact/near-duplicate diagnostic vs existing `M_dyn` (`OD-24` — diagnostic only, never alters admission);
- quarantine entry creation (`run_id`, `entry_id`, `step_added`, `origin_cluster_id`, `origin_image_id`, `origin_patch_idx`, `E(r0) = min(15, B_used - r0)`);
- geometric support opportunity (pre-competition: `entry_id`, `step`, `incoming_image_id`, `incoming_cluster_id`, `min_distance`, ineligible/repeated-cluster flag);
- ineligible pair excluded during pre-filtering or inline re-check (reason: `origin_cluster` | `already_supported_cluster`);
- accepted support vote (`entry_id`, `step`, `supporting_image_id`, `supporting_cluster_id`, `input_patch_idx`, `distance`, `support_rank_for_entry`);
- consumed support patch record (`input_image_id`, `input_cluster_id`, `input_patch_idx`, `step`, `supported_entry_id`, `disposed=true`, `supported_entry_eventual_fate`: `promoted` | `expired` | `pending`);
- patch-competition loss and split-vote dilution records;
- promotion (`entry_id`, `promotion_step`, `promotion_delay = promotion_step - step_added`, `inter_vote_delays`, `support_cluster_ids`, original-vector hash check, attempted vs appended count, duplicate diagnostic vs `M_dyn`);
- expiry (`entry_id`, `expiry_step`, `supports_at_expiry`, `support_cluster_ids`, `geometric_support_opportunity_count`, `assignment_realized_support_count`);
- pending at budget/stream end (`entry_id`, `status=pending`, `supports_at_horizon`, `pending_at_horizon_E_r0`, `geometric_support_opportunity_count`, `assignment_realized_support_count`, right-censored flag);
- step snapshot (`|M_dyn|`, `|Q|` before expiry / after expiry / after insertion, `cumulative_created`, cumulative attempted admissions vs appended vectors, memory state hash);
- offline-only audit fields strictly inaccessible to runtime policy: origin **and** support true labels — **3-tuples `(origin_label; support_label_1, support_label_2)` for `m=2` and 2-tuples `(origin_label; support_label_1)` for `m=1`** (never omitting the origin label!) — plus `OD-12` mask-overlap proxies (binary `8×8`, positive fraction in `8×8`, labelled `3×3` neighbourhood proxy);
- run checkpoint and termination (`B_used`, reason: `budget_exhausted` | `stream_exhausted`).

Do not place personal data in logs.

## 6. Required outputs and persistent pixel-map prohibition

Per `(category, seed, arm, noise, queue_mode)`:

- config JSON and hash;
- input/split manifest references;
- calibration artifact (including `epsilon_corr_raw` FP64, `epsilon_corr` FP32, `M_cal`, `K`, tie counts, `OD-03` status);
- initial `M0` artifact reference and checksum;
- event log (`.jsonl`);
- final `M_dyn` reference manifest and checksum;
- **image-level evaluation score arrays only** (`eval_scores.npz`);
- image metrics, exact Pixel AP, strict-`>` matched operating points, and fixed-`tau0` `H4` rates (`metrics.json`);
- `OD-28` paired stratified cluster-bootstrap output (image AUROC/AP only) and seed-level deltas;
- telemetry summary (including G3 quantities `N_norm_correct`, `N_promo_D`, `U_promo_D`, `N_admit_C`, `R_D_to_C`);
- warnings, gate outcomes, and runtime/resource measurements.

> **Explicit persistent FP32 pixel-map prohibition:** Do **NOT** persist per-run FP32 Eval pixel anomaly maps! At `224×336` across `300` Eval images (`~86.13 MiB/run`), persisting maps would consume `~103.04 GiB` (`S=5`) / `~206.08 GiB` (`S=10`) for `245S` (1 Fit), or `~412.16 GiB` for `490S` (`Fit-20 + Fit-40` w/ OFAT), exhausting the 256 GB target SSD. Write bounded temporary Pixel AP score/label/sort-run files strictly **outside Git** (configurable external temp directory), `unlink()` them immediately in **`finally` paths** (plus startup orphan purge), and persist only scalar `Pixel AP` and compact image-level arrays.

## 7. Data retention and Git policy

Git stores source code (from `S1` onward) and small text documentation/config templates only. Raw data, masks, weights, `Process B-dup` descriptors, feature caches, model banks, temporary Pixel AP files, logs, reports with confidential/per-image material, and large artifacts remain outside Git. Conservative `.gitignore` additions (`.bin`, `.h5`, `.hdf5`, `.pkl`, `.joblib`, `/logs/`) are scheduled in **`S1`**, not `S0`.
