# Evaluation Metrics, Estimands and Statistical Analysis

**Status:** Evaluation specification under the **published `S0` pre-data baseline** (`protocol-v0.9-pre-data`, signed annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge; `S0` accepted, `S1` accepted, `S2` completed, `S3` not started). Reasoning-level choices (`OD-16`, `OD-21`, `OD-27`, `OD-28`, H2 CI acceptance rule, strict-`>` ROC, 3-tuple promotion labels, exact Pixel AP) are locked here. **Scientific protocol remains pre-data and is NOT yet frozen: all `OD-09` and `OD-17` numeric thresholds/margins (including `delta_min` and optional `Delta_alt`) and all five `H4` inference choices remain OPEN and must be locked strictly after `S7` and before `S9` (`protocol-v0.98-gates-locked`) with zero pilot or confirmatory Eval outcomes visible.**

## 1. Evaluation timing and pixel-map policy

After each run completes its stream and adaptation, score held-out Eval once using the final memory state (`M_t = M0 ∪ M_dyn`). Eval never enters queue creation, feedback, calibration, threshold selection, `OD-03`, `OD-08`, `OD-09`, `OD-17`, or model selection.

**Persistent FP32 pixel-map prohibition:** do **not** persist per-run FP32 pixel anomaly maps (at `224×336`, `300` Eval imgs = `~86.13 MiB/run` → `~103.04 GiB` at `S=5` / `~206.08 GiB` at `S=10` for `245S`, `~412.16 GiB` for `490S`). Persist only image-level score arrays (`eval_scores.npz`) and scalar/JSON metrics; compute exact Pixel AP via bounded temporary files outside Git deleted in `finally` paths (§5.2).

## 2. Primary metric and aggregation (`OD-16`, owner-approved 28 December 2026)

Primary metric: image-level AUROC on Eval (ranking of anomalous images above normal images; not a fixed-threshold operational rate).

Primary policy contrast at `(eta_D_to_N=30%, eta_N_to_D=10%)`, **closed-loop** operational queue:

`Delta_primary = mean_category( mean_seed( AUROC_D - AUROC_B ) )`

Equal weight across the five confirmatory categories (`pcb4`, `pcb1`, `pcb2`, `capsules`, `candle`). Always report alongside `Delta_primary`:

- every category-level paired effect;
- every seed-level paired effect;
- median category effect;
- worst-category effect;
- sign reversals.

Never use seed count or run-cell count as if it were independent Eval-dataset sample size.

## 3. Poisoning estimand

H1 must **not** be defined as `B - A`, because `B - A` mixes clean adaptation benefit, harmful admissions, and queue exposure changes. Define:

`Pi(eta) = AUROC_B(eta, 10%) - AUROC_B(0%, 10%)`

for `eta in {15%, 30%}` in the main study. The pilot-only G2 positive control uses the same paired structure, `Pi(100) = AUROC_B(100%, 10%) - AUROC_B(0%, 10%)` (plus paired Pixel AP delta), under **Frozen-A common-queue replay (`OD-27`)**. Negative values indicate degradation relative to the `(0%, 10%)` anchor.

Report both modes separately (never blended):
- **Closed-loop `Pi`:** operational effect including feedback-induced future queue changes.
- **Frozen-A common-queue `Pi` (`OD-27`):** diagnostic controlled-exposure effect on the shared immutable-`M0` alarm list.

Report realized false-normal reviews and admitted `OD-12` mask-overlap proxy dose alongside each outcome.

## 4. Policy contrasts and interpretation

| Contrast | Interpretation | Limitation |
|---|---|---|
| Closed-loop `D−B` | Primary operational effect of gated-quarantine policy vs ungated immediate admission | Combines gate, delay, quorum, admission volume, and future queue divergence |
| Closed-loop `D−C` | Operational contrast of quarantine vs gated immediate admission | **Not** a pure quarantine-only causal effect because queues diverge |
| Common-queue `C−B` (Frozen-A, `OD-27`) | Diagnostic effect of novelty gate on shared reference alarms | Controlled-exposure diagnostic only; not operational deployment |
| Common-queue `D−C` (Frozen-A, `OD-27`) | Controlled delayed/quarantined admission vs immediate gated admission on shared alarms | Still combines delay, reduced volume, and disposal loss; not operational deployment |
| Closed-loop `X−A` | Net outcome of policy `X` vs frozen detector | Mixes clean adaptation benefit and contamination harm |
| Common-queue `B(eta,10)−B(0,10)` (Frozen-A, `OD-27`) | Feedback-error effect with fixed reference alarm sequence (`eta in {15%, 30%}` main; `100%` pilot G2) | Controlled-exposure diagnostic only; excludes queue feedback |

