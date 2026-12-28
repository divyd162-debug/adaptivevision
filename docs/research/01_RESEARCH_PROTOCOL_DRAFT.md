# Research Protocol — Pre-Data Consolidated Specification

**Version state:** `protocol-v0.9-pre-data` published signed annotated tag (object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`)
**Status:** Pre-data consolidated specification — **NOT FROZEN** (see staged tags in §16)
**Date:** 28 December 2026
**Standing authorization:** On 28 December 2026, the project owner authorized S0 and all future planned software implementation phases without recurring per-phase permission requests (dependencies, acceptance criteria, stop conditions, and separately gated downloads/experiment runs/public release/visibility changes/global edits/destructive deletion still apply).

> All closed reasoning-level and owner-approved decisions (`OD-01`–`OD-07`, `OD-10`, `OD-12`, `OD-16`, `OD-18`, `OD-20` [MVTec AD excluded, `S2`], `OD-21`, `OD-23`–`OD-25`, `OD-27`, `OD-28`, support-patch disposal, and canonical 11-step matching) are tracked in [`docs/governance/01_DECISION_REGISTER.md`](../governance/01_DECISION_REGISTER.md). Procedure-locked and open decisions (`OD-08`, `OD-09`, `OD-11`, `OD-13`–`OD-15`, `OD-17`, `OD-19`, `OD-22`, `OD-26` checkpoints) remain unresolved until their scheduled evidence gates. The **single canonical source of truth** for algorithm mechanics is [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md).

## 1. Research question

With a frozen PatchCore detector whose normal memory is built from a small initial sample (`N_fit = 20` primary; `N_fit = 40` sensitivity pending `OD-13`), an observable FIFO alarm-driven review queue (`OD-23`), and simulated asymmetric image-level reviewer errors, how much do defect-to-normal feedback errors degrade held-out anomaly detection and localization under immediate memory admission, and does novelty-gated quarantine requiring corroboration across distinct deduplication-defined source clusters change the trade-off between harmful memory admission and legitimate adaptation?

The phrase **small-bank/cold-start setting** is operational. It does not assert that coverage limitation has been independently proven for every selected category. Simulated reviewer errors do not establish real-world reviewer error rates.

## 2. Empirical positioning

Prior work already covers human-guided PatchCore memory correction, novelty-gated insertion, small initial banks (Abbas, Abbas & Adhikari, 2026, `arXiv:2608.17775v1`), cross-image support gating (CLEANCON `arXiv:2608.23295v1`, InReaCh, Online-InReaCh), online anomaly adaptation, and noisy-training-data filtering (SoftPatch/+, MeDS, FUN-AD). AdaptiveVision makes **no** first-ever claim. Narrow statement:

> AdaptiveVision empirically studies defect-to-normal reviewer mislabelling under an observable alarm-driven FIFO review process for a frozen PatchCore memory and evaluates whether patch-level quarantine with corroboration across distinct deduplication-defined source clusters changes the trade-off between harmful memory admission and legitimate adaptation.

See [`02_LITERATURE_POSITIONING.md`](02_LITERATURE_POSITIONING.md) and [`04_SOURCE_REGISTER.md`](../governance/04_SOURCE_REGISTER.md).

## 3. Core design

- Frozen feature extractor: WideResNet50-2, explicit ImageNet `IMAGENET1K_V1` checkpoint (SHA-256 recorded in `S5`).
- PatchCore-style embeddings from `layer2` and `layer3`, `patchsize=3`, `patchstride=1`, `pretrain_embed_dimension=1024`, `target_embed_dimension=1024`.
- Approximate greedy coreset: 10% upstream-compatible sampler (legacy NumPy global RNG + Torch RNG seeded; wrapped in `torch.no_grad()`; selected indices captured).
- Anomaly scoring: AN-1 squared-L2 (no `sqrt`), image score = maximum patch score, `d2(p, M_t) = min(d2_M0, d2_Mdyn)`.
- Backbone weights remain frozen; `M0` remains immutable; `M_dyn` is **append-only (`OD-24`)** with no deduplication, distance filter, or eviction.

## 4. Dataset and category plan

Primary dataset: VisA ([AWS registry](https://registry.opendata.aws/visa/)). Public registry totals report 10,821 images (9,621 normal, 1,200 anomalous) across 12 classes with listed CC BY 4.0. These are archive totals, **not** verified deduplication-defined source-cluster counts.

- **Five proposed confirmatory categories:** `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle` (`pcb3` provisionally excluded pending `S3` duplicate audit). These represent **3 complex-structure PCB + 2 multiple-instance + 0 single-instance categories**; generalization claims must be scoped accordingly. Never silently replace a confirmatory category.
- **Pilot candidate pool (disjoint):** single-instance (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`) and multiple-instance (`macaroni1`, `macaroni2`). No category names are selected before `S4` (`OD-08` Option P-1 counts-only procedure).

