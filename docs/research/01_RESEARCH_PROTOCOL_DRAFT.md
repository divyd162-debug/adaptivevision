# Research Protocol — Draft for Final Owner Review

**Version basis:** M0.4 + Gemini M0.4.1 + Claude freeze audit + independent cross-audit + owner decisions & quarantine audit reconciliation (28 December 2026)  
**Status:** DRAFT / NOT FROZEN  
**Date:** 28 December 2026

> This is the current consolidated working specification. Owner-approved decisions recorded on 28 December 2026 (`OD-02`, `OD-04`, `OD-05`, `OD-06`, `OD-07`, `OD-10`, `OD-18`, `OD-23`, support-patch disposal, and canonical matching) are tracked in [`docs/governance/01_DECISION_REGISTER.md`](../governance/01_DECISION_REGISTER.md). Unresolved decisions remain open; **the protocol is not frozen and no implementation is authorized.** Operational step order, matching, capacity bounds, horizon semantics, and estimator details have a single canonical source of truth in [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md).

## 1. Research question

With a frozen PatchCore detector whose normal memory is built from a small initial sample (`N_fit = 20` primary; `N_fit = 40` sensitivity), an observable FIFO alarm-driven review queue and simulated asymmetric image-level reviewer errors, how much do defect-to-normal feedback errors degrade held-out anomaly detection and localization under immediate memory admission, and does novelty-gated quarantine requiring corroboration across distinct deduplication-defined source clusters reduce that damage without giving up useful adaptation under correct feedback?

The phrase **small-bank/cold-start setting** is operational. It does not assert that coverage limitation has been independently proven for every selected category.

## 2. Empirical positioning

Abbas et al. (2026) already study training-free human-in-the-loop PatchCore memory correction, novelty-gated insertion and small initial banks. AdaptiveVision must not claim that cold-start memory correction, human-guided memory updates or novelty gating are new. The proposed empirical difference is the study of false-normal reviewer errors under a strictly observable alarm-driven FIFO queue, plus a patch-level quarantine safeguard compared against immediate admission. See `02_LITERATURE_POSITIONING.md`.

## 3. Core design

- Frozen feature extractor: WideResNet50-2, explicit ImageNet `IMAGENET1K_V1` checkpoint.
- PatchCore-style embeddings from `layer2` and `layer3`.
- Patch extraction: `patchsize=3`, `patchstride=1`, with upstream-compatible feature-map processing.
- Embedding dimensions: `pretrain_embed_dimension=1024`, `target_embed_dimension=1024`.
- Approximate greedy coreset: 10%, subject to exact upstream sampler configuration and seed control.
- Anomaly scoring: AN-1 (one nearest neighbour), squared Euclidean distance, image score maximum patch score.
- Backbone weights remain frozen during all adaptation.
- Initial memory `M0` remains immutable. Adaptation appends to `M_dyn`; no eviction is planned in the core experiment.

The precise upstream commit and full checkpoint checksum must be established locally and recorded before implementation validation.

## 4. Dataset and category plan

Primary dataset: VisA. Candidate confirmatory categories: `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle`. `pcb3` is excluded provisionally pending a reproducible duplicate audit. Pilot categories must be selected from other VisA categories and fixed before pilot outcomes are inspected.