Always report `D−C` next to primary `D−B`. Never call common-queue outcomes operational deployment results.

## 5. Secondary metrics and exact implementation semantics

- Image Average Precision (AP).
- **Exact Pixel AP** at the transformed evaluation canvas resolution (§5.2).
- Pixel AUROC (if reported, clearly distinguished from image AUROC).
- Retrospective TPR at target FPR (`5%`, `10%`) — strict `>` (§5.1).
- Retrospective FPR at target TPR (`90%`, `95%`) — strict `>` (§5.1).
- Fixed Cal `tau0` operational FPR and TPR (separately reported; used in `H4`, §8).
- **AU-PRO (`OD-21`, owner-approved 28 Dec 2026):** **EXCLUDED** from the primary evaluation suite unless a later controlled amendment pins integration limit, connectivity rule, normalization, image resolution, license-clean implementation, and reference tests before Eval is examined.

### 5.1 Retrospective matched operating points (strict `score > threshold` for both)

Thresholds derived from Eval ROC curves are retrospective diagnostics, never deployment-calibrated thresholds. Use **strict `score > threshold`** consistently for **both** metrics (no silent switch to `>=`, no silent interpolation):

- **TPR at target FPR `alpha`:** over sorted unique observed Eval scores (with explicit boundary sentinels `-inf` and `+inf`), select the **smallest** threshold `t` such that `mean(normal_scores > t) <= alpha`; report `TPR = mean(anomaly_scores > t)` and attainable `FPR = mean(normal_scores > t)`.
- **FPR at target TPR `beta`:** over the same sorted unique observed Eval scores (with `-inf` sentinel if required for attainment), select the **largest** threshold `t` such that `mean(anomaly_scores > t) >= beta`; report `FPR = mean(normal_scores > t)` and attainable `TPR = mean(anomaly_scores > t)`.

Always report exact threshold `t`, tie counts at `t`, and realized attainable rates.

### 5.2 Exact Pixel AP (bounded-memory external sort, zero approximation)

Pool all evaluation pixels within each category/run according to the fixed Eval canvas, including normal-image all-zero masks. **No histograms, no score quantization, and no approximate binning.**

1. **Input checks:** write raw FP32 pixel scores and `uint8` (`0`/`1`) labels to temporary files strictly **outside Git**. Reject (hard-fail) any non-finite score (`NaN`, `+Inf`, `-Inf`) or `total_pos == 0`. Canonicalize IEEE-754 **`-0.0` to `+0.0`** before sorting so signed zeros merge into one tie group.
2. **External descending sort:** sort chunks of bounded size into sorted descending `(score_f32, label_u8)` temporary run files (outside Git).
3. **Deterministic k-way merge with exact tie grouping:** stream sorted runs through a deterministic k-way max-heap merge in exact descending `score_f32` order. **Group all exactly tied scores** (including across chunk boundaries) into `(group_tp, group_fp)` before updating cumulative `TP` and `FP`:
   - `tp_prev = tp; tp += group_tp; fp += group_fp`
   - `ap_sum += ((tp - tp_prev) / total_pos) * (tp / (tp + fp))` (`Σ ΔRecall × Precision`).
4. **Cleanup:** delete all temporary score, label, and sort-run files in **`finally` paths** (plus startup orphan purge of stale temp files).
5. **Parity requirement (`S8`):** verify parity against `sklearn.metrics.average_precision_score` (`abs diff <= 1e-12`) on controlled fixtures covering: deliberate ties (incl. `-0.0/+0.0` and chunk-boundary ties), all-zero normal masks, single-pixel defects, and extreme score distributions.

## 6. Operational and mechanism telemetry

Report per run (counts always alongside fractions):

- stream size and anomaly prevalence; alarm count and `B_used`; queue mode (`closed_loop` vs Frozen-A `common_queue`);
- reviewed true-normal and true-defect counts; false-normal and false-defect reviewer events;
- candidates selected, gated, rejected, and `OD-12` mask-overlap proxies (binary `8×8`, positive fraction in `8×8`, labelled `3×3` neighbourhood proxy — never true receptive field);
- **attempted admission events vs actual appended vector count** (`OD-24` append-only `M_dyn`) and exact/near-duplicate diagnostic counts;
- quarantine entries created, promoted, expired, and `pending` (right-censored) at budget/stream end;
- expiries split by support votes (`0` vs `1` under `m=2`) and origin true label;
- **promotion ground-truth telemetry (offline-only — never omit origin label!):**
  - **`m=2`:** 3-tuples **`(origin_label; support_label_1, support_label_2)`** covering `(N; N,N)`, `(N; N,D)`, `(N; D,D)`, `(D; N,N)`, `(D; N,D)`, `(D; D,D)` (also recording vote-arrival order).
  - **`m=1`:** 2-tuples **`(origin_label; support_label_1)`** covering `(N; N)`, `(N; D)`, `(D; N)`, `(D; D)`.
