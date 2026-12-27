# Testing, Numerical Parity and Acceptance Gates

**Status:** Proposed validation contract; numerical limits must be finalized before implementation.

## 1. Testing layers

- **Unit tests:** pure functions and invariants for hashes, preprocessing, quantiles, candidate sort, queue, reviewer draws, matching and TTL.
- **Golden tests:** fixed images/features with expected shapes, selected patch IDs, threshold ranks and event logs.
- **Integration tests:** Fit → memory → Cal → stream → review → update → Eval on a tiny synthetic dataset.
- **Numerical parity tests:** upstream CPU, local CPU/MPS, matrix search vs SciPy and cache round-trips.
- **Determinism tests:** same config/seeds/device/thread settings generate identical discrete decisions and metrics within stated tolerance.
- **Failure tests:** corrupt cache, missing image/mask, stream exhaustion, duplicate cluster, empty mask, nonfinite vector, duplicate support and TTL edge cases.

## 2. Data tests

- Every image has one valid stable ID and label.
- Every mask maps to exactly one image and matches expected shape after preprocessing.
- Cluster members are never split across partitions; complete-linkage/diameter-bounded clustering (`OD-18`, 28 Dec 2026) and canonical lowest-lexical-path representative retention (`OD-07`, 28 Dec 2026) with excluded members preserved in the audit manifest.
- `split_seed=0` fixed across runs (`OD-10`, 28 Dec 2026); Fit-20 is a deterministic nested prefix/subset of Fit-40.
- `anomaly_cap = max(0, A_eff - 50)` (`OD-06`, 28 Dec 2026) with insufficient categories flagged rather than silently substituted or Eval reduced.
- Cal is normal-only and disjoint.
- Stream prevalence equals 10% exactly where k permits (`9k` normals, `k` anomalies).
- Eval is disjoint and untouched.
- Count arithmetic sums to verified effective counts.

## 3. PatchCore tests

- Check checkpoint hash and exact enum.
- Assert layer2/layer3 output shapes for each target geometry.
- Assert patch grid and embedding dimensions.
- Compare selected feature vectors against pinned upstream implementation on a small fixture.
- Check squared-L2 convention (no unintended square root).
- Verify image score is max patch score and maps follow pinned upsampling/smoothing behaviour.
- Verify coreset size and deterministic selected indices with both NumPy and Torch RNG seeded.

Proposed numerical gates from M0.4.1 are candidates: CPU parity relative L2 <=1e-6; MPS vs CPU relative L2 and max-abs <=1e-4 with zero alarm/candidate flips; exact-search vs SciPy relative error <=1e-5 and zero decision changes. These must be checked against the metric scale and exact denominator definition before being frozen.

## 4. Calibration tests

- Quantile uses the pinned NumPy version and `method="higher"`.
- Test expected order indices for n=100 and n=150.
- Test ties and strict inequality (`>`).
- Assert `tau_patch <= tau0` for same calibration maxima.
- Assert candidate ordering uses descending d² and ascending patch index on ties.
- Verify Cal/Eval identity disjointness.
- Cross-label duplicate clusters are excluded.
- Test `OD-02` epsilon estimator (`02_ALGORITHM_SPECIFICATION.md` §4b) on a tiny synthetic emitting-cluster fixture where expected per-candidate `np.quantile(..., alpha_sup, method="higher")` values, within-cluster medians, across-cluster median, tie handling, FP32 cast, `M_cal`, and `K` are exact; verify `M_cal < 2` raises/flags the `OD-03` fallback trigger instead of dividing or indexing empty arrays.

## 5. Queue and reviewer tests

- FIFO ordering independent of true labels.
- No non-alert enters review queue.
- Review budget decrements for every reviewed alarm regardless of reviewer output.
- Stream exhaustion reports `B_used` accurately.
- Reviewer draw is deterministic and domain-separated by error type.
- Potential common-random-number draws are reproducible; closed-loop realized event counts may differ due queue divergence.
- Hidden labels are unavailable to queue and policy interfaces.
- Immediate sequential review (`OD-23`, 28 Dec 2026): alarm at image `t` is reviewed and policy updates complete before image `t+1` is scored; after `B=30` reviews, scoring continues without further reviews or TTL advancement.

## 6. Quarantine tests (specification only; do not implement yet)

Canonical rules under test: [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md) §§5, 9–12. Core invariants plus the 16 required synthetic edge cases and expected outcomes:

