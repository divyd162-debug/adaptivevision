# Dataset Acquisition, Integrity, Deduplication and Split Protocol

**Status:** Pre-data protocol (`protocol-v0.9-pre-data` candidate, 28 December 2026). Data acquisition and `S3` local audit have not yet run. Owner-approved decisions (`OD-06`, `OD-07`, `OD-10`, `OD-18`) are incorporated; `OD-08`, `OD-11`, `OD-19`, and `OD-26` checkpoints/thresholds are **procedure-locked** awaiting `S3` evidence and finalization at `S4` (`protocol-v0.95-split-locked`). **The protocol is not yet frozen.**

## 1. Dataset source, intended scope, and category-coverage disclosure

Primary dataset: [Visual Anomaly (VisA)](https://registry.opendata.aws/visa/). AWS Open Data lists 10,821 images (9,621 normal, 1,200 anomalous) in 12 categories, with image- and pixel-level annotations and listed CC BY 4.0. These are public archive totals — **never** substitute them for verified post-dedup `N_eff`/`A_eff` counts.

Official Spot-Diff taxonomy groups VisA into 4 complex-structure PCB (`pcb1`–`pcb4`), 4 multiple-instance (`capsules`, `candle`, `macaroni1`, `macaroni2`), and 4 single-instance (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`) categories.

- **Five proposed confirmatory categories:** `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle` (unchanged for this protocol version; `pcb3` provisionally excluded pending reproducible `S3` duplicate audit).
- **Mandatory coverage disclosure:** these five categories cover **3 complex-structure PCB** and **2 multiple-instance** products and provide **zero single-instance category coverage**. All generalization claims must be scoped accordingly. Never silently replace a confirmatory category.
- **Pilot candidate pool (disjoint from confirmatory):** 4 single-instance (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`) and 2 multiple-instance (`macaroni1`, `macaroni2`). **No pilot category names are selected in S0**; selection occurs at `S4` under the counts-only Option P-1 procedure (§6.4).

MVTec AD is an optional limited baseline parity check (`OD-20`), using its own separate `256→224` center-crop path. MVTec AD2, ShiftBench, and RoboCook-TAD are excluded from mandatory dependencies.

## 2. Acquisition and legal controls (`S2` — download separately gated)

- Download only from the official documented dataset source after explicit download authorization.
- Record source URL, retrieval date, archive filename, archive SHA-256, extracted file count, and retrieved internal license metadata.
- Preserve dataset attribution/citation in outputs.
- Never commit the dataset, derived images, masks, descriptors, embeddings, feature caches, or temporary Pixel AP files to GitHub.
- Confirm actual dataset license and any terms before redistribution. VisA's listed CC BY 4.0 does not transfer to unrelated datasets or linked repositories.

## 3. Raw inventory (`S3`, Process A)

Create a machine-readable inventory with one row per image/mask pair:

- category, relative POSIX image path, and relative POSIX mask path;
- ground-truth class and subtype label (explicitly flagging multi-label defect rows if present in the CSV);
- file size and raw byte SHA-256;
- decoded RGB SHA-256 (deterministic decode/orientation);
- image width, height, channel/mode information;
- image/mask pairing status;
- EXIF orientation and color-profile metadata;
- mask positive-pixel count and dimensions;
- decode errors, alpha flags, unsupported modes, and anomalies.

Do not assume directory names, filename patterns, or label schemas without inspecting the retrieved archive.

## 4. Duplicate detection and clustering procedure (`OD-07`, `OD-18`, `OD-26`)

Exact byte/RGB deduplication is deterministic; near-duplicate grouping follows the **procedure-locked `OD-26` specification** (companion to owner-approved `OD-18`). **No unvalidated numeric similarity threshold is invented in S0.** Exact descriptor model/checkpoint/hash, calibrated similarity bands, and manual adjudication evidence must be recorded in `S3` before `S4` partition assignment.

1. **Exact file duplicate (Process A):** SHA-256 of original bytes.
2. **Decoded-pixel duplicate (Process A):** deterministic decode/orientation policy and SHA-256 of canonical decoded pixel array.
3. **Perceptual retrieval (Process A):** pHash/dHash candidate retrieval with logged scores.
4. **Independent global-descriptor pass (`Process B-dup`, `S3`):** must be **independent of the PatchCore detector feature/memory pipeline** (no dependence on `S4` splits, `S5` upstream commit, or `S6` `layer2+layer3` extraction). Pin an exact pretrained global descriptor model/checkpoint and SHA-256 before `S3` runs. Discard disposable descriptor arrays after `S4` manifests are signed.
5. **Label-blind similarity-band calibration (`S3`):** calibrate candidate similarity bands (auto-merge, manual-adjudication, auto-reject) using a label-blind duplicate-adjudication sample stratified across similarity deciles — **never** detector scores or Eval performance.
6. **Residual verification & manual adjudication:** inspect aligned difference/residual images, visual evidence (contact sheets), and local structure to separate **same-specimen views** (shifted pose/lighting/crop of one physical item) from **different physical products sharing a template** (e.g., distinct PCBs of the same layout — must not be over-merged). Record raw similarity, aligned residuals, visual evidence, reviewer ID, manual decision, and rationale.
7. **Explicit `must-link` / `cannot-link` decisions:** every adjudicated pair records an explicit verdict:
   - **`cannot-link`:** hard constraint; **cannot be merged** under any circumstance.
   - **`must-link`:** verified same-specimen/duplicate pair. If a `must-link` pair conflicts with the complete-linkage diameter constraint or produces contradictory/transitive evidence with a `cannot-link` pair, **escalate and record** a manual adjudication conflict record for owner resolution before `S4` signing — **never** automatically override or silently expand the diameter threshold.
8. **Deterministic complete-linkage clustering (`OD-18`, `OD-26`):** initialize singleton clusters sorted ascending by `image_id`. Merge cluster pair `(A, B)` **only** when every cross-cluster pair `(a in A, b in B)` satisfies the complete-linkage diameter constraint and zero `cannot-link` constraints are violated. Select the eligible merge with the **smallest complete-linkage distance first**, breaking exact ties deterministically by the minimum canonical image IDs `(min_image_id(A), min_image_id(B))` with `min_image_id(A) < min_image_id(B)`.
9. **Cross-label exclusion:** if a verified duplicate cluster contains both normal and anomaly labels, **exclude the entire cluster from all modelling partitions** (Fit, Cal, Stream, Eval, Reserve) and report all member paths and labels. Never silently relabel. Cross-subtype duplicate anomalies must be manually adjudicated rather than silently picking one subtype.
10. **Canonical representative (`OD-07`, owner-approved 28 Dec 2026):** retain one canonical representative per verified duplicate cluster in modelling partitions, chosen as the **lexicographically smallest POSIX relative path**. Retain all excluded members permanently in the audit manifest.

Deduplication produces **deduplication-defined source clusters** — it does **not** prove physical-specimen independence or statistical independence (pose/lighting-shifted repeats or correlated batch variation may remain separate clusters).

## 5. Stable cluster identity and deterministic ordering (`OD-10`)

For each cluster:

- Sort all member POSIX relative paths (UTF-8, forward slashes).
- Canonically serialize `{category, members}` using UTF-8 JSON, sorted keys, compact separators `(",", ":")`, `ensure_ascii=True`.
- `cluster_id = SHA256(canonical_payload).hexdigest()`.
- `order_key = SHA256("order_v1|" + str(split_seed) + "|" + cluster_id).hexdigest()`.

Neither hash contains the eventual partition label. Sort clusters by `order_key`. Under **owner-approved `OD-10` (28 December 2026)**, `split_seed = 0` is fixed for all experimental runs so Fit/Cal/Stream/Eval cluster memberships remain fixed and paired Eval cluster resampling (`OD-28`) is preserved. `Fit-20` is the exact first-20 nested prefix of `Fit-40`. Other experimental seeds govern stream order, reviewer draws, and coreset randomness.

For anomalies, stratify by verified defect subtype when metadata is reliable using largest-remainder allocation with deterministic tie-break by canonical subtype string. If `S3` reveals multi-label defect rows, lock the canonical single-key assignment rule (preserving the full multi-label set in metadata) before `S4` manifest signing.

## 6. Allocation rules, continuous anomaly cap (`OD-06`), and pilot Option P-1 (`OD-08`)

All allocation formulas operate strictly on verified post-dedup **deduplication-defined source cluster counts** `N_eff` and `A_eff` — **never** raw archive counts.

### 6.1 Confirmatory Tier A (`pcb1`, `pcb2`, `pcb4`, `candle`)
- Guard: `N_eff >= 140`.
- `Fit = 40` (`Fit-20` prefix); `Cal = min(150, max(100, N_eff - 640))`.
- `G = N_eff - 40 - Cal`.
- `k = min(40, floor(G / 15), anomaly_cap)`.
- `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(240, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.

### 6.2 Confirmatory Capsules (`capsules`)
- **Guard (added in S0):** **`N_eff >= 140`** (prevents negative `G`).
- `Fit = 40` (`Fit-20` prefix); `Cal = 100`.
- `G = N_eff - 140`.
- `k = min(30, floor(G / 14), anomaly_cap)`.
- `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(150, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.

### 6.3 Continuous anomaly allocation cap (`OD-06`, owner-approved 28 Dec 2026)
Rejecting the old discontinuous `50/51` branch (`17 -> 1`), the continuous rule is:

`anomaly_cap = max(0, A_eff - 50)` for every `A_eff`,

with `k = min(k_max, floor(G / d), anomaly_cap)` (`d = 15` Tier A; `d = 14` Capsules), preserving 50 anomaly clusters for Eval wherever feasible. If `A_eff <= 50`, `k = 0` and the category is flagged insufficient/ineligible rather than silently substituted or shrinking Eval post-hoc.

### 6.4 Pilot allocation and Option P-1 counts-only selection (`OD-08`, procedure-locked 28 Dec 2026)

Select **two** disjoint pilot categories from the six non-confirmatory VisA candidates **at `S4` using `S3` counts only** (`N_eff`, `A_eff`, subtype/multi-label counts, cross-label exclusions, and mask-survival counts). Never substitute raw archive counts for effective counts and never inspect model scores.

- **Single-instance candidates** (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`):
  `Fit = 40` (`Fit-20` prefix); `Cal = 100`; `G = N_eff - 140`; `k = min(30, floor(G / 14), max(0, A_eff - 50))`; `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(150, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.
- **Multiple-instance candidates** (`macaroni1`, `macaroni2`):
  Tier A formula: `Fit = 40` (`Fit-20` prefix); `Cal = min(150, max(100, N_eff - 640))`; `G = N_eff - 40 - Cal`; `k = min(40, floor(G / 15), max(0, A_eff - 50))`; `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(240, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.
- **Hard eligibility floors (all required):** `N_eff >= 140`, `A_eff > 50`, `k >= 17`, `Eval_N >= 120`, `Eval_A >= 50`, and `Reserve >= 0`.
- **Option P-1 diversity selection rule:** select **1 eligible single-instance** candidate and **1 eligible multiple-instance** candidate. Within each stratum, choose the eligible category maximizing `k`, then `A_eff`, then `N_eff`, breaking ties by **ascending lexical category name**.
- **Fallback / block rule:** if one stratum has zero eligible candidates, choose the top two eligible candidates from the other stratum **only** if both satisfy every hard floor, and explicitly record the lost diversity before `S9`. If fewer than two candidates satisfy all floors, **block the pilot**. Never lower floors or substitute categories after viewing detector results.

### 6.5 Eligibility and lower-precision flags (confirmatory)
Flag deterministically if `N_eff < 140`, `Eval_N < 120`, `Eval_A < 50`, `k <= 16`, `k == 0`, `Reserve < 0`, or any required partition cannot be filled. Record the reason; never substitute categories after observing model results.

## 7. Image and mask preprocessing audit (`OD-11`, `OD-19`, procedure-locked)

**Procedure-locked awaiting `S3` inspection (finalized at `S4`, `protocol-v0.95-split-locked`):**

- **Fail-closed image policy (`OD-19`):** no silent mode conversions, non-opaque alpha compositing, or unsupported-mode coercion. Inspect real VisA image modes, EXIF tags, alpha channels, and dimensions in `S3` before finalizing exceptions and the exact preprocessing manifest at `S4`.
- **Proposed VisA geometry (custom no-padding, distinct from canonical MVTec `256→224` center-crop parity path):** apply `PIL.ImageOps.exif_transpose` consistently to image and mask; replicate grayscale `L` to RGB; reject/adjudicate non-opaque alpha and unsupported modes; short side `224`; long side `16 * floor((224 * long_side / short_side) / 16 + 0.5)`; Pillow bilinear resize; FP32 `[0, 1]`; ImageNet normalization.
- **Mask resize policy (`OD-11`):** convert mask to grayscale, threshold `> 0`, then resize using **one dataset/category-wide rule** (never switch per image based on model results). Recommend **any-positive area pooling** as primary small-defect-preserving rule, paired with a mandatory `S3` comparison against nearest-neighbour resize reporting empty-mask rates and positive-area dilation. Finalize at `S4` from `S3` mask statistics only.

## 8. Patch-to-mask spatial telemetry (`OD-12`, owner-approved 28 December 2026)

Always report all three measures together:

1. **Binary nominal `8×8` stride-cell mask overlap** (any positive mask pixel inside the nominal `8×8` cell).
2. **Positive-pixel fraction** within that `8×8` cell.
3. **Separately labelled `3×3` neighbourhood overlap sensitivity proxy.**

Explicitly state in all logs, tables, and reports that **none of these three measures is the CNN's true receptive field or exact causal attribution of a patch embedding**. “Off-mask” does not imply defect-free feature content, and “on-mask” does not mean pure defect signal.

## 9. Data partition leakage prevention

- Zero deduplication-defined source clusters span partitions.
- No Eval image, mask, label, or metric enters memory, thresholds, `epsilon_corr`, `OD-03`, `OD-08`, `OD-09`, `OD-11`, `OD-17`, `OD-19`, or `OD-26`.
- `Cal` is normal-only and disjoint from `Fit`, `Stream`, `Eval`, and `Reserve`.
- Pilot categories are strictly disjoint from the five confirmatory categories.
- Split manifests are hashed/signed at `S4` and never casually regenerated.

## 10. `S3`–`S4` data-audit report

Report raw archive counts, unique exact-byte files, decoded-RGB duplicates, pHash/dHash and `Process B-dup` candidates (with pinned descriptor checkpoint/hash and calibrated similarity bands), manual `must-link`/`cannot-link` adjudication records and conflict escalations, cross-label exclusions, retained canonical representatives, `N_eff`/`A_eff` (deduplication-defined source clusters), subtype and multi-label counts, `OD-11` mask comparison (empty rates & dilation), `OD-19` image modes/EXIF/alpha, `OD-08` Option P-1 selection arithmetic, partition counts, eligibility flags, and manifest SHA-256 hashes (without distributing source data).