- promotion delay (`promotion_step - step_added`) and inter-vote delays (min/median/IQR/max);
- `geometric_support_opportunity_count` vs `assignment_realized_support_count`;
- consumed support patches back-filled with supported-entry eventual fate (`promoted` | `expired` | `pending`);
- patch-competition losses, repeated `cluster_id` occurrences, ineligible pairs, and split-vote dilution;
- right-censored `pending` entries stratified by `E(r0) = min(15, B_used - r0)` (flagging `r0 = B_used - 1` and `r0 = B_used`);
- `|M_dyn|` growth (`|M_dyn| / |M0|`), peak `|Q|` vs `Qmax=450`, cumulative created vs `Kmax=900`;
- hardened G3 quantities: `N_norm_correct`, `N_promo_D`, `U_promo_D`, `N_admit_C`, `R_D_to_C = N_promo_D / N_admit_C`;
- runtime, peak RSS/unified memory, swap, temp disk peak, and orphan-cleanup status.

## 7. Uncertainty decomposition and bootstrap (`OD-28`, owner-approved 28 December 2026)

### Level 1: Paired stratified Eval-cluster bootstrap (`OD-28`)
- **`B_boot = 2,000`** replicates.
- **95% percentile confidence intervals.**
- **NumPy `PCG64`** with a dedicated domain-separated bootstrap seed.
- **Exact procedure per replicate:**
  1. Within each category, resample normal Eval cluster IDs with replacement within the normal stratum.
  2. Within each category, resample anomaly Eval cluster IDs with replacement within the anomaly stratum.
  3. Apply the **exact same sampled cluster IDs** to all arms, noise conditions, and experimental seeds in that category.
  4. Recompute paired image-level AUROC/AP effects (`D−B`, `D−C`, `Pi(eta)`, `X−A`).
  5. Average paired effects across seeds within each category.
  6. Average category effects with equal category weight (`1/5`).
- **Scope limits:** do **not** resample the five purposively selected categories as a random sample of all industrial products; do **not** resample seeds as independent Eval datasets. The interval is conditional on the selected categories (zero single-instance coverage) and realized seed set.
- **Metric scope and `H4` boundary:** `OD-28`'s specified 95% percentile interval scope is the declared **image-level AUROC/AP** contrasts only. Do **not** silently extend this interval procedure to `H4`'s fixed-`tau0` FPR and TPR measures, and do **not** claim Pixel AP confidence intervals unless a dedicated computationally feasible cluster-bootstrap implementation is explicitly tested and documented. Do **not** interpret any computed `H4` interval as an acceptance bound under the current S0 protocol: `H4` inference remains governed by the five unresolved `OD-17` choices (§8.2 — point estimate vs bound, confidence construction, queue mode, aggregation/reversal handling, and co-primary pass structure). Any decision to use `OD-28` for `H4`'s AUROC measure, or a separate procedure for `H4`'s fixed-`tau0` FPR and TPR measures, must be explicitly made at the post-`S7`/pre-`S9` `OD-17` lock.

### Level 2: Between-seed variation
Report every seed-level delta, mean, sample SD, median, min, and max per category and contrast. Because `split_seed=0` (`OD-10`) fixes Eval clusters across seeds, do not divide Eval-sampling SEs by `sqrt(S)`.

### Level 3: Cross-category scope
Five purposively selected categories (`3` complex-structure PCB, `2` multiple-instance, `0` single-instance). Report equal-weight mean, median, worst-category, forest/table display, and sign reversals (`OD-16`). Avoid confirmatory cross-category Wilcoxon claims at `n=5`.

## 8. Hypotheses, hardened G3, H4, and staged pre-S9 timing (`OD-09`, `OD-17`)

### 8.1 Timing rules (reconciled in S0)
- **`OD-09` and `OD-17` are locked strictly after `S7` and before `S9` (`protocol-v0.98-gates-locked`)**, using only label-blind `S4` counts, `S7` calibration statistics, hardware/runtime evidence, and explicit owner practical-utility judgments. **Zero pilot or confirmatory Eval outcomes may be visible when locking them.**
- Pilot outcomes at **`S11`** evaluate **already-locked** gates; they must never choose or adjust thresholds. Diagnosis after a failed gate requires a controlled amendment (`v1.1`, ...), and pilot categories remain permanently development-only if an amendment is informed by them.

