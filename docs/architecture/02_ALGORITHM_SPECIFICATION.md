# Algorithm Specification and Invariants

**Status:** Provisional specification — **single canonical source of truth** for operational step order, rank-then-gate candidate selection, `OD-02` epsilon estimator mechanics, matching, support-patch disposal, TTL, capacity bounds, horizon semantics, and state invariants. Unresolved owner decisions (`OD-01` formal confirmation, `OD-03`, `OD-08`, `OD-09`, `OD-11`, `OD-12`, `OD-13`, `OD-14`–`OD-17`, `OD-19`, `OD-21`) remain parameterized and blocked from implementation. **The protocol is not frozen.**

## 1. Feature representation

Use a pinned upstream PatchCore-compatible WideResNet50-2 pipeline with `layer2` and `layer3`, `patchsize=3`, `patchstride=1`, pretraining embedding dimension 1024 and target embedding dimension 1024. Exact layer interpolation, mapping modules, aggregation order, map upsampling and smoothing are tied to the pinned 40-character source commit and must be verified by tests.

Each image is mapped to a patch matrix `P_x` with shape `[num_patches, 1024]`, plus a zero-based stable row-major `patch_idx` and grid coordinate. All cached embeddings are FP32 unless an explicitly approved precision experiment passes decision-level parity.

## 2. Squared-L2 distance

For patch vector `p` and memory matrix `M`:

`d2(p, M) = min_m sum_j (p_j - m_j)^2`

Use squared Euclidean distance (no square root) consistently in scoring, thresholds, calibration, matching, and logs. An exact-search implementation may use chunked matrix multiplication with norm expansion and clamp tiny negative roundoff to zero. Validate against a float64 SciPy reference on fixed test fixtures. "Exact" means algorithmically exhaustive over the selected vectors, not bitwise exact floating-point arithmetic.

## 3. Image score

`score(x, M) = max_i d2(p_i, M)` (AN-1 maximum patch score). Verify all distances are finite and nonnegative. Ties must be deterministic through stable `patch_idx`.

## 4. Calibration thresholds (`tau0`, `tau_patch`)

Compute image maximum scores against immutable `M0` for disjoint normal `Cal` clusters only. Sort ascending as `s_(1) ... s_(n)`. Use the pinned NumPy version with `np.quantile(scores, q, method="higher")`:

- `tau0 = np.quantile(scores, 0.90, method="higher")`
- `tau_patch = np.quantile(scores, 0.80, method="higher")`
- Alarm condition: current-memory score `s_t(x) > tau0` (strict inequality).
- Patch novelty gate: `d2(p, M0) > tau_patch` (strict inequality).
- Quarantine match condition: `d2(p, q.vector) <= epsilon_corr` (inclusive inequality).

For `n=150`, `method="higher"` selects 0-based index `ceil(149 * q)`: 136th ordered value (`q=0.90`) and 121st (`q=0.80`), leaving 29 emitting clusters when there are no ties. For `n=100`, it selects the 91st and 81st ordered values, leaving 19 emitting clusters when there are no ties. Report exact tie counts at both thresholds.

Because `tau_patch <= tau0`, memory is append-only, and image scoring is maximum patch score, any image alarming under `M_t` has at least one patch with `d2(p, M0) > tau_patch`. Under rank-then-gate selection (§5), rank 1 is guaranteed to exceed `tau_patch`, so at least one gated candidate exists (this does **not** guarantee overlap with a ground-truth defect).

## 4b. Epsilon calibration estimator (`OD-02`, owner-approved 28 December 2026)

- **Owner-approved `alpha_sup` values:** primary `alpha_sup = 0.20`; sensitivity `0.30` and `0.50`. *(Formal standalone sign-off of estimator form `OD-01` remains pending freeze confirmation; fallback rule `OD-03` remains unresolved.)*
- **Eligible calibration pool:** normal `Cal` clusters (one canonical representative per cluster per `OD-07`) whose selected top-30 M0-novel patches (§5) contain at least one patch strictly passing `d2(p, M0) > tau_patch`. Let `C_emit` be this ordered set of emitting clusters and `M_cal = |C_emit|`. (If `M_cal < 2`, or if a fallback trigger defined under unresolved `OD-03` fires, cross-cluster calibration is invalid/unstable and `OD-03` governs.)
- **Cross-cluster distances:** for each emitting cluster `c in C_emit` and each gated top-30 candidate patch `q` of `c`, for every other emitting cluster `c' in C_emit \ {c}`, compute in FP32 squared-L2:

  `d_{c'}(q) = min_{p in gated_top30(c')} d2(q, p)`

  This yields exactly `K = M_cal - 1` cluster-level minimum distances (one vote-distance per distinct deduplication-defined emitting cluster; zero self-cluster pairs).