All allocation formulas operate strictly on post-dedup **deduplication-defined source cluster counts** `N_eff` and `A_eff` — never raw archive counts. Deduplication does not prove physical-specimen or statistical independence.

## 5. Partitions

- **Fit:** normal clusters for initial memory (`Fit-20` exact nested prefix of `Fit-40`).
- **Cal:** disjoint normal-only clusters for `tau0`, `tau_patch`, and `epsilon_corr`.
- **Stream_N / Stream_A:** online stream (`9k` normal, `k` anomaly; 10% prevalence where feasible).
- **Eval_N / Eval_A:** untouched held-out evaluation clusters.
- **Reserve:** unused disjoint clusters; never silently consumed after viewing results.

Zero deduplication-defined source clusters span partitions; mixed-label duplicate clusters are excluded from all partitions.

### 5.1 Allocation rules (`OD-06`, `OD-08`, `OD-10`)

- **Tier A (`pcb1`, `pcb2`, `pcb4`, `candle`):** guard `N_eff >= 140`; `Fit=40`; `Cal=min(150, max(100, N_eff - 640))`; `G = N_eff - 40 - Cal`; `k_max=40`, `d=15`, `Eval_N = min(240, G - 9k)`, `Eval_A = A_eff - k`.
- **Capsules (`capsules`):** guard **`N_eff >= 140`**; `Fit=40`; `Cal=100`; `G = N_eff - 140`; `k_max=30`, `d=14`, `Eval_N = min(150, G - 9k)`, `Eval_A = A_eff - k`.
- **Continuous anomaly cap (`OD-06`):** `anomaly_cap = max(0, A_eff - 50)` for every `A_eff`; `k = min(k_max, floor(G / d), anomaly_cap)`. Preserves 50 anomaly clusters for Eval wherever feasible; `A_eff <= 50` gives `k = 0` (flagged insufficient/ineligible, never silently substituted).

| `A_eff` | `anomaly_cap` | Tier A `k` (if `G` permits) | Tier A `Eval_A` | Capsules `k` (if `G` permits) | Capsules `Eval_A` |
|---:|---:|---:|---:|---:|---:|
| 49 | 0 | 0 | 49 | 0 | 49 |
| 50 | 0 | 0 | 50 | 0 | 50 |
| 51 | 1 | 1 | 50 | 1 | 50 |
| 70 | 20 | 20 | 50 | 20 | 50 |
| 100 | 50 | 40 | 60 | 30 | 70 |

- **Pilot Option P-1 (`OD-08`, procedure-locked for `S4`):** 1 eligible single-instance (`Fit=40, Cal=100, G=N_eff-140, k=min(30, floor(G/14), max(0,A_eff-50)), Eval_N=min(150, G-9k), Eval_A=A_eff-k`) + 1 eligible multiple-instance (Tier A formula above). Hard floors: `N_eff >= 140`, `A_eff > 50`, `k >= 17`, `Eval_N >= 120`, `Eval_A >= 50`, `Reserve >= 0`. Maximize `k`, `A_eff`, `N_eff`, tie-break ascending lexical category name. Lost-diversity top-2 fallback only if both meet all floors; `<2` eligible blocks pilot. Full rule in [`01_DATASET_AND_INTEGRITY_PROTOCOL.md`](../data/01_DATASET_AND_INTEGRITY_PROTOCOL.md) §6.4.

