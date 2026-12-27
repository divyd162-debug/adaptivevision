# Dataset Acquisition, Integrity, Deduplication and Split Protocol

**Status:** Draft; data acquisition and local audit not yet run. Owner-approved dataset decisions (`OD-06`, `OD-07`, `OD-10`, `OD-18`, 28 December 2026) are incorporated below; `OD-11` and `OD-19` remain unresolved. **Protocol is not frozen.**

## 1. Dataset source and intended scope

Primary dataset: [Visual Anomaly (VisA)](https://registry.opendata.aws/visa/). AWS Open Data lists 10,821 images (9,621 normal, 1,200 anomalous) in 12 categories, with image- and pixel-level annotations and CC BY 4.0. This is a dataset-level statement, not a guarantee of effective independent sample counts after duplicate audit.

Proposed confirmatory categories: `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle`. `pcb3` is provisionally excluded pending reproducible similarity/duplicate review. Candidate pilot categories are selected from the remaining VisA categories before pilot results.

MVTec AD is a separate limited implementation/baseline check, not part of the primary feedback experiment. Proposed partial categories: carpet, grid, bottle, cable, hazelnut. MVTec AD2, ShiftBench and RoboCook-TAD are optional or excluded from mandatory dependencies. ShiftBench observations must be grouped by source image if used because transformed views are not independent source observations.

## 2. Acquisition and legal controls

- Download only from the official documented dataset source.
- Record source URL, retrieval date, archive filename, archive SHA-256, extracted file count and license metadata.
- Preserve dataset attribution/citation in outputs.
- Do not commit the dataset, derived images, masks, embeddings or feature caches to GitHub.
- Confirm actual dataset license and any benchmark terms before redistribution. The VisA registry lists CC BY 4.0; this does not grant rights to unrelated datasets.

## 3. Raw inventory

Create a machine-readable inventory with one row per image/mask pair:

- category;
- relative image path and relative mask path;
- ground-truth class and subtype label;
- file size and raw SHA-256;
- decoded RGB SHA-256;
- image width, height, channel/mode information;
- image/mask pairing status;
- EXIF orientation and color profile metadata;
- mask positive-pixel count and dimensions;
- decode errors, unsupported modes and flags.

Do not assume the dataset's directory names, filename patterns or label metadata without inspecting the archive and official documentation.

## 4. Duplicate detection pipeline

1. **Exact file duplicate:** SHA-256 of original bytes.
2. **Decoded-pixel duplicate:** deterministic decode/orientation policy and SHA-256 of decoded canonical pixel array.
3. **Candidate retrieval:** pHash/dHash and global feature similarity to propose likely duplicates. Record each retrieval score and threshold.
4. **Residual verification:** aligned difference/residual image, local structure and feature comparison. Do not automatically merge images merely because their PCB layout or object category is similar.
5. **Grouping (`OD-18`, owner-approved 28 December 2026):** complete-linkage or diameter-bounded rule to prevent single-linkage chains from joining dissimilar images through intermediate neighbours. Exact raw and decoded-RGB duplicates are identified deterministically; near-duplicate candidates require retrieval and manual adjudication.
6. **Manual validation:** stratified review of high/medium/low-confidence pairs, including visual contact sheets and aligned differences. Record reviewer, decision and rationale.
7. **Cross-label adjudication:** if a verified duplicate cluster contains both normal and anomaly labels, exclude the entire cluster from Fit, Cal, Stream, Eval and Reserve; report all files and labels. Never silently relabel.
8. **Canonical representative (`OD-07`, owner-approved 28 December 2026):** retain one canonical representative per verified duplicate cluster in modelling partitions, selected as the lexicographically smallest POSIX relative path. Retain all excluded cluster members in the audit manifest.

Store raw image IDs, cluster IDs, and excluded member records permanently in the audit manifest. Never delete source metadata from the audit report. Deduplication defines **distinct deduplication-defined source clusters** — it does **not** prove physical-specimen independence or statistical independence (e.g., repeated captures of the same specimen under shifted pose/lighting or correlated batch/defect variation may remain separate clusters).

## 5. Stable cluster identity and deterministic ordering

For each cluster:

- Sort all POSIX relative paths (UTF-8, forward slashes).
- Canonically serialize `{category, members}` using UTF-8 JSON, sorted keys and compact separators.
- `cluster_id = SHA256(canonical_payload).hexdigest()`.
- `order_key = SHA256("order_v1|" + split_seed + "|" + cluster_id).hexdigest()`.

The identity and order key must not contain the eventual split label. Sort clusters by order key. **Owner-approved `OD-10` (28 December 2026):** use fixed `split_seed=0` for all experimental runs so Fit/Cal/Stream/Eval cluster membership stays fixed and paired Eval cluster resampling is preserved across arms, noise settings, and experimental seeds. Fit-20 must be the first 20 clusters (nested prefix/subset) of the Fit-40 deterministic sequence. Other experimental seeds may control stream ordering, reviewer draws, and coreset randomness.

For anomalies, stratify by verified defect subtype when metadata is reliable. Within each subtype use the same deterministic cluster order and largest-remainder allocation. Specify deterministic tie-breaking by canonical subtype string before code is written.

## 6. Allocation rules and unresolved anomaly cap

Use verified independent cluster counts `N_eff` and `A_eff`, never raw file counts.

### Tier A

Categories: pcb1, pcb2, pcb4, candle.

- Fit 40; Cal = `min(150, max(100, N_eff - 640))` for `N_eff >= 140`.
- `G = N_eff - 40 - Cal`.
- `k = min(40, floor(G/15), anomaly_cap)`.
- Stream normal = `9k`; stream anomaly = `k`; evaluation normal = `min(240, G - 9k)`; evaluation anomaly = `A_eff-k`; remaining normal clusters are reserve.

### Capsules

- Fit 40; Cal 100; `G=N_eff-140`.
- `k=min(30,floor(G/14),anomaly_cap)`.
- Stream normal = `9k`; stream anomaly=`k`; evaluation normal=`min(150,G-9k)`; evaluation anomaly=`A_eff-k`; remaining normal clusters are reserve.

### Anomaly allocation cap (`OD-06`, owner-approved 28 December 2026)

Gemini M0.4.1's `A_eff-50` / `floor(0.35*A_eff)` branch is rejected because it jumps from 17 to 1 when `A_eff` changes from 50 to 51. **Owner-approved continuous rule (`OD-06`):** `anomaly_cap = max(0, A_eff - 50)` for every `A_eff`. The stream anomaly count `k` is bounded by `anomaly_cap`, `k_max`, and the normal-pool bound `floor(G/d)` (`d=15` Tier A; `d=14` capsules), preserving 50 anomaly clusters for Eval wherever feasible. If `A_eff <= 50`, `k = 0` and the resulting allocation is flagged insufficient/ineligible rather than silently substituting another category or reducing Eval after examining results.

### Eligibility flags

Flag lower precision if Eval_N <120, Eval_A <50, k<=16, k=0 or required partitions cannot be filled. Record the reason and keep the category only under a predeclared rule. Do not substitute categories after model results.

## 7. Mask and image preprocessing audit

- Image and mask must be paired and use one deterministic geometry.
- Inspect EXIF orientation; if applying EXIF transpose, apply a consistent transform to image and mask coordinates.
- Proposed VisA pipeline is custom no-padding geometry, not canonical PatchCore resize-256/center-crop-224: apply EXIF transpose consistently; grayscale replicate to RGB; reject/adjudicate non-opaque alpha or unsupported modes; short side 224; long side `16 * floor((224 * long_side / short_side) / 16 + 0.5)`; Pillow bilinear resize; float32 `[0,1]`; ImageNet normalization.
- Exact target-size rounding and image mode exceptions must be frozen.
- Masks convert to grayscale, threshold `>0`, then resize with a predeclared mask interpolation method.
- Nearest-neighbour can erase tiny defects during downsampling. Any-positive area pooling can preserve tiny regions but expands positive support. The method must be selected once for the whole dataset/category before evaluation; do not switch per image based on observed result.
- Audit and report empty masks, near-empty masks and transformed positive area.

## 8. Patch-to-mask telemetry

Patch-to-mask mapping is a geometric diagnostic, not the neural network's true receptive field. A layer2 location is nominally associated with an 8×8 stride cell on the resized canvas, but CNN receptive fields and 3×3 neighbourhood embedding mix information beyond that cell.

Report at least:
- nominal grid-cell overlap (any positive mask pixel in the corresponding 8×8 cell);
- positive fraction in the cell;
- a separately labelled 3×3 grid-neighbourhood overlap proxy if retained.

“Off-mask” does not mean defect-free feature content. “On-mask” does not mean the vector represents only defect pixels. Never treat these proxies as exact causal attribution.

## 9. Data partition leakage prevention

- No duplicate cluster spans partitions.
- No Eval image, mask, label or metric can affect model memory, threshold, epsilon, candidate gate, parameter selection or pilot decisions.
- Calibration uses normal Cal only, and Cal does not overlap Fit or Stream/Eval.
- Pilot categories are distinct from confirmatory categories.
- Keep a signed/hashed split manifest and never regenerate it casually.
- Any split change requires owner approval, new manifest version and documented reason before looking at affected evaluation results.

## 10. Stage 5 data-audit report

Report raw counts, unique exact files, decoded duplicates, similarity candidates, verified clusters, cross-label exclusions, retained representatives, effective normal/anomaly counts, subtype counts, partition counts and lower-precision flags. Publish the count arithmetic and checksum manifests without distributing source data.