The VisA public registry reports 10,821 images (9,621 normal and 1,200 anomalous) across 12 categories with image- and pixel-level annotations and CC BY 4.0. These are public dataset totals, not verified effective independent cluster counts. [Source: VisA registry](https://registry.opendata.aws/visa/).

All allocation formulas operate on verified effective deduplication-defined cluster counts `N_eff` and `A_eff` after duplicate clustering and cross-label adjudication. Raw sample counts must never be presented as independent sample counts. Cluster deduplication does not prove physical-specimen or statistical independence.

## 5. Partitions

- **Fit:** normal clusters used to construct the initial memory. Fit-20 is nested in Fit-40 by prefix ordering.
- **Cal:** disjoint normal clusters for image/patch thresholds and calibration-only quantities.
- **Stream_N / Stream_A:** normal and anomalous clusters in the online simulation stream. Intended anomaly prevalence is exactly 10% through 9 normal images per 1 anomaly image, where allocation permits.
- **Eval_N / Eval_A:** untouched held-out evaluation clusters.
- **Reserve:** unused disjoint clusters retained for documented purposes; never silently consumed to rescue an experiment after results are viewed.

No source duplicate cluster may cross partitions. Cross-label verified duplicate clusters are excluded from every partition and reported.

### 5.1 Provisional allocation rules

**Tier A categories:** `pcb1`, `pcb2`, `pcb4`, `candle`.

- Fit = 40 (Fit-20 is first 20 by deterministic cluster order).
- Cal = `min(150, max(100, N_eff - 640))`, provided `N_eff >= 140`.
- `G = N_eff - 40 - Cal`.
- `k_max = 40`; `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(240, G - 9k)`; `Eval_A = A_eff - k`; reserve is the remaining normal clusters.

**Capsules:** Fit = 40; Cal = 100; `G = N_eff - 140`; `k_max=30`; `Stream_N=9k`; `Stream_A=k`; `Eval_N=min(150,G-9k)`; `Eval_A=A_eff-k`; reserve is the remaining normal clusters.

**Owner-approved anomaly cap (`OD-06`, 28 December 2026):** `anomaly_cap = max(0, A_eff - 50)` for every `A_eff`, then `k = min(k_max, floor(G/d), anomaly_cap)`, with `d=15` for Tier A and `d=14` for capsules. This replaces Gemini M0.4.1's discontinuous branch (`A_eff-50` for `A_eff>50`, else `floor(0.35 A_eff)`, which jumped `17 -> 1` at 50/51) and preserves 50 anomaly clusters for Eval wherever feasible. If `A_eff <= 50`, `k = 0` and the category is flagged insufficient/ineligible rather than silently substituting another category or reducing Eval after examining results.

| A_eff | anomaly_cap | Tier A k (if G supports 40) | Tier A Eval_A | Capsules k (if G supports 30) | Capsules Eval_A |
|---:|---:|---:|---:|---:|---:|
| 49 | 0 | 0 | 49 | 0 | 49 |
| 50 | 0 | 0 | 50 | 0 | 50 |
| 51 | 1 | 1 | 50 | 1 | 50 |
| 70 | 20 | 20 | 50 | 20 | 50 |
| 100 | 50 | 40 | 60 | 30 | 70 |

These examples assume the normal-pool bound does not further reduce k. Categories with `k<=16` or `k=0` are lower precision/ineligible under the proposed main-study rule.

Eligibility and lower-precision flags must be computed deterministically. At minimum flag a category as lower precision if `Eval_N < 120`, `Eval_A < 50`, `k <= 16`, `k=0`, or any partition cannot be filled. Do not switch categories after observing model performance.

## 6. Duplicate audit and cluster identity

- Exact SHA-256 of raw files and decoded RGB pixel arrays.
- Candidate retrieval using perceptual hash/dHash and global visual similarity.
- Deep feature similarity may use an isolated Torch-only pass; no partition assignments may be made before candidate review is complete.
- Verify candidates using aligned residual/difference analysis and stratified manual review.
- Use complete-linkage or diameter-bounded grouping, not unconstrained single-linkage chaining (**owner-approved `OD-18`, 28 December 2026**).
- Cross-label clusters containing both normal and anomaly labels are excluded and reported.
- Retain one canonical representative per verified duplicate cluster in modelling partitions, selected as the lexicographically smallest POSIX relative path (**owner-approved `OD-07`, 28 December 2026**). Retain all excluded members in the audit manifest.
- Deduplication does not guarantee removal of all same-specimen, pose/lighting, or batch correlation; never describe clusters as physically or statistically independent observations.

Stable cluster identity must be independent of split assignment. Canonically serialize category plus sorted member relative paths (UTF-8, POSIX separators, compact JSON, sorted keys), hash with SHA-256, and use the resulting cluster ID for ordering with fixed `split_seed=0` (**owner-approved `OD-10`, 28 December 2026**), keeping Fit/Cal/Stream/Eval cluster membership fixed and Fit-20 as a nested prefix/subset of Fit-40. Other experimental seeds may control stream ordering, reviewer draws, and coreset randomness. Never include the eventual partition label in the identity hash.

## 7. PatchCore baseline and preprocessing

- WideResNet50-2 with explicit `IMAGENET1K_V1` weights; record weight SHA-256.
- Feature layers: `layer2`, `layer3`.
- Upstream PatchCore processing must be inspected at a pinned 40-character commit. Record hashes of relevant source files.
- Patch extraction is 3×3, stride 1. Upstream layer3 patch grid is resized to layer2 patch grid before feature aggregation; verify exact interpolation and `align_corners` behaviour from pinned source.
- Each layer undergoes its configured embedding mapping; final aggregation produces 1024-D embeddings. Verify dimensions using tests; do not reimplement from prose alone.
- No L2 normalization unless upstream code demonstrably applies it.
- Image anomaly score = maximum AN-1 patch squared-L2 score. Verify no unintended square-root conversion.
- Pixel anomaly map is upsampled to the input canvas and smoothed using the specified Gaussian sigma 4; verify exact implementation and boundary defaults.

**VisA preprocessing proposal is a project-specific no-padding, aspect-ratio-preserving canvas, not the canonical PatchCore/MVTec resize-256 then center-crop-224 recipe. MVTec parity checks must use their own documented 256-to-224 center-crop path and must not be conflated with the VisA main study.**

**Preprocessing details still requiring one canonical binding specification:** target geometry calculation; image mode policy; alpha policy; EXIF policy; mask interpolation policy; normalization; interpolation implementation; anti-alias behaviour; rounding; and exact pixel-map geometry. Current working proposal: apply `PIL.ImageOps.exif_transpose` consistently to image/mask orientation; grayscale images are replicated to RGB; reject/adjudicate non-opaque alpha and unsupported modes rather than silently composite; short side 224; long side `16 * floor((224 * long_side / short_side) / 16 + 0.5)`; Pillow bilinear; float32 `[0,1]`; ImageNet mean/std. Use the same geometry for image and mask. The mask rule must be owner-approved before Stage 5.

## 8. Calibration and thresholds

Use only disjoint normal Cal clusters. For each calibration image, compute its maximum patch score against immutable `M0`; sort ascending as `s_(1) ... s_(n)`.

Proposed empirical quantiles use NumPy `quantile(..., method="higher")`:

- `tau0 = quantile(scores, 0.90, method="higher")`.
- `tau_patch = quantile(scores, 0.80, method="higher")`.
- Alarm when current-memory image score `s_t(x) > tau0`.
- Patch passes novelty gate when `d²(p,M0) > tau_patch`.
- Quarantine match when `d²(p,q.p) <= epsilon_corr`.

For n=150, method `higher` gives the 136th ordered value at q=.90 and the 121st at q=.80. For n=100, it gives the 91st and 81st respectively. Equality does not trigger alarm or gate. Report ties at both thresholds.

Because `tau_patch <= tau0`, memory is append-only, and image scoring is maximum patch score, any alarm under `M_t` has at least one patch whose distance against immutable `M0` exceeds `tau_patch`. This guarantees at least one gated patch exists, not that it overlaps a ground-truth defect.

Finite-sample calibration uncertainty must be reported. Do not call q=.90 a universal or guaranteed 10% deployment FPR.

## 9. Stream and human-review simulation

- Stream is processed in a predeclared deterministic order.
- Only detector alarms enter the review queue; no ground-truth-based queue selection is allowed.
- FIFO queue; review budget B=30 reviewed alarms per run.
- Budget decrements on every reviewed alarm regardless of reviewer label.
- If stream exhaustion occurs before B reviews, report actual `B_used`; do not synthesize reviews.
- Review noise applies to reviewed items only, with potential draws generated deterministically by category, seed, image/cluster identity and error type.
- `eta_D_to_N = P(reviewer labels Normal | true Defect)`.
- `eta_N_to_D = P(reviewer labels Defect | true Normal)`.
- Main noise grid: `(0,0)`, `(0,10)`, `(15,10)`, `(30,10)` percent. Pilot-only positive control: `(100,10)`.
- Use common random numbers for comparable image/error opportunities. Potential error draws may be nested; realized reviewed errors in closed loop need not be nested because arm queues diverge.

Primary queue mode is closed-loop per arm. **Owner-approved review-service timing (`OD-23`, 28 December 2026):** immediate sequential review in the primary experiment — score each stream image in order; when it alarms and review budget remains, enqueue and immediately review it FIFO (completing policy updates) before scoring the next image; after `B=30` reviews, continue scoring the remaining stream without further reviews or TTL advancement. Delayed-review backlog is excluded from the primary study. See [`02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §7 and §10 for the canonical step order. Common-queue replay is a diagnostic using a shared reference alarm sequence and identical reviewed labels/candidates where defined; it does not replace closed-loop operational results.

## 10. Four adaptation arms

Every reviewed image receives a reviewer label. If the reviewer says defective, no candidate patches are admitted; quarantine TTL still advances by one reviewed step.

For an alarmed image reviewed as normal, apply **rank-then-gate** against immutable `M0` (canonical: [`02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §5): rank all patches descending by squared-L2 distance `d²(p, M0)`, tie-breaking ascending by zero-based `patch_idx`; take at most 30 (`top30`); then for Arms C/D filter strictly by `d²(p, M0) > tau_patch` (`gated_top30`).

- **A — Frozen:** no memory changes.
- **B — Ungated immediate:** add all `top30` patches immediately.
- **C — Gated immediate:** add only `gated_top30` patches (`d²(p, M0) > tau_patch`).
- **D — Gated quarantine:** hold the same `gated_top30` patches in quarantine; promote the original quarantined FP32 vector only after distinct deduplication-defined source-cluster support reaches quorum `m` within `TTL=15` subsequent reviewed alarms.

Always log whether candidates are already close to `M_dyn`; duplicate-admission/deduplication policy remains to be specified. Do not silently deduplicate or suppress updates.

## 11. Quarantine algorithm (canonical rules in `02_ALGORITHM_SPECIFICATION.md`)

The **single canonical specification** for quarantine state, the 11-step matching procedure, immediate support-patch disposal, per-review step order, TTL freeze, `Qmax=450` / `Kmax=900` proof, remaining horizon `E(r0) = min(15, B_used - r0)`, geometric vs assignment-realized support diagnostics, and state invariants is [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §§9–12. Summary of owner-approved parameters (28 December 2026):

- **Quorum (`OD-04`):** primary `m=2` (two additional distinct supporting deduplication-defined source clusters beyond origin; three clusters total); sensitivity `m=1` (one additional; two clusters total). `m=2` is a **stricter corroboration requirement**, not statistical independence and not a guarantee against false promotion; recurring defect subtypes can still corroborate.
- **TTL (`OD-05`):** primary `TTL=15` subsequent reviewed alarms. Origin review `r0` does not count; every subsequent reviewed alarm (including defects) advances TTL; matching/promotion precede expiry on the final eligible step (`r0+15`); unreviewed post-budget alarms do not advance TTL; active entries at budget/stream end remain `pending` (right-censored), not `expired`.
- **Support-patch disposal & canonical matching:** only reviewer-normal incoming images supply support, restricted to `gated_top30`. Ineligible pairs are pre-filtered without blocking a patch from matching other entries; eligible pairs sort `(distance, entry_id, input_patch_idx)`; greedy assignment enforces one vote per cluster per entry (with inline re-check) and one entry per incoming patch; every assigned support patch is **immediately consumed and discarded** regardless of supported-entry fate (`promoted`, `expired`, or `pending`). Unmatched `gated_top30` patches may insert new entries after matching, promotion, and expiry so new entries cannot self-support.
- **Capacity & horizon:** `Qmax=450` concurrent pending entries (holds because expiry precedes insertion); `Kmax=900` cumulative entries created over `B <= 30` reviews (not patch-entry comparisons, which can reach `13,500`). For `r0 = B_used - 1`, `E(r0) = 1` (impossible for `m=2`); for `r0 = B_used`, `E(r0) = 0` (impossible for `m=1,2`).
- **Support diagnostics:** report **geometric support opportunity count** (distinct non-origin clusters within TTL having a reviewer-normal alarm and ≥1 `gated_top30` patch within `epsilon_corr`, ignoring 1-to-1 competition) separately from **assignment-realized support count** (actual winning votes under greedy matching).

## 12. Epsilon calibration (`OD-02`, owner-approved 28 December 2026)

- **Owner-approved `alpha_sup` settings:** primary `alpha_sup=0.20`; sensitivity `0.30` and `0.50`.
- **Exact estimator, eligible pool, order statistic (`np.quantile(..., method="higher")`), aggregation order (`median` within cluster, then `median` across clusters), FP32 cast, and deterministic tie behaviour:** canonically specified in [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §4b. *(Standalone confirmation of estimator form `OD-01` remains pending freeze confirmation.)*
- **Mandatory limitations:** this is a normal-only calibration similarity quantile, **not** an operational support/promotion probability and **not** a defect false-promotion probability. The emitting pool is small (~29 Tier A / ~19 Capsules assuming no ties) and differs from the operational alarm queue and greedy matching competition. Normal-only Cal cannot estimate false corroboration among recurring real defects.
- **Unresolved fallback (`OD-03`):** minimum stability trigger and fallback value when normal-only Cal cannot produce a valid estimator value remain owner decisions (candidate proposal: `0.50 * tau_patch` primary fallback, `0.25` and `0.75 * tau_patch` sensitivities only, never chosen by Eval; flagged categories reported separately).

## 13. Pilot and confirmatory separation

Pilot on two VisA categories outside the five confirmatory categories. Candidate pool: `cashew`, `chewinggum`, `fryum`, `macaroni1`, `macaroni2`, `pipe_fryum`. Selection must be fixed after integrity audit and before pilot outcomes. If only two categories are available or have sufficient clusters, record the reason; do not substitute after observing performance.

Pilot proposal: 3 seeds, arms B/C/D plus frozen baseline, noise grid including positive control, two queue modes; Fit-20 primary gates, Fit-40 sensitivity only. Exact simulation cell arithmetic is in the evaluation document.

Gates G1–G3 are provisional. Pilot G2 uses common-queue replay with the paired poisoning-specific comparison `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP difference `PixelAP_B(100%,10%) - PixelAP_B(0%,10%)`), with identical reviewed input images and deterministic paired random draws, replacing any confounded Arm B versus Frozen Arm A comparison; closed-loop results are retained as operational diagnostics. G2 numerical thresholds (`AUROC` drop `>= 0.020` / `Pi(100) <= -0.020` or `Pixel AP` drop `>= 0.030`, plus at least one on-mask-proxy poison admission) remain provisional and unapproved (`OD-09`). Required G2 telemetry covers realized false-normal reviews, on-mask and off-mask admission proxies, image AUROC and Pixel AP, and category-seed block results. Before running pilot, specify category-seed block aggregation, denominator definitions, zero-denominator handling, and queue mode for G1/G3 (`OD-09`). A failed gate means stop and diagnose; it does not permit silent parameter tuning against confirmatory Eval.

Confirmatory five-category data must remain untouched during pilot parameter adjustment. If pilot data inform any change to algorithm parameters, pilot categories remain excluded from confirmatory analysis.

## 14. Primary and secondary hypotheses

- **H1 — Poisoning harm:** Under Arm B, increasing `eta_D_to_N` from 0 to 30% at fixed `eta_N_to_D=10%` reduces held-out AUROC. Use `Pi(eta)=AUROC_B(eta,10)-AUROC_B(0,10)`. Report both closed-loop operational and common-queue diagnostic versions. Include realized on-mask and off-mask admission dose.
- **H2 — Safeguard policy:** Arm D outperforms Arm B at `(30,10)` on closed-loop AUROC, subject to anti-freeze/non-degenerate adaptation checks. Do not claim `m=2` prevents poisoning: recurring defective patterns can still corroborate if they produce enough distinct matching deduplication-defined clusters within `TTL=15`.
- **H3 — Quarantine vs gated immediate:** D versus C is reported as a policy contrast; closed-loop D−C includes queue-exposure changes and is not a pure quarantine-only causal effect. Common-queue D−C is a controlled timing/admission-policy comparison but still includes reduced/delayed admission volume.
- **H4 — Clean-feedback utility:** Under clean feedback, Arm D should admit a non-degenerate number of legitimate normal patterns and not materially underperform frozen A. Exact threshold and denominator are owner decisions.

The pilot G2 positive control at `(100%,10%)` tests whether the current setup can expose a poisoning mechanism using common-queue replay and the paired comparator `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (plus paired Pixel AP delta), not Arm B versus Frozen Arm A, with identical reviewed input images and deterministic paired random draws; closed-loop results are retained as operational diagnostics, and numerical thresholds remain provisional (`OD-09`). Failure of G2 means this setup did not demonstrate poisoning under the pilot conditions; it does not disprove the general possibility of memory poisoning.

## 15. End-of-stream evaluation

For each run, evaluate the held-out Eval set after the stream and adaptation process ends, using the final memory state for that arm. Eval never enters review queues, memory updates, epsilon selection, threshold selection or pilot tuning. Report image and pixel metrics separately.

## 16. Freeze blockers

The protocol cannot be frozen until the remaining unresolved items in [`docs/governance/01_DECISION_REGISTER.md`](../governance/01_DECISION_REGISTER.md) are resolved, at minimum: `OD-01` formal estimator confirmation; `OD-03` epsilon fallback; `OD-08` pilot categories; `OD-09` pilot G1/G3 definitions, G2 approval, denominators, zero-denominator handling, and block aggregation; `OD-11`/`OD-12`/`OD-19` preprocessing/mask policy; `OD-13`/`OD-14`/`OD-15` Fit-size confirmation, seed count, and wall-clock budget; `OD-16`/`OD-17` primary aggregation and success/anti-freeze rule; and `OD-21` AU-PRO disposition. *(Already owner-approved on 28 December 2026: `OD-02`, `OD-04`, `OD-05`, `OD-06`, `OD-07`, `OD-10`, `OD-18`, `OD-23`, support-patch disposal, and canonical matching.)*
