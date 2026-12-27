# Algorithm Specification and Invariants

**Status:** Provisional specification; unresolved choices are parameterized and blocked from implementation.

## 1. Feature representation

Use a pinned upstream PatchCore-compatible WideResNet50-2 pipeline with `layer2` and `layer3`, `patchsize=3`, `patchstride=1`, pretraining embedding dimension 1024 and target embedding dimension 1024. Exact layer interpolation, mapping modules, aggregation order, map upsampling and smoothing are tied to the pinned source commit and must be verified by tests.

Each image is mapped to a patch matrix `P_x` with shape `[num_patches, 1024]`, plus a stable patch index and grid coordinate. All cached embeddings are FP32 unless an explicitly approved precision experiment passes decision-level parity.

## 2. Squared-L2 distance

For patch vector p and memory matrix M:

`d2(p,M) = min_m sum_j (p_j - m_j)^2`

Use squared Euclidean distance (no square root) consistently in scoring, thresholds, matching and logs. An exact-search implementation may use chunked matrix multiplication with norm expansion and clamp tiny negative roundoff to zero. Validate against a float64 SciPy reference on fixed test fixtures. “Exact” means algorithmically exhaustive over the selected vectors, not bitwise exact floating-point arithmetic.

## 3. Image score

`score(x,M) = max_i d2(p_i,M)` (AN-1 maximum patch score). Verify all distances are finite and nonnegative. Ties must be deterministic through stable patch index or index ordering where top-k candidate selection is required.

## 4. Thresholds

Cal-only image maximum scores sorted ascending. Proposed thresholds use NumPy `method="higher"`: q=.90 for `tau0`, q=.80 for `tau_patch`. The same score vector is used for both. Alarm and novelty conditions use strict `>`. Report count equal to each threshold and distribution of calibration scores.

## 5. Candidate selection

For every alarm reviewed as normal:

1. Compute every patch's squared-L2 distance against immutable `M0`.
2. Sort descending by distance, tie-break ascending patch index.
3. Take at most 30 candidates.
4. B admits all selected vectors.
5. C and D retain only vectors with `d2(p,M0) > tau_patch`.

Candidate selection uses `M0`, not current dynamic memory, so arms compare a fixed novelty reference. Current memory determines image alarm scores. Log candidate distances against both M0 and current memory for diagnostic coverage.

## 6. Four memory policies

- A: `M_dyn` remains empty.
- B: append all top-30 selected vectors for each reviewed-normal alarm.
- C: append only gate-passing vectors.
- D: quarantine gate-passing vectors; promote only original candidate after independent support reaches approved quorum.

All policies keep model weights frozen. Any memory deduplication policy is unresolved; do not silently skip or merge vectors. Record duplicates/near-duplicates against M_dyn.

## 7. FIFO queue and review budget

Process the stream in deterministic order. For each image, compute current-memory score. If score exceeds `tau0`, enqueue its identifier and score. Review alarms FIFO. Review budget counts every reviewed alarm independent of the simulated label. Stop once B=30 reviews are processed or stream exhaustion occurs. Stream exhaustion is a valid outcome; report `B_used`.

The queue must not inspect true labels to decide whether an image is enqueued or its position. The reviewer simulator uses true label only after a queued image is selected. Review-service timing is an owner confirmation (OD-23); recommended simple rule is immediate review of each alarm before scoring the next stream image until B=30, then no further reviews while scoring continues.

## 8. Reviewer simulation

For a reviewed image with true label D, produce reviewer label N with probability `eta_D_to_N`; otherwise D. For a reviewed image with true label N, produce reviewer label D with probability `eta_N_to_D`; otherwise N. Store potential random draws deterministically by error type and stable image/cluster ID so common-random-number comparisons are possible. Closed-loop realized reviewed sets may differ across arms and therefore need not have nested realized errors.

## 9. Quarantine state

Entry fields:

- `entry_id` (deterministic unique ID within run);
- `vector` (original candidate FP32 vector);
- `origin_image_id`, `origin_cluster_id`, `origin_patch_idx`;
- `step_added`;
- `support_cluster_ids` (set, excluding origin);
- `status` (pending/promoted/expired);
- optional audit distances and candidate metadata.

Support rules:

- Match using squared L2 `<= epsilon_corr`.
- Exclude same source cluster as origin.
- One source cluster supports an entry at most once.
- Each incoming patch may vote for at most one entry.
- An incoming image may support multiple entries only with distinct patches.
- Resolve competing matches deterministically by `(distance, entry_id, input_patch_idx)` subject to one-to-one patch use.
- Promote original quarantined vector, not support vector.

Quorum m is the number of additional independent support clusters beyond origin. `m=2` (three total clusters) is provisional; `m=1` (two total) is an unresolved alternative. TTL=15 subsequent reviewed steps is provisional.

## 10. TTL semantics

A review step increments for every reviewed alarm, including a reviewer-labelled-defect alarm. An entry created at r0 is eligible on r0+1 through r0+15. At r0+15 it may receive its final support and be promoted before expiry; if not promoted, it expires at the end of that step. New entries are inserted after matching/promotion/expiry so they cannot self-support on creation.

The implementation must have a unit test covering creation at r0, eligibility at each subsequent step, final-step promotion, final-step expiry, and reviewer-labelled-defect steps advancing TTL.

## 11. Telemetry for quarantine

Per run and entry: created, supports by distinct source cluster, support true labels, eligible opportunities, promotion step, expiry step, pending at stream end, supports at expiry, structural promotability (at least m later eligible normal-labelled reviews), origin mask-overlap proxy and supporting-image mask-overlap proxy. Report on-mask and off-mask strata with caveat that masks are only spatial proxies.

## 12. State invariants

- `M0` is immutable.
- `M_dyn` contains only vectors admitted by the arm's rule.
- No hidden ground-truth access in queue or policy.
- No source cluster supplies multiple votes to one entry.
- No incoming patch votes for multiple entries.
- Promoted vector equals original quarantined vector byte-for-byte/array-equal.
- No entry is promoted after expiry.
- No Eval features/labels enter memory, thresholds or epsilon.
- Replaying the same config, manifests, seeds, code and device/thread configuration reproduces the same discrete decisions.