| # | Synthetic edge case | Expected outcome |
|---:|---|---|
| 1 | Ineligible closest entry followed by an eligible alternative entry (`p` from `c_in` is closest to `e1`, where `c_in` is origin or already in `e1.support_cluster_ids`, and also within `epsilon_corr` of `e2`) | `(e1, p)` excluded in pre-filtering (logged as ineligible); `p` remains eligible, matches `e2`, increments `e2` support by 1, and is consumed/discarded. |
| 2 | Multiple gated patches from one cluster matching the same entry (`p1`, `p2` from `c_in` both within `epsilon_corr` of `e1`) | Winning pair (lowest distance / tie-break) adds exactly **1** vote from `c_in` to `e1`; `e1.support_cluster_ids` gains 1 member (not 2); the second patch is blocked from `e1` by inline eligibility re-check and remains free for other eligible entries or new insertion. |
| 3 | Single patch competing for multiple eligible entries (`p` within `epsilon_corr` of both `e1` and `e2`) | `p` is assigned solely to the winning entry under `(distance, entry_id, input_patch_idx)`; `p` is immediately consumed/discarded; the losing entry receives 0 votes from `p` and records a patch-competition loss event. |
| 4 | Repeated `cluster_id` at different review steps (e.g., `c_in` appears at `r1` and again at `r2 > r1` in a synthetic fixture simulating non-deduped cluster retention) | `c_in` can support a given entry `e` at most once across the entire run; at `r2`, `(e, p)` is excluded as `already_supported_cluster`, support count does not increment, and `e` does not prematurely promote. |
| 5 | Non-promoting support-patch fate after entry expiry (under `m=2`, `p` from `c2` supplies vote #1 to `e1`, then `e1` expires at `r0+15`) | `p` is consumed/discarded immediately at vote #1 (does **not** enter `Q` as a new entry and cannot vote again); upon `e1` expiry, `e1` records `supports_at_expiry=1` and `p`'s consumed-patch record is back-filled with `supported_entry_eventual_fate=expired`. |
| 6 | Three clusters with support distributed across sibling quarantine entries (`c1` creates sibling entries `e1`, `e2`; `c2` matches `e1` only; `c3` matches `e2` only under `m=2`) | Neither `e1` nor `e2` reaches 2 distinct votes; zero promotions occur despite 3 distinct clusters; split-vote dilution telemetry flags `e1`/`e2` from the same `origin_image_id` holding 1 vote each from distinct clusters. |
| 7 | Gated `top30` candidate scope (incoming image has an ungated patch `d2(p, M0) <= tau_patch` or a gated patch ranked 31st by descending `d2(p, M0)`) | Neither patch appears in `gated_top30`; neither may supply a support vote nor insert a new `Q` entry; rank-then-gate order (sort descending `d2(p, M0)`, tie-break ascending `patch_idx`, slice 30, filter `> tau_patch`) is verified exactly. |
| 8 | Duplicate `image_id` processing prevention (fixture attempts to pass the same `image_id` twice into the stream/review loop) | Runtime raises/hard-fails on duplicate `image_id`; an image is never reviewed or processed twice within one run. |
| 9 | Final eligible TTL support vote and expiry ordering (`e1` created at `r0`, receives its `m`-th vote at `r = r0 + 15`; sibling `e2` created at `r0` remains at `m-1` votes) | Matching and promotion run **before** expiry on step `r0 + 15`: `e1` promotes its **original** FP32 vector byte-for-byte/array-equal and is marked `promoted`; `e2` is marked `expired` at the end of `r0 + 15` with zero post-expiry promotion possible. |
| 10 | Post-budget TTL freeze and pending state (`B_used = 30` reached while active entries remain in `Q`, followed by 20 more stream images including alarms) | Unreviewed post-budget alarms do **not** advance `r` or TTL; active entries remain `status=pending` (right-censored), not `expired`, with `pending_at_horizon_E_r0 = min(15, B_used - r0)` logged; consumed patches pointing to them record `supported_entry_eventual_fate=pending`. |
| 11 | `r0 = B_used - 1` and `r0 = B_used` horizon boundaries (`B_used = 30` or stream-exhausted `B_used < 30`) | Entry created at `r0 = B_used - 1` logs `E(r0) = 1` (reachable for `m=1`, structurally unable to reach `m=2`, ends `pending` if unpromoted); entry created at `r0 = B_used` logs `E(r0) = 0` (unreachable for both `m=1` and `m=2`, ends `pending`). |
| 12 | Fifteen consecutive reviewer-defect reviews (`r0+1 .. r0+15` all labelled `D`) | Zero candidates/votes are generated; every step still advances TTL; all entries created at `r0` expire at end of `r0 + 15` with `supports_at_expiry=0`. |
| 13 | `Qmax=450` and `Kmax=900` capacity boundaries (16 consecutive reviewer-normal alarms each inserting 30 unmatched entries; then 30 total alarms each inserting 30 unmatched entries) | At step 16, expiry of step 1 (30 entries) executes **before** step 16 inserts 30 new entries, keeping peak `|Q| <= 450` (never transiently 480); over 30 reviews, `cumulative_created == 900 == Kmax` (distinct from max comparisons per step `450 × 30 = 13,500`). |
| 14 | Exact deterministic distance and tie-breaking (identical FP32 squared-L2 distances across two entries and two incoming patches) | Inclusive boundary `<= epsilon_corr` matches and `>` rejects; exact ties resolve deterministically by `(distance, entry_id, input_patch_idx)` identically across repeated runs. |
| 15 | Distinct-cluster vs duplicate-review structural-promotability counting (2 later normal-labelled reviews share 1 `cluster_id`, or 1 review has no gated patch within `epsilon_corr`) | `geometric_support_opportunity_count` counts **only distinct non-origin clusters** within `[r0+1, min(r0+15, B_used)]` with a reviewer-normal alarm and ≥1 `gated_top30` patch within `epsilon_corr` (yielding 1, not 2, for repeated cluster and 0 when outside `epsilon_corr`); `assignment_realized_support_count` tracks actual winning greedy matches separately. |
| 16 | Support patch rejected for one entry but accepted by another (patch `p` from `c_in` fails eligibility on `e1` — either origin/already-supported or `e1` gains `c_in` earlier in the greedy loop — while `e2` remains eligible and within `epsilon_corr`) | `p` is **not** discarded upon failing `e1`; `p` subsequently matches `e2`, increments `e2` support by 1, and is consumed/discarded after assignment to `e2`. |

Also verify: new entries inserted at step 8 cannot support themselves on creation; reviewer-labelled-defect alarms never supply support votes; promotion appends original `entry.vector` (never the support vector); and replay produces identical discrete event logs.

## 7. Pilot gates (provisional)

Pilot uses separate categories and Fit-20 for primary G1–G3; Fit-40 is sensitivity. Current candidates:

- G1: adequate alarm and review exposure; M0.4.1 proposed mean `B_used >=24/30`, mean reviewed true defects >=8 and true normals >=8 per category/seed aggregation.
- G2 (poisoning positive control, common-queue replay): replace the confounded Arm B vs. Frozen Arm A comparison with the paired poisoning-specific comparison `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and correspondingly the paired Pixel AP difference `PixelAP_B(100%,10%) - PixelAP_B(0%,10%)`). Use common-queue replay as the G2 mechanism-exposure test, with identical reviewed input images and deterministic paired random draws. Retain closed-loop results separately as operational diagnostics, not as the G2 comparator. Proposed numerical thresholds remain provisional and unapproved (`OD-09`): image AUROC drop >=0.020 (`Pi(100) <= -0.020`) or Pixel AP drop >=0.030 (`PixelAP_B(100%,10%) - PixelAP_B(0%,10%) <= -0.030`), plus at least one on-mask-proxy poison admission. Required G2 telemetry: realized false-normal reviews; on-mask and off-mask admission proxies (counts alongside fractions); image AUROC and Pixel AP (for both `(100%,10%)` and `(0%,10%)` plus paired deltas); and individual category-seed block results. Block aggregation and final threshold approval remain owner decisions (`OD-09`). Failure of G2 means this setup did not demonstrate poisoning under the pilot conditions; it does not disprove the general possibility of memory poisoning.
- G3: under `(0%,0%)`, either >=15% of unique correctly reviewed normal-alarm images (actual normal, detector alarm, reviewer says normal) contribute >=1 promoted patch, or Arm D promoted patches are >=10% of Arm C admissions; Arm D AUROC must be at least Arm A AUROC minus 0.010. A zero denominator fails the first branch; zero Arm C admissions makes the second branch undefined and it cannot pass. Aggregation across pilot blocks still needs owner approval.

A failed gate pauses the relevant stage and requires diagnosis. It does not automatically justify lowering quorum or changing epsilon. Any change must be dated, justified and locked before confirmatory data are touched.

## 8. Acceptance evidence

Every milestone acceptance report must include commands, versions, test counts, failure logs, artifact hashes and a concise explanation of what the tests do and do not establish. A green test suite cannot establish scientific validity by itself.