### 8.2 Hypotheses
- **H1 — Poisoning harm:** `Pi(30%) = AUROC_B(30%,10%) - AUROC_B(0%,10%) < 0`, reported in both closed-loop and Frozen-A common-queue modes with realized dose and `OD-28` conditional CI.
- **H2 — Safeguard policy (primary closed-loop `Delta_primary = D - B` at `(30%,10%)`):**
  - **Practical margin:** `delta_min >= 0`; its numerical value remains an open `OD-17` owner decision (locked strictly post-`S7`/pre-`S9`). Do **not** invent `delta_min` and do **not** claim adequate study power merely because a margin is non-negative.
  - **Accepted H2 confidence-interval rule:** use the paired stratified Eval-cluster bootstrap specified by `OD-28` (§7) for the 95% confidence interval of `Delta_primary`. H2's confidence-interval criterion passes **only** when the **entire 95% paired interval lies strictly above `delta_min`** — equivalently, its lower endpoint satisfies `L_95(Delta_primary) > delta_min`.
  - **Co-primary anti-freeze requirement:** the co-primary anti-freeze criterion (`OD-09`/`OD-17`) must **also** pass. Satisfying the confidence-interval condition alone is insufficient to support H2.
  - **Optional `Delta_alt` sensitivity interpretation (CI criterion only):** `Delta_alt` is optional and, if declared by the owner, must be recorded at the post-`S7`/pre-`S9` gate before any pilot or confirmatory Eval outcomes are inspected. The approximate two-sided 95% / 80%-power sensitivity condition is:

    `(Delta_alt - delta_min) > 2.8016 × SE(Delta_primary)`

    Explicitly label this as a sensitivity condition for the **H2 confidence-interval criterion only**, **not** for anti-freeze power or overall H2 power. Do **not** compare `delta_min` itself directly to `MDE80`. If no `Delta_alt` is declared, report CI half-width and `MDE80` sensitivity only; do **not** claim adequate H2 power based on that comparison.
  - **Boundary with `H4` & poisoning caveat:** this H2 rule does **not** constitute an `H4` inference decision; all five `H4` choices remain open under `OD-17`. Do **not** claim `m=2` prevents poisoning: recurring defect subtypes or `(D; N,N)` cross-label matches can corroborate.
