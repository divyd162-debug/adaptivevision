# Data, Configuration and Artifact Contracts

**Status:** Draft contracts for implementation review.

## 1. Stable identifiers

- `image_id`: SHA-256 or stable canonical ID derived from dataset-relative path and raw file hash; must remain stable across runs.
- `cluster_id`: SHA-256 of canonical category plus sorted member paths.
- `patch_idx`: zero-based stable row-major index in the patch grid.
- `run_id`: deterministic ID from canonical configuration, category, seed and split manifest hash; do not use timestamps as the only identity.
- `entry_id`: deterministic within-run quarantine identifier derived from run ID, review step, origin image ID and patch index.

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
- epsilon estimator, alpha, value, calibration IDs and fallback status;
- arm, noise rates, stream order seed, reviewer seeds, queue mode and review budget;
- quarantine quorum, TTL, caps and matching order;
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
- quarantine entry;
- support match;
- promotion;
- expiry;
- memory size/state hash;
- run checkpoint and termination.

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