- **Order-statistic method:** sort the `K` values ascending and compute the per-candidate distance threshold using the pinned NumPy convention aligned with `tau0`/`tau_patch`:

  `eps_c(q) = np.quantile(d_cluster, alpha_sup, method="higher")`

  Specifically, on 0-indexed sorted array `d[0] ... d[K-1]`, `method="higher"` selects index `ceil((K - 1) * alpha_sup)`. Illustrative index positions with no ties:
  - Tier A (`Cal = 150`, `M_cal = 29`, `K = 28`): `ceil(27 * 0.20) = 6` (7th smallest of 28 distances).
  - Capsules (`Cal = 100`, `M_cal = 19`, `K = 18`): `ceil(17 * 0.20) = 4` (5th smallest of 18 distances).
- **Aggregation order:**
  1. **Within cluster:** `eps_c = np.median([eps_c(q) for q in gated_top30(c)])`.
  2. **Across clusters:** `epsilon_corr_raw = np.median([eps_c for c in C_emit])`.
  3. **Precision cast:** cast final `epsilon_corr = float32(epsilon_corr_raw)` for FP32 matching comparisons (`d2 <= epsilon_corr`). Record both `epsilon_corr_raw` (FP64) and `epsilon_corr` (FP32) in calibration metadata.
- **Deterministic tie behaviour:** `np.quantile(..., method="higher")` returns the exact array element at index `ceil((K - 1) * alpha_sup)` with no interpolation or RNG. `np.median` sorts values ascending and returns the arithmetic mean of the two middle values for even counts. No randomness participates in calibration.
- **Required diagnostics:** record `M_cal`, `K`, tie counts, per-candidate empirical Cal support-rate distribution at `epsilon_corr`, and whether any `OD-03` fallback triggered.
- **Mandatory interpretation limits:** `alpha_sup` is a **normal-only calibration similarity quantile**, **not** an operational promotion or support probability and **not** a defect false-promotion probability. The emitting Cal pool is small (~29 Tier A / ~19 Capsules assuming no ties) and structurally differs from the alarm-driven review queue and greedy 1-to-1 matching competition. Normal-only Cal cannot estimate false corroboration among recurring real defects.

## 5. Candidate selection (exact rank-then-gate semantics)

For every alarmed image reviewed as **normal**, construct candidates deterministically against immutable `M0` (not `M_dyn`):

1. **Compute distances:** for every patch `p_i` in the image, compute `d2(p_i, M0)` in FP32.
2. **Rank first:** sort all patches ascending by `(-d2(p_i, M0), patch_idx)` (descending squared-L2 distance, tie-breaking ascending zero-based `patch_idx`).
3. **Truncate to top-30:** take at most the first 30 patches (`top30`).
4. **Apply arm rule (gate second for C/D):**
   - **Arm A (Frozen):** admit nothing; `M_dyn` stays empty.
   - **Arm B (Ungated immediate):** admit all `top30` patches into `M_dyn`.
   - **Arm C (Gated immediate):** retain only patches in `top30` strictly satisfying `d2(p, M0) > tau_patch`; append them to `M_dyn`.
   - **Arm D (Gated quarantine):** retain the exact same `gated_top30` subset (`p in top30` and `d2(p, M0) > tau_patch`). This subset is the **sole** eligible candidate set for both Arm D incoming support votes and new quarantine insertions.

Candidate selection uses immutable `M0` so all arms share a fixed novelty reference; current memory `M_t = M0 ∪ M_dyn` determines image alarm scores. Log candidate distances against both `M0` and `M_t`. Any memory deduplication policy against `M_dyn` remains unresolved; do not silently skip or merge admitted vectors.

## 6. Four memory policies

- **A — Frozen:** `M_dyn` remains empty.
- **B — Ungated immediate:** append all `top30` vectors for each reviewer-normal alarm.
- **C — Gated immediate:** append `gated_top30` vectors for each reviewer-normal alarm.
- **D — Gated quarantine:** hold `gated_top30` vectors in quarantine `Q`; promote only the original quarantined FP32 vector after distinct deduplication-defined source-cluster support reaches quorum `m` within `TTL=15` subsequent reviewed alarms.

All policies keep backbone weights frozen and `M0` immutable.

## 7. FIFO queue, review budget, and immediate sequential service (`OD-23`, owner-approved 28 December 2026)

Process stream images in predeclared deterministic order, verifying each `image_id` is processed at most once per run. Under **owner-approved `OD-23` (immediate sequential review)**:

1. Score the next stream image `x` against current memory `M_t`.
2. If `score(x, M_t) <= tau0`, do not enqueue or review `x`; move to the next stream image.
3. If `score(x, M_t) > tau0` and `B_used < B` (`B = 30`): enqueue `x`, immediately dequeue and process it FIFO as review step `r = B_used + 1` (executing §10 completely, including any resulting `M_dyn` promotion) **before** scoring the next stream image.
4. Once `B_used == B` (`30`), continue scoring remaining stream images without enqueueing, reviewing, advancing `r`, or advancing TTL. If the stream ends with `B_used < 30`, record the actual `B_used`; do not synthesize reviews.

No delayed-review backlog is modelled in the primary study. The queue must never inspect ground-truth labels to decide enqueueing, ordering, or review selection. Common-queue replay is a **diagnostic** mode using a shared reference alarm sequence and identical reviewed inputs/draws; it does not replace closed-loop operational results.

## 8. Reviewer simulation

For a reviewed image with true label `D`, emit reviewer label `N` with probability `eta_D_to_N`; otherwise `D`. For a reviewed image with true label `N`, emit reviewer label `D` with probability `eta_N_to_D`; otherwise `N`. Generate potential random draws deterministically via domain-separated seeds keyed by category, master seed, stable image/cluster identity, and error type so common-random-number comparisons are reproducible. Closed-loop realized reviewed sets may diverge across arms and therefore need not have nested realized errors.

## 9. Quarantine state, matching procedure, and support-patch disposal

### 9.1 Entry fields

Each quarantine entry in `Q` stores:

- `entry_id`: deterministic unique within-run identifier derived from `(run_id, step_added, origin_image_id, origin_patch_idx)`;
- `vector`: immutable original candidate FP32 vector (`[1024]`);
- `origin_image_id`, `origin_cluster_id`, `origin_patch_idx`;
- `step_added`: 1-indexed review step `r0` at creation;
- `support_cluster_ids`: set of distinct non-origin `cluster_id` values accepted via canonical matching;
- `support_events`: ordered list of `(step, support_image_id, support_cluster_id, input_patch_idx, distance)`;
- `status`: `pending` | `promoted` | `expired`;
- offline-only audit fields (origin/support true labels and mask-overlap proxies; inaccessible to runtime policy).

### 9.2 Owner-approved quorum and TTL (`OD-04`, `OD-05`, 28 December 2026)

- **Primary quorum (`OD-04`):** `m = 2` (two additional distinct supporting deduplication-defined source clusters beyond the origin cluster; three distinct clusters total).
- **Sensitivity quorum (`OD-04`):** `m = 1` (one additional distinct supporting cluster beyond the origin; two distinct clusters total).
- **Caveat:** distinct deduplication-defined source clusters are **not** guaranteed to be statistically independent observations or distinct physical specimens; recurring defect subtypes can still corroborate under `m=2`.
- **TTL (`OD-05`):** primary `TTL = 15` subsequent reviewed alarms. Origin review `r0` does not count.

### 9.3 Canonical 11-step matching procedure (owner-approved 28 December 2026)

1. Only reviewer-**normal** incoming images may provide support. (Reviewer-labelled defects provide zero candidates and zero votes.)
2. Restrict support candidates to the incoming image's `gated_top30` patches (§5: ranked descending by `d2(p, M0)`, tie-broken ascending by `patch_idx`, truncated to 30, then strictly passing `d2(p, M0) > tau_patch`).
3. Build candidate patch-to-entry pairs `(entry, patch)` over all currently active (`pending`) entries in `Q` and all `gated_top30` patches with FP32 squared-L2 distance `d2(patch, entry.vector) <= epsilon_corr`.
4. **Pre-filter ineligible pairs** before sorting: exclude any pair where `incoming_cluster_id == entry.origin_cluster_id` or `incoming_cluster_id in entry.support_cluster_ids`. *(Note: log excluded ineligible pairs for telemetry.)*
5. Sort remaining eligible pairs ascending by `(distance, entry_id, input_patch_idx)`. *(Tie-break determinism note: if `entry_id` is a SHA-256 hex digest, exact FP32 distance ties break deterministically by `entry_id`, not oldest-first age; document exact `entry_id` serialization in config/code.)*
6. Greedily assign each incoming patch to **at most one** entry (track `consumed_patch_idxs`).
7. Ensure each entry receives **at most one vote from a given source cluster** (within the run and within the current step).
8. **Re-check entry eligibility inline during greedy assignment:** skip a pair if `incoming_cluster_id` is now already in `entry.support_cluster_ids` (added by an earlier accepted pair from the same image in this step).
9. **Support-patch disposal (owner-approved 28 December 2026):** immediately consume and discard each assigned patch as soon as it casts a support vote. This applies **even when the supported entry does not immediately promote, later expires, or remains pending**. A consumed patch cannot vote again and cannot initialize a new quarantine entry. Record the patch's identity, `supported_entry_id`, and (upon resolution or run end) the eventual fate (`promoted` / `expired` / `pending`) of its supported entry.
10. Unmatched `gated_top30` patches (those never assigned in steps 6–9) may initialize new `pending` quarantine entries in step 8 of §10.
11. **No wasted eligibility:** a patch excluded from one entry in step 4 or skipped in step 8 (because that pair was ineligible for that entry) **remains eligible** to match any other eligible entry later in the sorted pair list, or to initialize a new entry if left unmatched.