## 6. Duplicate audit and cluster identity (`OD-07`, `OD-10`, `OD-18`, `OD-26`)

- Exact raw byte SHA-256, decoded RGB SHA-256, and pHash/dHash candidate retrieval (Process A, `S3`).
- Independent **`Process B-dup`** global-descriptor pass (`OD-26`, pinned before `S3`, completely independent of PatchCore `S5`/`S6`, discarded after `S4`).
- Label-blind similarity-band calibration, aligned residuals, visual evidence, manual `must-link`/`cannot-link` adjudication, conflict escalation (never auto-override), deterministic smallest-distance-first complete-linkage clustering (`OD-18`/`OD-26`).
- Cross-label verified clusters excluded from all partitions; canonical representative = lexicographically smallest POSIX relative path (`OD-07`), excluded members preserved in audit manifest.
- `cluster_id` excludes split label; `split_seed=0` (`OD-10`) keeps Fit/Cal/Stream/Eval memberships fixed across all runs with `Fit-20` nested in `Fit-40`.

## 7. PatchCore baseline and preprocessing (`OD-11`, `OD-19`)

- Pinned 40-char `patchcore-inspection` commit and file SHA-256s locked in `S5`; WideResNet50-2 `IMAGENET1K_V1` hash logged.
- Per-`(H, W)` canvas `RescaleSegmentor` (bilinear, `align_corners=False`, `gaussian_filter(sigma=4)` with pinned SciPy defaults) — never reuse a single fixed `target_size` across variable VisA canvases.
- VisA preprocessing is a custom no-padding, aspect-ratio-preserving geometry (distinct from MVTec `256→224` center-crop parity path): `exif_transpose`, `L->RGB`, fail-closed non-opaque alpha / unsupported-mode rejection (`OD-19`), short side `224`, long side `16 * floor((224 * long / short) / 16 + 0.5)`, Pillow bilinear, FP32 `[0, 1]`, ImageNet norm.
- Mask resize (`OD-11`, procedure-locked for `S4`): recommend any-positive area pooling primary with nearest-neighbour comparison reporting empty-mask rates and positive-area dilation; single dataset/category-wide rule.
- Exact modes, EXIF, alpha, and dimensions are inspected in `S3` and finalized at `S4`.

## 8. Calibration and thresholds (`OD-01`, `OD-02`, `OD-03`)

Normal-only `Cal` clusters against immutable `M0`, `np.quantile(..., method="higher")`:
- `tau0` at `q=0.90` (strict `>` alarm), `tau_patch` at `q=0.80` (strict `>` novelty gate), quarantine match `<= epsilon_corr` (inclusive).
- `OD-01` + `OD-02`: per-candidate cross-cluster estimator (`02_ALGORITHM_SPECIFICATION.md` §4b), `alpha_sup=0.20` primary (`0.30`/`0.50` sensitivity), `method="higher"`, median within cluster then across clusters, FP32 threshold with FP64 raw value logged. Never call `alpha_sup` an operational promotion probability or defect false-corroboration probability.
- `OD-03` **fail-closed invalidity rule:** category is ineligible if `M_cal < 5`, `tau_patch` is non-finite or `<= 0`, raw or final `epsilon_corr` is non-finite or `<= 0`, or the estimator cannot produce a valid result. Never substitute `0`, `0.5 * tau_patch`, or any data-dependent fallback. Flag and report reason.

## 9. Stream, review queue, and Frozen-A common-queue replay (`OD-23`, `OD-27`)

- Deterministic stream order; alarm-only FIFO queue; zero ground-truth queue selection; `B=30` reviewed alarms (report actual `B_used` on stream exhaustion).
- Asymmetric noise `(eta_D_to_N, eta_N_to_D)` via independent domain-separated `PCG64` CRN draws; main grid `(0,0)`, `(0,10)`, `(15,10)`, `(30,10)` %; pilot positive control `(100,10)` %.
- **Primary operational mode (`OD-23`):** immediate sequential review (`02_ALGORITHM_SPECIFICATION.md` §7).
- **Diagnostic mode (`OD-27`):** **Frozen Arm A common-queue replay** (`02_ALGORITHM_SPECIFICATION.md` §7b) — shared immutable-`M0` reference alarm list (first `B=30`, or all if `<30`) across all arms/noise conditions in that paired category/seed. Diagnostic only; never blended with closed-loop primary results.