- **H3 — Diagnostic `D - C`:** closed-loop includes queue divergence; Frozen-A common-queue still combines delay, lower volume, and disposal loss.
- **H4 — Clean-feedback utility at `(0%, 0%)`:** retain **three separate paired fixed-`tau0` measures** comparing Arm D against Frozen Arm A (plus promotion/admission counts):
  1. **Eval-normal FPR change at fixed `tau0`:** `Delta_FPR_norm = FPR_D(tau0) - FPR_A(tau0)` (negative = false-alarm reduction).
  2. **Eval-defect TPR change at fixed `tau0`:** `Delta_TPR_def = TPR_D(tau0) - TPR_A(tau0)` (negative = missed-defect harm).
  3. **AUROC non-inferiority:** `AUROC_D - AUROC_A` (against owner-locked margin `-delta_AUC`).
  - **Represented-distribution limitation:** because `split_seed=0` draws `Stream` and `Eval` from the same post-dedup cluster pool, H4 tests adaptation on the **represented held-out distribution**, **not** robustness to deliberate production distribution shift.
  - **Five unresolved `H4` inference decisions (`OD-17`, OPEN until pre-S9 — do not invent; `OD-28` does NOT silently decide these!):**
    1. Point estimate vs confidence-bound rule;
    2. Confidence level, one-sided vs two-sided construction, bound direction, and strict vs non-strict inequality (a one-sided 95% bound is not interchangeable with a two-sided 95% CI endpoint);
    3. Queue mode for acceptance (closed-loop operational vs Frozen-A common-queue diagnostic);
    4. Category and seed aggregation plus reversal reporting;
    5. Co-primary pass structure (whether all three measures plus promotion/adaptation counts must pass jointly).
  - Any decision to use `OD-28` for `H4`'s AUROC measure, or a separate procedure for `H4`'s fixed-`tau0` FPR and TPR measures, must be explicitly made at the post-`S7`/pre-`S9` `OD-17` lock. Do **not** interpret any computed `H4` interval as an acceptance bound under the current S0 protocol.
  - **No invented values:** `delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, and optional `Delta_alt` remain **OPEN pending the pre-S9 owner gate**.

### 8.3 Hardened G3 anti-freeze definitions (measures locked; numeric floors OPEN until pre-S9 `OD-09`)

| Quantity | Exact definition |
|---|---|
| `N_norm_correct` | True-normal Stream image, detector alarmed (`score > tau0`), reviewer labelled normal |
| `N_promo_D` | Count of original quarantine vectors actually promoted by Arm D |
| `U_promo_D` | Distinct `N_norm_correct` **origin** images contributing `>= 1` promoted original vector. **A supporting image does NOT count as an originating image for the entry it supports.** |
| `R_D_to_C` | `N_promo_D / N_admit_C` (always report numerator and denominator) |
| Zero denominators | `N_norm_correct == 0` or `N_admit_C == 0` → **undefined and FAIL** (never pass) |

- **Frozen-A common-queue clean-feedback upper bound (`OD-27`, `OD-24`):** under clean feedback `(0%, 0%)` with identical `N_norm_correct` alarms, identical `gated_top30` pool (`N_admit_C`, append-only Arm C), and immediate support-patch disposal, every promoted Arm D entry consumes `1` origin patch + `m` distinct-cluster support patches = `1 + m` disjoint patches. Therefore:

  `N_promo_D / N_admit_C <= 1 / (1 + m)`

  yielding an upper bound of **`1/3`** (`~33.3%`) for `m=2` and **`1/2`** (`50.0%`) for `m=1`. **Do not apply this bound to closed-loop runs with diverging queues.**
- **Co-joint anti-freeze structure:** acceptance requires a co-joint relative ratio (`R_D_to_C >= theta_rel`) **and** absolute adaptation floor (`N_promo_D >= K_min` and/or `U_promo_D >= U_min`). **Do NOT invent `theta_rel`, `K_min`, or `U_min`** — all numeric values remain pending the pre-S9 `OD-09` owner gate.

### 8.4 Pilot G2 positive control (`OD-09` pending pre-S9)
Uses Frozen-A common-queue replay (`OD-27`) at `(100%, 10%)` vs `(0%, 10%)` with paired `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` and paired Pixel AP delta (never Arm B vs Frozen A). Closed-loop results are retained separately as operational diagnostics. Required telemetry: realized false-normal reviews, `OD-12` on-/off-mask proxies (counts and fractions), image AUROC and Pixel AP, and individual category-seed blocks. Numerical cutoffs and block aggregation remain **OPEN pending pre-S9 `OD-09` lock** (zero Eval outcomes visible). Failure means poisoning was not demonstrated under pilot conditions, not disproved in general.

## 9. Exact pilot and main-study workload arithmetic (per Fit size)

### Main study (5 confirmatory categories, `S` seeds, 4 main noises, 2 queue modes)

| Line item | Formula | `S = 5` | `S = 10` |
|---|---|---:|---:|
| Core adaptive (Arms B, C, D) | `5 × S × 3 × 4 × 2 = 120S` | `600` | `1,200` |
| Frozen baseline (Arm A, cached per cat-seed) | `5 × S = 5S` | `25` | `50` |
| **Core total** | **`125S`** | **`625`** | **`1,250`** |
| OFAT `m=1` sensitivity (Arm D) | `5 × S × 1 × 4 × 2 = +40S` | `+200` | `+400` |
| OFAT `alpha_sup in {0.30, 0.50}` (Arm D) | `5 × S × 2 × 4 × 2 = +80S` | `+400` | `+800` |
| Adaptive total (core + OFAT) | `240S` | `1,200` | `2,400` |
| **Overall total (core + OFAT + frozen)** | **`245S`** | **`1,225`** | **`2,450`** |

- **Separate `Fit-40` sensitivity (`OD-13`):** full `Fit-40` doubles every row above (`250S` core total; `490S` overall w/ OFAT). A predeclared core-only subset at `(0%,10%)` and `(30%,10%)` adds `+60S` adaptive + `5S` frozen = `+65S` total.

### Pilot (2 disjoint categories, 3 seeds, 3 adaptive arms, 5 noises incl. `(100,10)`, 2 queue modes)
- Per Fit size: `2 × 3 × 3 × 5 × 2 = 180` core adaptive + `6` frozen = **`186` core total** (`Fit-20` primary gates).
- Both Fit sizes (`20, 40`): `360` core adaptive + `12` frozen = **`372` core total**.
- Optional pilot OFAT (`m=1` `+60`/Fit; `2 × alpha_sup` `+120`/Fit): `+180`/Fit (`366`/Fit, `732` both Fits) if budgeted separately.

Seed count (`OD-14`) and `Fit-40` scope (`OD-13`) are finalized only after measured label-blind `S9` runtime/I/O/memory evidence and owner-declared `T_budget` (`OD-15`). Do not invent runtime estimates.