## 10. Canonical per-review state machine, TTL semantics, and post-budget freeze

This section is the **single authoritative operational step order** for every reviewed alarm `r` (`1 <= r <= B_used <= 30`):

1. **Advance review step:** increment `r ← r + 1` (equivalently `B_used ← r`). Every reviewed alarm advances `r`, including reviewer-labelled defects.
2. **Simulate reviewer label:** draw reviewer response (`N` or `D`) using hidden truth inside the reviewer simulator only.
3. **Branch on reviewer label:**
   - If reviewer label is **`D` (defect):** skip candidate selection, matching, support, and insertion; jump directly to **step 7 (TTL expiry)** (promotion check in step 6 is a no-op because zero votes were added).
   - If reviewer label is **`N` (normal):** proceed to step 4.
4. **Construct incoming candidates:** build `gated_top30` via rank-then-gate (§5). Record **geometric support opportunities** (§11.1) against currently active `pending` entries (before greedy competition).
5. **Match and consume (§9.3 steps 3–9):** filter ineligible pairs, sort by `(distance, entry_id, input_patch_idx)`, run greedy assignment with inline eligibility re-check, record accepted support votes and competition/lost-opportunity events, and immediately discard consumed support patches.
6. **Evaluate promotion (before expiry):** for every active `pending` entry whose `len(support_cluster_ids) >= m`, append `entry.vector` (the **original** quarantined FP32 vector, never the supporting vector) to `M_dyn`, mark `status = promoted`, record `promotion_step = r`, promotion delay `r - step_added`, and inter-vote delays, back-fill eventual fate `promoted` for its consumed support patches, and remove the entry from active `Q`.
   - *Final-step boundary:* an entry created at `r0` is eligible on steps `r0 + 1` through `r0 + 15`. On step `r = r0 + 15`, steps 5–6 execute **before** step 7, so it can receive its final support vote and be promoted before expiry.
7. **Expire unpromoted entries:** for every remaining `pending` entry with `r - step_added == TTL` (`r == step_added + 15`), mark `status = expired`, record `expiry_step = r` and `len(support_cluster_ids)` at expiry (`0` vs `1` under `m=2`), back-fill eventual fate `expired` for any consumed support patches pointing to it, and remove it from active `Q`.
8. **Insert unmatched new candidates (reviewer-`N` only):** for every patch in `gated_top30` **not** in `consumed_patch_idxs`, insert a new `pending` entry into `Q` with `step_added = r`, empty `support_cluster_ids`, and immutable copy of the patch's FP32 vector. **Newly inserted entries cannot support themselves on creation** because matching already ran in step 5. Assert `|Q| <= Qmax = 450` and `cumulative_created <= Kmax = 900`.
9. **Record step snapshot:** log `|Q|`, `|M_dyn|`, cumulative entries created, and memory state hash before scoring the next stream image.

**Post-budget and stream-end boundary (TTL freeze):**
- Once `B_used == B = 30` (or the stream is exhausted with `B_used < 30`), unreviewed post-budget alarms **do not advance `r` or TTL**.
- Any entry still active in `Q` at that point retains `status = pending` (right-censored), **not** `expired`. Back-fill eventual fate `pending` for any consumed support patches pointing to it.

## 11. Capacity bounds (`Qmax`, `Kmax`), horizon `E(r0)`, and support diagnostics

### 11.1 Capacity bounds and proof

