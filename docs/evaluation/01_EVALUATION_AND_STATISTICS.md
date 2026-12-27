# Evaluation Metrics, Estimands and Statistical Analysis

**Status:** Draft; final aggregation and decision rules require owner approval.

## 1. Evaluation timing

After each run completes its stream and adaptation, score Eval exactly as specified using the final memory state. Eval is not used for queue creation, feedback, parameter selection, threshold selection, epsilon choice, pilot adjustment or model selection. Report baseline and final-state diagnostics separately if both are retained; the confirmatory endpoint is the predeclared final-state endpoint.

## 2. Primary metric

Primary metric: image-level AUROC on Eval. This measures ranking of anomalous images above normal images and is not a fixed-threshold operational rate.

Proposed primary policy contrast at `(eta_D_to_N=30%, eta_N_to_D=10%)`, closed-loop queue:

`Delta_primary = mean_category( mean_seed( AUROC_D - AUROC_B ) )`

Give each of the five confirmatory categories equal weight. Also report all per-category and per-seed paired deltas; do not hide sign reversals behind a single average.

**Owner confirmation required:** primary aggregation should be equal-weight category mean of seed-averaged paired deltas; confirm whether a mean or median across categories is the final summary. Mean is proposed for the primary estimand, median/worst-category are descriptive robustness summaries.

## 3. Poisoning estimand

H1 must not be defined as B minus frozen A, because B−A combines clean adaptation benefit, harmful admissions and changed queue exposure.

Define:

`Pi(eta) = AUROC_B(eta,10%) - AUROC_B(0%,10%)`