## 10. Four adaptation arms (`OD-24` append-only `M_dyn`)

On reviewer-normal alarms, apply rank-then-gate against immutable `M0` (`02_ALGORITHM_SPECIFICATION.md` §5):
- **A — Frozen:** no updates.
- **B — Ungated immediate:** append `top30`.
- **C — Gated immediate:** append `gated_top30` (`d2(p, M0) > tau_patch`).
- **D — Gated quarantine:** hold `gated_top30` in `Q`; promote original FP32 vector after `m` distinct cluster votes within `TTL=15`.

All dynamic updates are **append-only (`OD-24`)**: no deduplication, no distance-threshold duplicate filter, no eviction; exact/near-duplicate diagnostics logged without altering admission; attempted admission events distinguished from actual appended vector count.

## 11. Quarantine summary (`OD-04`, `OD-05`, `OD-25`)

Single canonical spec: [`02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §§9–12. Summary:
- `m=2` primary (`m=1` sensitivity); `TTL=15` subsequent reviewed alarms (defects advance TTL; match/promote precede expiry on `r0+15`; post-budget freeze; active = `pending` right-censored).
- `entry_id = SHA256(compact UTF-8 JSON [step_added, origin_image_id, origin_patch_idx]).hexdigest()` (`OD-25`, **no `run_id`**); composite key `(run_id, entry_id)`.
- Matching tuple unchanged: `(distance, entry_id, input_patch_idx)` (deterministic digest tie-break, not oldest-first); inline cluster-uniqueness re-check; immediate support-patch disposal regardless of entry fate.
- `Qmax=450`, `Kmax=900`, `E(r0) = min(15, B_used - r0)`, geometric vs assignment-realized support diagnostics.

## 12. Evaluation, bootstrap, and pixel-map policy (`OD-12`, `OD-16`, `OD-21`, `OD-28`)

- Primary metric: image AUROC; `Delta_primary` = equal-weight category mean of seed-averaged paired `D−B` at `(30%,10%)` closed-loop (`OD-16`), always accompanied by every category effect, every seed effect, median, worst-category, and sign reversals.
- Exact Pixel AP via bounded-memory external descending sort, deterministic k-way merge, exact tie grouping, `-0.0 -> +0.0`, non-finite rejection, `Σ ΔRecall × Precision`, temp files outside Git cleaned in `finally`; **AU-PRO excluded (`OD-21`)**.
- Strict `score > threshold` for both retrospective TPR@FPR and FPR@TPR.
- Promotion telemetry preserves all labels: `(origin; s1, s2)` for `m=2`, `(origin; s1)` for `m=1`.
- `OD-12` mask proxies: binary `8×8`, positive fraction in `8×8`, labelled `3×3` neighbourhood sensitivity (none = true receptive field).
- `OD-28` bootstrap: `B_boot = 2,000`, paired stratified Eval-cluster bootstrap, 95% percentile CIs, `PCG64`, declared **image-level AUROC/AP** contrasts only (`D−B`, `D−C`, `Pi(eta)`, `X−A`), conditional on selected categories and realized seed set; does **not** silently extend to H4 fixed-`tau0` FPR/TPR measures or decide any of the five open H4 inference choices (`OD-17`).
- **No persistent per-run FP32 pixel maps**; persist image-level scores (`eval_scores.npz`) only.

## 13. Pilot and confirmatory separation & pre-S9 gate timing

Two disjoint pilot categories selected at `S4` via counts-only Option P-1 (`OD-08`). Pilot runs `372` core cells (`186`/Fit; optional OFAT `+180`/Fit). Main study runs `125S` core cells (`245S` overall w/ OFAT) per Fit size (exact arithmetic in [`01_EVALUATION_AND_STATISTICS.md`](../evaluation/01_EVALUATION_AND_STATISTICS.md) §9).

**Staged lock timing:**
- `OD-08`, `OD-11`, `OD-19`, `OD-26` checkpoints: finalized at **`S4`** from `S3` counts/modes/adjudication only.
- **`OD-09` and `OD-17`:** locked strictly **after `S7` and before `S9` (`protocol-v0.98-gates-locked`)**, with **zero pilot or confirmatory Eval outcomes visible**. No numeric values for `theta_rel`, `K_min`, `U_min`, `delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, or `Delta_alt` are invented in S0.
- `S11` pilot outcomes evaluate **already-locked** gates; any failed-gate amendment increments protocol version and leaves pilot categories permanently development-only.
- `OD-13`, `OD-14`, `OD-15`: finalized after measured label-blind `S9` workload evidence and owner `T_budget`.

## 14. Primary and secondary hypotheses

- **H1 — Poisoning harm:** `Pi(30%) = AUROC_B(30%,10%) - AUROC_B(0%,10%) < 0`, reported in closed-loop and Frozen-A common-queue modes with realized dose.
- **H2 — Safeguard policy:** closed-loop `Delta_primary = D - B` at `(30%,10%)` with owner-locked practical margin `delta_min >= 0` (`OD-17`, pending pre-S9). Under the accepted H2 CI rule (`01_EVALUATION_AND_STATISTICS.md` §8.2), the `OD-28` 95% paired stratified Eval-cluster bootstrap interval must lie strictly above `delta_min` (`L_95(Delta_primary) > delta_min`), **and** the co-primary anti-freeze criterion must also pass (CI alone is insufficient). Optional `Delta_alt` (if declared at pre-S9 lock) uses `(Delta_alt - delta_min) > 2.8016 × SE(Delta_primary)` strictly as a sensitivity check for the H2 CI criterion only (not anti-freeze or overall H2 power; never compare `delta_min` directly to `MDE80`). Does **not** decide H4 inference; do not claim `m=2` prevents poisoning or claim adequate power without `Delta_alt`.
- **H3 — Diagnostic `D - C`:** closed-loop includes queue divergence; common-queue still combines delay, volume, and disposal loss.
- **H4 — Clean-feedback utility at `(0%,0%)`:** three separate paired fixed-`tau0` measures comparing D vs Frozen A (Eval-normal FPR change, Eval-defect TPR change, AUROC non-inferiority) plus promotion/admission counts; tests adaptation on the **represented held-out distribution** (not production shift); all 5 inference choices open under `OD-17` until pre-S9 (`OD-28` does **not** silently govern H4 inference or fixed-`tau0` FPR/TPR intervals).

## 15. End-of-stream evaluation

Score held-out Eval once per run using the final memory state (`M_t = M0 ∪ M_dyn`). Eval never enters queues, memory updates, calibration, thresholds, or tuning.

## 16. Staged protocol states (not frozen in S0)

- **`protocol-v0.9-pre-data`** (published signed annotated tag — object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, **not** a GitHub Verified badge): reasoning-level specs and deterministic procedures locked (`S0` accepted, `S1` accepted, `S2` completed, `S3` not started; scientific protocol remains pre-data and not frozen).
- **`protocol-v0.95-split-locked`** (S4): `OD-08`, `OD-11`, `OD-19`, `OD-26` checkpoints/bands, and signed manifests locked.
- **`protocol-v0.98-gates-locked`** (post-S7, pre-S9): `OD-09` and `OD-17` locked with zero Eval visible.
- **`protocol-v1.0-pilot-ready`** (S9/S10): S5 pin, S6 backend lock, and `OD-13`–`OD-15` locked from label-blind S9 evidence.
- **`protocol-v1.0-confirmatory-frozen`** (post-S11 Go): complete confirmatory protocol frozen before inspecting any confirmatory Eval outcome. Controlled amendments bump version (`v1.1`, ...) and preserve development/confirmatory separation.