- **`Qmax = 450`** is the maximum number of **concurrent `pending` entries** in `Q` at any point in a run.
- **`Kmax = 900`** is the maximum **cumulative number of quarantine entries created** during one run (`B <= 30` reviewed alarms × at most `30` new entries per review `= 900`). **Do not confuse `Kmax` with maximum patch-to-entry comparisons per step**, which can reach `450 × 30 = 13,500`.
- **Proof of `Qmax = 450`:** `Qmax` depends strictly on §10 executing **matching/promotion (steps 5–6), then expiry (step 7), then insertion (step 8)**:
  - At the start of any review step `r`, active entries come only from creation steps `[max(1, r - 15), r - 1]` — at most `15` prior steps × `30` entries/step `= 450` entries.
  - Step 7 removes every remaining unpromoted entry with `step_added == r - 15`, leaving active entries only from `[max(1, r - 14), r - 1]` — at most `14 × 30 = 420` entries.
  - Step 8 inserts at most `30` new entries from step `r`, giving at most `420 + 30 = 450` concurrent pending entries.
  - *(Counterexample if order is violated: inserting before expiring at `r = 16` can transiently produce `450 + 30 = 480 > Qmax`.)*

### 11.2 Remaining review horizon `E(r0)`

For an entry created at 1-indexed review step `r0` (`1 <= r0 <= B_used <= 30`), its remaining eligible review horizon before run end is:

`E(r0) = min(15, B_used - r0)`

- `1 <= r0 <= B_used - 15`: full window (`E(r0) = 15`); if unpromoted, ends `expired`.
- `B_used - 14 <= r0 <= B_used - 2`: right-censored (`2 <= E(r0) <= 14`); mathematically reachable for `m=1` and `m=2`, ends `pending` if unpromoted.
- `r0 = B_used - 1` (e.g., `r0 = 29` when `B_used = 30`): `E(r0) = 1`; reachable for `m=1`, **structurally unable to reach quorum for `m=2`**. Ends `pending` (right-censored), not `expired`.
- `r0 = B_used` (e.g., `r0 = 30` when `B_used = 30`): `E(r0) = 0`; **structurally unable to reach quorum for both `m=1` and `m=2`**. Ends `pending` (right-censored), not `expired`.

### 11.3 Geometric vs assignment-realized support diagnostics (replaces prior review-count definition)

Counting "later normal-labelled reviews" is insufficient because multiple reviews may share a cluster ID (if retained) and an image need not contain a patch within `epsilon_corr`. Two separate diagnostics are mandatory:

1. **Geometric support opportunity count (`geometric_support_opportunity_count`):** for each entry, count **distinct non-origin `cluster_id` values** within `[r0 + 1, min(r0 + 15, B_used)]` that produce a reviewer-**normal** alarm AND contain at least one `gated_top30` patch satisfying `d2(patch, entry.vector) <= epsilon_corr`. This diagnostic **ignores** 1-to-1 matching competition and must be labelled a geometric opportunity, **not** guaranteed operational support.
2. **Assignment-realized support count (`assignment_realized_support_count`):** count the **distinct non-origin `cluster_id` values** whose patches actually win an eligible assignment to that entry under canonical greedy matching (§9.3). This equals `len(entry.support_cluster_ids)` and is the **only** operational support count used for quorum and promotion.

Additionally log: opportunities lost to patch competition (a patch matched a different entry first), repeated `cluster_id` appearances, ineligible pairs (origin or already-supported cluster), and split-vote dilution (distinct sibling entries from the same `origin_image_id` holding partial votes from distinct supporting clusters without promoting).

## 12. Mandatory state invariants

1. `M0` is immutable; backbone weights remain frozen.
2. `M_dyn` contains only vectors admitted by the arm's rule.
3. No hidden ground-truth access inside queue selection, matching, promotion, or admission policies.
4. No duplicate `image_id` is processed more than once within one run.
5. One support vote per distinct deduplication-defined source cluster per quarantine entry (within a step and across steps).
6. One quarantine entry supported per incoming patch.
7. Promoted vector equals the original quarantined `entry.vector` byte-for-byte / array-equal, never an incoming support vector.
8. No support vote originates from ungated patches (`d2(p, M0) <= tau_patch`) or patches outside `top30`.
9. No support vote originates from reviewer-labelled-defect images.
10. No reuse of consumed support patches (neither for another vote nor as a new quarantine entry), regardless of supported entry fate.
11. No entry is promoted after expiry; newly inserted entries cannot support themselves on creation.
12. No TTL advancement occurs from unreviewed post-budget alarms; active entries at budget/stream end remain `pending` (right-censored).
13. Matching order and tie-breaking are deterministic: eligible pairs sorted `(distance, entry_id, input_patch_idx)` with inline cluster-eligibility re-check.
14. `|Q| <= Qmax = 450` at every step boundary and `cumulative_created <= Kmax = 900` for `B <= 30`.
15. No Eval features or labels enter memory, thresholds, or `epsilon_corr`.
16. Replaying identical config, manifests, seeds, code, device, and thread configuration reproduces identical discrete decisions.