for eta in {15%,30%} in the main study. The pilot-only G2 positive control uses the same paired poisoning-specific structure, `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP difference), not Arm B versus Frozen Arm A. Negative values indicate degradation associated with the increased defect-to-normal error rate relative to the `(0%,10%)` anchor.

Report both:
- closed-loop `Pi`: operational effect including feedback-induced changes in future alarms/reviews;
- common-queue `Pi`: diagnostic effect under a shared review sequence and controlled exposure.

Also report realized false-normal reviews and admitted feature dose (on-mask and off-mask spatial proxies) alongside each outcome. Potential random error draws may be nested; realized reviewed events need not be nested in closed-loop runs.

## 4. Policy contrasts and interpretation

| Contrast | Interpretation | Limitation |
|---|---|---|
| Closed-loop D−B | Operational effect of complete gated-quarantine policy vs ungated immediate admission | Combines gate, delay, quorum, admission volume and changed future queue exposure |
| Closed-loop D−C | Operational effect of quarantine policy vs gated immediate admission | Not a pure quarantine-only causal effect because queues can diverge |
| Common-queue C−B | Diagnostic effect of novelty gate on shared inputs | Does not represent operational queue feedback |
| Common-queue D−C | Controlled delayed/quarantined admission vs immediate gated admission on shared inputs | Still combines delay and reduced admitted volume; use admission-volume diagnostics |
| Closed-loop X−A | Net outcome of policy X relative to frozen detector | Does not isolate contamination harm from clean adaptation benefit |
| Common-queue B(eta,10)−B(0,10) | Feedback-error effect with fixed review sequence (`eta` in `{15%, 30%}` main; `100%` pilot G2 positive control) | Does not include operational queue feedback |

Always report D−C next to primary D−B. Never describe closed-loop D−C as a pure quarantine effect.

## 5. Secondary metrics

- Image Average Precision (AP).
- Pixel AP at the transformed evaluation canvas resolution.
- Pixel AUROC if reported, clearly distinguished from image AUROC.
- TPR at retrospective matched FPR values 5% and 10%.
- FPR at retrospective matched TPR values 90% and 95%.
- Fixed `tau0` operational FPR/TPR, reported separately.
- Optional AU-PRO only if integration limit, connectivity, normalization, image resolution and implementation are frozen before evaluation; otherwise omit.

### Retrospective matched operating points

Thresholds derived from Eval ROC curves are retrospective diagnostics, not deployment-calibrated thresholds. Proposed finite-sample conventions: for TPR at target FPR, choose the smallest observed threshold t for which the fraction of Eval-normal scores strictly greater than t is at most the target; for FPR at target TPR, choose the largest observed t for which the fraction of Eval-anomaly scores greater than or equal to t meets the target. Report ties, attainable rates and exact threshold values. Do not imply that these post-hoc thresholds can be used directly in production.

### Pixel metrics

Pixel AP pools evaluation pixels within each category according to a fixed rule, including normal-image all-zero masks. Specify how normal images contribute and how masks/heatmaps align. Do not compare transformed-canvas pixel AP with native-resolution metrics without qualification.

## 6. Operational and mechanism telemetry

Report per run:

- stream size and anomaly prevalence;
- alarm count and `B_used`;
- reviewed true-normal and true-defect counts;
- false-normal and false-defect reviewer events;
- candidates selected, gated and rejected;
- selected candidate mask-overlap proxies;
- immediate admissions and dynamic memory size;
- quarantine entries created, promoted, expired, and pending at budget/stream end (counts **and** fractions);
- expiries split by accumulated support votes (`0` vs `1` vote under `m=2`) and origin true label;
- promotions split by origin and supporting cluster ground-truth labels (offline-only, e.g., `(N,N)`, `(N,D)`, `(D,D)` for `m=2`);
- promotion delay (`promotion_step - step_added`) and inter-vote delays (`vote1 - step_added`, `vote2 - vote1`), reporting min/median/IQR/max and histograms;
- `geometric_support_opportunity_count` vs `assignment_realized_support_count` (never conflate geometric opportunity with operational support);
- consumed support patches whose supported entries later promoted, expired, or remained pending (isolating `m=2` lost partial-support cost);
- patch-competition losses, repeated `cluster_id` occurrences, ineligible-pair counts, and split-vote dilution (sibling entries from same `origin_image_id` holding partial votes from distinct supporting clusters without promoting);
- right-censored entries (`status=pending`) at the review-budget or stream boundary, stratified by remaining horizon `E(r0) = min(15, B_used - r0)` (explicitly flagging `r0 = B_used - 1` and `r0 = B_used`);
- dynamic memory growth (`|M_dyn|` over steps `1..B_used`, `|M_dyn| / |M0|`) and current/peak quarantine size (`|Q|` vs `Qmax=450`, cumulative created vs `Kmax=900`);
- contamination proxies split by origin/support labels (offline-only, spatial-proxy caveat);
- runtime, peak RSS/unified-memory observations, swap and disk use.

Counts are mandatory beside fractions. Arm C may remove low-distance background candidates, increasing an on-mask fraction even if the absolute on-mask count is unchanged or lower.

## 7. Uncertainty decomposition

### Level 1: Eval-cluster uncertainty conditional on fixed seeds

Use paired stratified cluster bootstrap: independently resample Eval normal clusters and Eval anomaly clusters within each category; reuse the same resampled cluster IDs across arms/noise conditions/seeds where split IDs are fixed. Compute paired arm deltas. The resulting 95% interval is conditional on the realized seed set and the selected five categories. It is not total experiment uncertainty.

### Level 2: Between-seed variation

For each category and contrast, report all seed-level deltas, mean, sample SD, median, minimum and maximum. Seeds are repeated randomized runs on the same fixed data partitions, not independent datasets. Do not use the number of run cells as statistical sample size.

### Level 3: Cross-category scope

The five categories are purposively selected. The study does not establish population generalization to all industrial products. Report equal category weighting, category forest plots, sign consistency and worst-category results. Avoid confirmatory cross-category Wilcoxon claims with only five categories.

## 8. Hypothesis interpretation

- H1 supported if `Pi(30%)` is negative under predeclared primary analysis, with uncertainty and realized dose reported. A monotone dose-response is a secondary pattern, not assumed.
- H2 supported only if primary `Delta_primary` is positive under its predeclared interval/rule (`OD-16`, `OD-17`) and the anti-freeze/non-degenerate adaptation criterion passes. **Do not claim `m=2` prevents poisoning:** `m=2` is a stricter corroboration requirement, and recurring defective patterns can still corroborate if they generate enough distinct matching deduplication-defined clusters within `TTL=15`.
- H3 is a diagnostic comparison of D vs C; interpret together with promotion/admission volumes, queue exposure and contamination counts.
- H4 assesses whether D retains legitimate adaptation under clean feedback. Exact admission floor and tolerated AUROC loss are owner decisions.

The pilot G2 positive control at `(100%,10%)` is a mechanism-exposure test using common-queue replay with identical reviewed input images and deterministic paired random draws. Replace any comparison against Frozen Arm A with the paired poisoning-specific comparator `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP difference `PixelAP_B(100%,10%) - PixelAP_B(0%,10%)`). Retain closed-loop results separately as operational diagnostics. Existing numerical proposed thresholds (`AUROC` drop `>= 0.020`, i.e., `Pi(100) <= -0.020`, or `Pixel AP` drop `>= 0.030`, plus at least one on-mask-proxy poison admission) remain provisional and unapproved (`OD-09`), as does category-seed block aggregation. Required telemetry: realized false-normal reviews; on-mask and off-mask admission proxies (counts alongside fractions); image AUROC and Pixel AP; and category-seed block results. Failure of G2 means this setup did not demonstrate poisoning under the pilot conditions; it does not disprove the general possibility of memory poisoning.

## 9. Pilot and main workload arithmetic

Pilot proposal: 2 pilot categories × 3 seeds × 3 adaptive arms (B,C,D) × 5 noise settings × 2 queue modes × 2 Fit sizes (20,40) = **360 adaptive cells**. Frozen baseline cells are cached per category/seed/Fit size: 2×3×2 = **12**. Total = **372 cells**. The six category-seed combinations are statistical blocks, not 372 independent samples.

The G1–G3 gates are proposed to use only primary Fit-20 cells: 2×3×3×5×2 = 180 adaptive cells plus 6 frozen cells = 186. Fit-40 is a sensitivity condition.

Main study proposal: 5 categories × S seeds × 3 adaptive arms × 4 main noise settings × 2 queue modes = 120S adaptive cells. Frozen base is cached per category/seed = 5S cells. Total = 125S cells: 625 at S=5; 1,250 at S=10. Sensitivity Fit-40 doubles the relevant cells. Confirm whether any arm A queue replay or separate calibration runs require additional cells and report separately.

The seed count decision requires a measured Stage 6 runtime and owner-declared wall-clock budget. Do not invent a runtime estimate.
