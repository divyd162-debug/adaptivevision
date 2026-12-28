# Testing, Numerical Parity and Acceptance Gates

**Status:** Validation contract under the **published `S0` pre-data baseline** (`protocol-v0.9-pre-data`, signed annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge; `S0` accepted, `S1` accepted, `S2` completed, `S3` not started). **Scientific protocol remains pre-data and is NOT yet frozen.** All `OD-09` numeric gate floors/cutoffs remain **OPEN until the pre-`S9` owner gate (`protocol-v0.98-gates-locked`)**.

## 1. Testing layers

- **Unit tests (`S1`/`S8`):** pure functions and invariants for hashes, `OD-25` `entry_id`, preprocessing, `method="higher"` quantiles, rank-then-gate, queue, Frozen-A replay (`OD-27`), reviewer draws, matching, TTL, `OD-03` fail-closed guards, strict-`>` ROC, and `OD-28` bootstrap.
- **Golden tests (`S5`/`S6`):** fixed multi-canvas fixtures (`>=2` distinct `(H, W)` canvases) with expected shapes, selected patch IDs, `RescaleSegmentor` maps, threshold ranks, and event logs.
- **Integration tests (`S9`/`S10`):** Fit → `M0` → Cal → stream → review → update → batched Eval → external-sort Pixel AP on synthetic shards.
- **Numerical parity tests (`S6`/`S7`/`S8`):** upstream CPU, local CPU/MPS, chunked `d2` vs float64 SciPy `cdist`, batched/union-bank Eval vs naive `d2(p, M0 ∪ M_dyn)`, and external-sort Pixel AP vs `sklearn.metrics.average_precision_score`.
- **Determinism tests (`S8`/`S10`/`S13`):** identical config/seeds/device/thread settings yield identical discrete event logs and metrics within tolerance.
- **Failure tests (`S8`/`S9`/`S10`):** corrupt cache, missing mask, stream exhaustion, duplicate `image_id`, duplicate `(run_id, entry_id)`, `OD-03` invalidity, non-finite Pixel AP scores, `total_pos == 0`, `finally` temp cleanup, orphan purge, and Eval-firewall violations.

## 2. Data tests (`S3`/`S4`)

- Every image has one valid stable `image_id` and label; every mask maps to one image and matches expected canvas geometry.
- Independent `Process B-dup` descriptor pin verified (`OD-26`, separate from PatchCore); deterministic smallest-distance-first complete-linkage replay under shuffled row order; `cannot-link` blocks merge; `must-link`/diameter conflicts escalate cleanly; mixed-label clusters excluded from all partitions.
- Canonical lowest-lexical-POSIX-path representative retained (`OD-07`), excluded members preserved in audit manifest.
- `split_seed=0` fixed across runs (`OD-10`); `Fit-20` exact nested prefix of `Fit-40`.
- Continuous `anomaly_cap = max(0, A_eff - 50)` (`OD-06`) and explicit **`N_eff >= 140` guard for both Tier A and Capsules**.
- Pilot Option P-1 counts-only selection (`OD-08`) satisfies all hard floors (`N_eff >= 140`, `A_eff > 50`, `k >= 17`, `Eval_N >= 120`, `Eval_A >= 50`, `Reserve >= 0`) and `pilot ∩ confirmatory == ∅`.
- `Cal` is normal-only and disjoint; `Stream` prevalence `= 10%` where `k` permits (`9k` N, `k` A); `Eval` is disjoint and untouched; count arithmetic sums to `N_eff` and `A_eff` (deduplication-defined source clusters).

## 3. PatchCore and numerical parity tests (`S5`–`S7`)

- Verify checkpoint hash, exact `torchvision` weight enum, 40-char upstream commit SHA, and source file hashes.
- Assert `layer2`/`layer3` shapes, patch grid, and `[P, 1024]` FP32 embedding dims for each distinct `mult-16` canvas.
- Validate `RescaleSegmentor` on **`>=2` distinct `(H, W)` canvases** against pinned upstream instantiated per canvas (never reuse a mismatched fixed `target_size`).
- Verify squared-L2 convention (no `sqrt`), `min(d2_M0, d2_Mdyn)` IEEE-754 monotonicity guard, max-patch image score, and pinned SciPy Gaussian `sigma=4` defaults.
- Verify CPU 10% `ApproximateGreedyCoresetSampler` (wrapped in `torch.no_grad()`, legacy NumPy global RNG + Torch RNG seeded, selected indices captured, same-machine deterministic replay).

**Relative parity error denominator (standardized in S0):**

$$\text{rel\_err} = \frac{\lVert \text{candidate} - \text{reference} \rVert_2}{\max(\lVert \text{reference} \rVert_2,\ 10^{-12})}$$

- Distinguish **per-patch** relative error comparisons (row-wise vector `L2`) from **tensor/Frobenius** relative error comparisons (full-matrix norm) — report both explicitly; never mix scopes.
- Candidate thresholds: CPU parity `<= 1e-6`, MPS vs CPU `<= 1e-4` (rel-L2 and max-abs), exact search vs float64 SciPy `cdist` `<= 1e-5`.
- **Zero discrete decision flips** (alarms, `top30`/`gated_top30` membership, quarantine matches, promotions) is a **separate mandatory pass criterion** — a small numeric error never passes if it flips a discrete decision.

## 4. Calibration tests (`S7`/`S8`)

- Pinned NumPy `np.quantile(..., method="higher")`; verify exact indices for `n=100` (`idx 90, 80`) and `n=150` (`idx 135, 120`).
- Test ties, strict `>` for alarms/gate, inclusive `<=` for match, `tau_patch <= tau0`.
- Test `OD-01`/`OD-02` estimator (`02_ALGORITHM_SPECIFICATION.md` §4b) on a tiny synthetic emitting-cluster fixture for exact `np.quantile(..., alpha_sup, method="higher")`, within-cluster medians, across-cluster median, tie handling, FP64 raw vs FP32 cast, `M_cal`, and `K`.
- **Fail-closed `OD-03` tests:** assert category is flagged ineligible (with zero fallback `epsilon_corr` emitted — never `0` or `0.5 * tau_patch`) when **any** of the following holds:
  1. `M_cal < 5` (e.g., `M_cal = 0, 1, 4`);
  2. `tau_patch` is `0.0`, negative, `NaN`, or `Inf`;
  3. `epsilon_corr_raw` (FP64) or `epsilon_corr` (FP32) is `0.0`, negative, `NaN`, or `Inf`;
  4. estimator fails to produce a valid result.
- Verify `Cal`/`Eval` ID disjointness and cross-label exclusion.

## 5. Queue, Frozen-A replay, and reviewer tests (`S8`/`S9`)

- FIFO order independent of true labels; non-alarms never enter queue; budget decrements on every reviewed alarm; stream exhaustion logs actual `B_used`.
- Immediate sequential review (`OD-23`): alarm at `t` completes policy update before `t+1` is scored; post-budget scoring skips reviews and TTL advancement.
- **Frozen-A common-queue replay (`OD-27`):** reference alarms come strictly from immutable `M0` scoring (first `B=30`, or all if `<30`); queue membership never changes across arms/noise conditions; each arm updates memory independently; TTL advances per reviewed alarm and freezes at `B_used`.
- Independent domain-separated `PCG64` CRN draws for `D->N` and `N->D`; hidden labels inaccessible to queue and policy interfaces.

## 6. Quarantine, `OD-24`, `OD-25`, and evaluation parity tests (`S8`)

Canonical rules: [`02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §§5–6, 9–12.

- **`OD-24` append-only `M_dyn`:** exact duplicate and near-duplicate vectors are **not** deduplicated or suppressed; duplicate diagnostics are logged; attempted admission events vs appended vector counts match explicitly; zero eviction; `M0.flags.writeable == False`.
- **`OD-25` cross-run `entry_id`:** verify exact UTF-8 compact JSON serialization `[step_added, origin_image_id, origin_patch_idx]` with `separators=(",",":")`, `ensure_ascii=True`, lowercase 64-char SHA-256 hex, **excluding `run_id`**; verify identical creation events across two runs with distinct `run_id` produce identical `entry_id`; verify duplicate `(run_id, entry_id)` hard-fails.
- **All 16 required synthetic quarantine edge cases:**

| # | Synthetic edge case | Expected outcome |
|---:|---|---|
| 1 | Ineligible closest entry followed by eligible alternative (`p` from `c_in` ineligible for `e1`, within `epsilon_corr` of `e2`) | `(e1, p)` excluded in pre-filtering; `p` remains eligible, matches `e2`, increments `e2` support by 1, and is consumed/discarded. |
| 2 | Multiple gated patches from one cluster matching same entry (`p1`, `p2` from `c_in` match `e1`) | Winning pair adds exactly **1** vote from `c_in` to `e1`; second patch blocked by inline re-check and stays free for other entries or new insertion. |
| 3 | Single patch competing for multiple eligible entries (`p` matches `e1` and `e2`) | Assigned solely to winner under `(distance, entry_id, input_patch_idx)` (deterministic digest tie-break, not oldest-first); immediately consumed; loser logs competition loss. |
| 4 | Repeated `cluster_id` at different review steps | `c_in` supports `e` at most once across the run; later step logs `already_supported_cluster` and does not promote prematurely. |
| 5 | Non-promoting support-patch fate after entry expiry (`m=2`, vote #1 on `e1` which expires at `r0+15`) | `p` immediately consumed/discarded at vote #1; upon expiry, `e1` records `supports_at_expiry=1` and `p`'s record back-fills `supported_entry_eventual_fate=expired`. |
| 6 | Split-vote dilution across sibling entries (`c1` creates `e1, e2`; `c2`→`e1`, `c3`→`e2` under `m=2`) | Zero promotions despite 3 distinct clusters; split-vote dilution telemetry flags `e1`/`e2`. |
| 7 | `gated_top30` candidate scope (ungated patch or gated rank-31 patch) | Excluded from `gated_top30`; neither supports nor inserts; exact rank-then-gate order verified. |
| 8 | Duplicate `image_id` in stream/review loop | Hard-fails; never reviewed or processed twice in one run. |
| 9 | Final eligible TTL vote & expiry ordering (`e1` hits quorum at `r0+15`; sibling `e2` at `m-1`) | Matching/promotion run before expiry: `e1` promotes original FP32 vector byte-for-byte; `e2` expires at end of `r0+15`. |
| 10 | Post-budget TTL freeze & pending state (`B_used=30` with active `Q`, plus 20 more alarms) | Post-budget alarms never advance `r` or TTL; active entries remain `pending` (right-censored) with `E(r0)` logged; consumed patches back-fill `pending`. |
| 11 | `r0 = B_used - 1` and `r0 = B_used` horizons | `r0 = B_used - 1` logs `E(r0)=1` (unreachable for `m=2`); `r0 = B_used` logs `E(r0)=0` (unreachable for `m=1,2`); both end `pending` if unpromoted. |
| 12 | 15 consecutive reviewer-defect reviews (`r0+1..r0+15` all `D`) | Zero candidates/votes; TTL still advances; entries expire at `r0+15` with `supports_at_expiry=0`. |
| 13 | `Qmax=450` and `Kmax=900` capacity boundaries | Expiry precedes insertion at step 16 keeping `|Q| <= 450` (never 480); 30×30 gives `cumulative_created == 900 == Kmax`. |
| 14 | Exact deterministic distance & tie-breaking | Inclusive `<= epsilon_corr` matches, `>` rejects; exact FP32 ties break identically by `(distance, entry_id, input_patch_idx)` across repeated runs. |
| 15 | Distinct-cluster vs repeated-review counting | `geometric_support_opportunity_count` counts distinct non-origin clusters in TTL with reviewer-`N` and `>=1` `gated_top30` patch within `epsilon_corr` (ignoring competition); `assignment_realized_support_count` tracks greedy winners separately. |
| 16 | Support patch rejected for one entry, accepted by another | `p` failing `e1` (pre-filter or inline re-check) is not discarded; matches `e2` and is then consumed/discarded. |

- **Additional `S8` evaluation/metric tests:**
  - Strict `>` retrospective ROC (`TPR@FPR` and `FPR@TPR`), tie counts, sentinel boundaries, zero silent interpolation.
  - 3-tuple `(origin; s1, s2)` (`m=2`) and 2-tuple `(origin; s1)` (`m=1`) promotion labels.
  - **Exact external-sort Pixel AP vs `sklearn.metrics.average_precision_score` (`abs diff <= 1e-12`):** deliberate ties, chunk-boundary ties, IEEE-754 `-0.0` vs `+0.0`, all-zero normal masks, single-pixel defects, extreme score distributions, non-finite/`total_pos==0` hard-fail, temp directory strictly outside Git, `finally` cleanup leaves `0` temp files (including under simulated exception).
  - **`OD-28` bootstrap replay:** `B_boot=2,000`, `PCG64`, identical resampled cluster IDs across arms/noises/seeds, averaging seeds within category then equal-weight across categories.
  - **Zero-denominator G3 tests:** `N_norm_correct == 0` or `N_admit_C == 0` yields undefined/FAIL (never pass).

## 7. Pilot gates (`OD-09` — structure locked; ALL numeric floors/cutoffs OPEN until pre-S9 `v0.98-gates-locked`)

Pilot uses two disjoint categories (`OD-08` Option P-1) and `Fit-20` for primary `G1`–`G3` (`Fit-40` sensitivity). **Locked strictly post-`S7` and pre-`S9` with zero pilot or confirmatory Eval outcomes visible.** Pilot outcomes at `S11` evaluate **already-locked** gates; they never set or adjust thresholds.

- **G1 (exposure adequacy):** structural checks on `B_used`, reviewed true defects, and reviewed true normals under operational closed-loop exposure (plus common-queue diagnostic). Exact numeric cutoffs and block aggregation: **`[PENDING PRE-S9 LOCK]`**.
- **G2 (poisoning positive control — Frozen-A common-queue replay, `OD-27`):** paired `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` and paired Pixel AP delta (`PixelAP_B(100%,10%) - PixelAP_B(0%,10%)`), with identical reviewed images and deterministic paired draws (never Arm B vs Frozen A). Closed-loop results retained separately as operational diagnostics. Required telemetry: realized false-normal reviews, `OD-12` on-/off-mask proxies (counts and fractions), image AUROC and Pixel AP, and individual category-seed blocks. Exact numeric drop cutoffs, admission floor, and block aggregation: **`[PENDING PRE-S9 LOCK]`**. Failure means poisoning was not demonstrated under pilot conditions, not disproved in general.
- **G3 (hardened anti-freeze under `(0%, 0%)`):** uses exact definitions in `01_EVALUATION_AND_STATISTICS.md` §8.3: `N_norm_correct`, `N_promo_D`, `U_promo_D` (supporting images never count as originating images for entries they support), and `R_D_to_C = N_promo_D / N_admit_C` (Frozen-A common-queue theoretical upper bound `<= 1/(1+m)` — `1/3` for `m=2`, `1/2` for `m=1`; not applicable to diverging closed-loop queues). Always report numerators and denominators; zero denominators are undefined and **FAIL**. Acceptance requires a **co-joint** relative ratio (`R_D_to_C >= theta_rel`) **and** absolute adaptation floor (`N_promo_D >= K_min` and/or `U_promo_D >= U_min`), plus the `H4` non-inferiority/utility structure (`OD-17`). **`theta_rel`, `K_min`, `U_min`, and `delta_AUC` are NOT invented here — `[PENDING PRE-S9 LOCK]`.**

A failed pre-locked gate at `S11` pauses progression for diagnosis. Any resulting change requires a controlled protocol amendment (`v1.1`, ...) and leaves pilot categories permanently development-only.

## 8. Acceptance evidence

Every milestone acceptance report must include commands, pinned versions, test counts, failure logs, artifact hashes, parity denominators/flip counts, temp-file cleanup confirmation, and a concise note on what the tests do and do not establish.
