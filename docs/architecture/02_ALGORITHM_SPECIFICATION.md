# Algorithm Specification and Invariants

**Status:** Canonical specification under the **published `S0` pre-data baseline** (`protocol-v0.9-pre-data`, signed annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge; `S0` accepted, `S1` accepted, `S2` completed, `S3` not started) — **single canonical source of truth** for operational step order, rank-then-gate candidate selection, `OD-01`/`OD-02`/`OD-03` epsilon calibration, `OD-23` immediate sequential review, `OD-24` append-only `M_dyn`, `OD-25` cross-run `entry_id`, `OD-27` Frozen-A common-queue replay, matching, support-patch disposal, TTL, capacity bounds, horizon semantics, and state invariants. **Scientific protocol is NOT yet frozen** (data-, pre-`S9`-, and `S9`-dependent owner decisions remain open in [`01_DECISION_REGISTER.md`](../governance/01_DECISION_REGISTER.md)).

## 1. Feature representation

Use a pinned upstream PatchCore-compatible WideResNet50-2 pipeline (`S5` 40-character commit SHA and source file hashes) with `layer2` and `layer3`, `patchsize=3`, `patchstride=1`, `pretrain_embed_dimension=1024`, and `target_embed_dimension=1024`. Exact layer interpolation, mapping modules, aggregation order, map upsampling (per-`(H, W)` canvas `RescaleSegmentor` or equivalent functional path — never a mismatched fixed `target_size` across variable VisA canvases), and Gaussian smoothing (`sigma=4` with pinned SciPy defaults) are tied to the pinned source commit and verified by multi-canvas parity tests in `S5`/`S6`.

Each image is mapped to patch matrix `P_x` of shape `[num_patches, 1024]`, plus zero-based stable row-major `patch_idx` and grid coordinate `(row, col)`. All cached embeddings are FP32 unless an explicitly approved precision amendment passes decision-level parity.

## 2. Squared-L2 distance

For patch vector `p` and memory matrix `M`:

`d2(p, M) = min_m sum_j (p_j - m_j)^2`

Use squared Euclidean distance (no square root) consistently in scoring, thresholds, calibration, matching, and logs. Exact search may use chunked matrix multiplication with norm expansion and clamp tiny negative roundoff to zero. To guarantee IEEE-754 monotonicity `d2(p, M_t) <= d2(p, M0)` against norm-expansion roundoff, compute `d2(p, M0)` once and combine with `d2(p, M_dyn)` via `min(d2_M0, d2_Mdyn)`. Validate against float64 SciPy `cdist(..., metric="sqeuclidean")` on fixed test fixtures. "Exact" means algorithmically exhaustive over the selected vectors, not bitwise identical floating-point arithmetic across BLAS tile shapes.

## 3. Image score

`score(x, M) = max_i d2(p_i, M)` (AN-1 maximum patch score). Verify all distances are finite and nonnegative. Ties must be deterministic through stable zero-based `patch_idx`.

## 4. Calibration thresholds (`tau0`, `tau_patch`)

Compute image maximum scores against immutable `M0` for disjoint normal-only `Cal` clusters only. Sort ascending as `s_(1) ... s_(n)`. Use the pinned NumPy version with `np.quantile(scores, q, method="higher")`:

- `tau0 = np.quantile(scores, 0.90, method="higher")`
- `tau_patch = np.quantile(scores, 0.80, method="higher")`
- Alarm condition: current-memory score `s_t(x) > tau0` (strict inequality).
- Patch novelty gate: `d2(p, M0) > tau_patch` (strict inequality).
- Quarantine match condition: `d2(p, q.vector) <= epsilon_corr` (inclusive inequality).

For `n=150`, `method="higher"` selects 0-based index `ceil(149 * q)`: 136th ordered value (`q=0.90`, idx `135`) and 121st (`q=0.80`, idx `120`), leaving 29 emitting clusters when there are no ties. For `n=100`, it selects the 91st (idx `90`) and 81st (idx `80`) ordered values, leaving 19 emitting clusters when there are no ties. Report exact tie counts at both thresholds.

Because `tau_patch <= tau0`, `M_dyn` is append-only (`OD-24`), and image scoring is maximum patch score, any image alarming under `M_t` has at least one patch with `d2(p, M0) > tau_patch`. Under rank-then-gate selection (§5), rank 1 is guaranteed to exceed `tau_patch`, so at least one gated candidate exists (this does **not** guarantee overlap with a ground-truth defect).

## 4b. Epsilon calibration estimator and fail-closed invalidity rule (`OD-01`, `OD-02`, `OD-03`, owner-approved 28 December 2026)

- **Closed estimator (`OD-01` + `OD-02`):** per-candidate, cross-cluster calibration heuristic on normal-only `Cal` data. Primary `alpha_sup = 0.20`; sensitivity `0.30` and `0.50`.
- **Eligible calibration pool:** normal `Cal` clusters (one canonical representative per deduplication-defined source cluster per `OD-07`) whose selected `top30` M0-novel patches (§5) contain at least one patch strictly passing `d2(p, M0) > tau_patch`. Let `C_emit` be this ordered set of emitting clusters and `M_cal = |C_emit|`.
- **Cross-cluster distances:** for each emitting cluster `c in C_emit` and each `gated_top30` candidate patch `q` of `c`, for every other emitting cluster `c' in C_emit \ {c}`, compute in FP32 squared-L2:

  `d_{c'}(q) = min_{p in gated_top30(c')} d2(q, p)`

  This yields exactly `K = M_cal - 1` cluster-level minimum distances (one value per other emitting calibration cluster; zero self-cluster pairs).
- **Order-statistic method:** sort the `K` values ascending and compute:

  `eps_c(q) = np.quantile(d_cluster, alpha_sup, method="higher")`

  On 0-indexed sorted array `d[0] ... d[K-1]`, `method="higher"` selects index `ceil((K - 1) * alpha_sup)`. Illustrative positions with no ties:
  - Tier A (`Cal = 150`, `M_cal = 29`, `K = 28`): `alpha=0.20` → idx `6` (7th smallest); `0.30` → idx `9` (10th); `0.50` → idx `14` (15th).
  - Capsules (`Cal = 100`, `M_cal = 19`, `K = 18`): `alpha=0.20` → idx `4` (5th smallest).
- **Aggregation order:**
  1. **Within emitting cluster:** `eps_c = np.median([eps_c(q) for q in gated_top30(c)])`.
  2. **Across emitting clusters:** `epsilon_corr_raw = np.median([eps_c for c in C_emit])`.
  3. **Precision cast:** `epsilon_corr = float32(epsilon_corr_raw)` for FP32 matching comparisons (`d2 <= epsilon_corr`). Record both `epsilon_corr_raw` (FP64) and `epsilon_corr` (FP32) in calibration metadata.
- **Deterministic tie behaviour:** `np.quantile(..., method="higher")` returns the exact array element without interpolation or RNG. `np.median` sorts ascending and returns the arithmetic mean of the two middle values for even counts. No randomness participates in calibration.
- **Fail-closed invalidity rule (`OD-03`, owner-approved 28 December 2026):** a category is **ineligible** for the epsilon-calibrated quarantine procedure if **any** of the following holds:
  1. `M_cal < 5` (which strictly covers `M_cal < 2` where cross-cluster pairs cannot form);
  2. `tau_patch` is non-finite (`NaN`/`Inf`) or `<= 0`;
  3. `epsilon_corr_raw` (FP64) or final `epsilon_corr` (FP32) is non-finite or `<= 0`;
  4. the estimator cannot produce a valid result.

  **Never** replace an invalid estimate with `0`, `0.5 * tau_patch`, or any other data-dependent fallback value. Flag the category as ineligible and record the exact trigger reason in calibration metadata. Keep any sensitivity reporting separate; never select a fallback using Eval.
- **Required diagnostics:** record `M_cal`, `K`, tie counts, per-candidate empirical Cal support-rate distribution at `epsilon_corr`, `epsilon_corr_raw` (FP64), `epsilon_corr` (FP32), and `OD-03` validity/ineligibility status and reason.
- **Mandatory interpretation limits:** `alpha_sup` is a **normal-only calibration similarity quantile** — **never** call it an operational promotion probability, operational support probability, or defect false-corroboration/false-promotion probability. The emitting Cal pool is small (~29 Tier A / ~19 Capsules assuming no ties) and differs structurally from the alarm-driven review queue and greedy 1-to-1 matching competition. Normal-only Cal cannot estimate false corroboration among recurring real defects.

## 5. Candidate selection (exact rank-then-gate semantics)

For every alarmed image reviewed as **normal**, construct candidates deterministically against immutable `M0` (not `M_dyn`):

1. **Compute distances:** for every patch `p_i` in the image, compute `d2(p_i, M0)` in FP32.
2. **Rank first:** sort all patches ascending by `(-d2(p_i, M0), patch_idx)` (descending squared-L2 distance, tie-breaking ascending zero-based `patch_idx`).
3. **Truncate to top-30:** take at most the first 30 patches (`top30`).
4. **Apply arm rule (gate second for C/D):**
   - **Arm A (Frozen):** admit nothing; `M_dyn` stays empty.
   - **Arm B (Ungated immediate):** append all `top30` patches into `M_dyn` (`OD-24`).
   - **Arm C (Gated immediate):** retain only patches in `top30` strictly satisfying `d2(p, M0) > tau_patch`; append them to `M_dyn` (`OD-24`).
   - **Arm D (Gated quarantine):** retain the exact same `gated_top30` subset (`p in top30` and `d2(p, M0) > tau_patch`). This subset is the **sole** eligible candidate set for both Arm D incoming support votes and new quarantine insertions.

Candidate selection uses immutable `M0` so all arms share a fixed novelty reference; current memory `M_t = M0 ∪ M_dyn` determines image alarm scores in closed-loop runs. Log candidate distances against both `M0` and `M_t`.

## 6. Four memory policies and append-only `M_dyn` (`OD-24`, owner-approved 28 December 2026)

- **A — Frozen:** `M_dyn` remains empty.
- **B — Ungated immediate:** append all `top30` vectors for each reviewer-normal alarm.
- **C — Gated immediate:** append `gated_top30` vectors for each reviewer-normal alarm.
- **D — Gated quarantine:** hold `gated_top30` vectors in quarantine `Q`; promote only the original quarantined FP32 vector after distinct deduplication-defined source-cluster support reaches quorum `m` within `TTL=15` subsequent reviewed alarms.

**Append-only `M_dyn` rules (`OD-24`):**
- Do **not** deduplicate or suppress immediate admissions (B/C) or promoted vectors (D).
- Do **not** apply a distance-threshold duplicate filter against `M_dyn` or `M0`.
- Log exact and near-duplicate diagnostics (e.g., exact vector hash match and nearest-neighbour distance to existing `M_dyn`), without letting them silently alter admission.
- Preserve the explicit distinction between **attempted admission events** and the **actual appended vector count**.
- Do **not** evict old vectors.
- Keep `M0` immutable (`writeable=False`) and backbone weights frozen.

*Rationale:* avoids introducing an undocumented second novelty gate and preserves explicit policy semantics. Under 1-NN scoring, exact duplicate vectors do not change the minimum distance, while the append-only event log preserves admission accounting. Per-run appended vector count is bounded by `B * 30 = 900`.

## 7. FIFO queue, review budget, and immediate sequential service (`OD-23`, owner-approved 28 December 2026)

Process stream images in predeclared deterministic order, verifying each `image_id` is processed at most once per run. In the **primary closed-loop operational mode** (`OD-23`):

1. Score the next stream image `x` against current memory `M_t`.
2. If `score(x, M_t) <= tau0`, do not enqueue or review `x`; move to the next stream image.
3. If `score(x, M_t) > tau0` and `B_used < B` (`B = 30`): enqueue `x`, immediately dequeue and process it FIFO as review step `r = B_used + 1` (executing §10 completely, including any resulting `M_dyn` promotion) **before** scoring the next stream image.
4. Once `B_used == B` (`30`), continue scoring remaining stream images without enqueueing, reviewing, advancing `r`, or advancing TTL. If the stream ends with `B_used < 30`, record actual `B_used`; do not synthesize reviews.

No delayed-review backlog is modelled in the primary study. Ground-truth labels must never select queue membership or ordering.

## 7b. Common-queue diagnostic replay — Frozen Arm A (`OD-27`, owner-approved 28 December 2026)

Common-queue replay is a **diagnostic controlled-exposure mode only**. Closed-loop per-arm queue behaviour (§7) remains the primary operational mode. Never blend the two modes or describe common-queue outcomes as operational deployment results.

Procedure for each paired `(category, seed)`:

1. **Reference alarm sequence:** score the ordered `Stream` against immutable `M0` (**Frozen Arm A**).
2. **Select alarms:** take the first `B = 30` alarms (`score(x, M0) > tau0`), or all alarms if fewer than 30 exist (record actual `B_used`).
3. **Share identically:** use this exact ordered reference alarm list across **all arms (A/B/C/D)** and **all reviewer-noise conditions** in that paired `(category, seed)`.
4. **Identical inputs and draws:** each arm receives the exact same reviewed images, review order, and domain-separated potential reviewer draws (`§8`).
5. **Independent memory updates:** each arm updates its own `M_dyn` (and Arm D its quarantine `Q`) independently according to its own policy (§6, §9–§10).
6. **Fixed queue membership:** arm-specific memory updates **never** alter reference queue membership or review order.
7. **TTL and budget freeze:** every reviewed alarm advances `r` and quarantine TTL; after `B_used` reviews, no further queue events or TTL advancement occur (active entries remain `pending`, right-censored).

Use this shared Frozen-A reference consistently for common-queue `C−B`, `D−C`, `Pi(eta)` (including pilot G2 `Pi(100)`), and G3 diagnostic contrasts. Final-state Eval uses each arm's resulting `M_t = M0 ∪ M_dyn`.

## 8. Reviewer simulation

For a reviewed image with true label `D`, emit reviewer label `N` with probability `eta_D_to_N`; otherwise `D`. For a reviewed image with true label `N`, emit reviewer label `D` with probability `eta_N_to_D`; otherwise `N`. Generate potential random draws deterministically via domain-separated `PCG64` seeds keyed by canonical JSON (protocol version, master seed, RNG domain, category, stable image/cluster identity, and error type) with separate domains for `D->N` and `N->D`. Closed-loop realized reviewed sets may diverge across arms and therefore need not have nested realized errors. Simulated reviewer errors do not establish real-world reviewer error rates.

## 9. Quarantine state, cross-run `entry_id`, matching procedure, and support-patch disposal

### 9.1 Entry fields and canonical `entry_id` (`OD-25`, owner-approved 28 December 2026)

Each quarantine entry in `Q` stores:

- `entry_id`: cross-run stable digest (**does NOT include `run_id`**):

  ```python
  entry_id = hashlib.sha256(
      json.dumps(
          [step_added, origin_image_id, origin_patch_idx],
          separators=(",", ":"),
          ensure_ascii=True,
      ).encode("utf-8")
  ).hexdigest()
  ```

  - `step_added`: 1-based integer review step `r0`.
  - `origin_image_id`: canonical stable string.
  - `origin_patch_idx`: 0-based integer patch index.
  - Output: lowercase SHA-256 hexadecimal digest (64 characters).
  - `run_id` is persisted independently; the composite persistence key is **`(run_id, entry_id)`**.
- `vector`: immutable original candidate FP32 vector (`[1024]`).
- `origin_image_id`, `origin_cluster_id`, `origin_patch_idx`.
- `step_added`: 1-indexed review step `r0` at creation.
- `support_cluster_ids`: set of distinct non-origin `cluster_id` values accepted via canonical matching.
- `support_events`: ordered list of `(step, support_image_id, support_cluster_id, input_patch_idx, distance)`.
- `status`: `pending` | `promoted` | `expired`.
- offline-only audit fields (origin/support true labels and `OD-12` mask-overlap proxies; inaccessible to runtime policy).

### 9.2 Quorum and TTL (`OD-04`, `OD-05`, owner-approved 28 December 2026)

- **Primary quorum (`OD-04`):** `m = 2` (two additional distinct supporting deduplication-defined source clusters beyond the origin cluster; three distinct clusters total).
- **Sensitivity quorum (`OD-04`):** `m = 1` (one additional distinct supporting cluster beyond the origin; two distinct clusters total).
- **Caveat:** distinct deduplication-defined source clusters are **not** guaranteed to be statistically independent observations or distinct physical specimens; recurring defect subtypes can still corroborate under `m=2`.
- **TTL (`OD-05`):** primary `TTL = 15` subsequent reviewed alarms. Origin review `r0` does not count.

### 9.3 Canonical 11-step matching procedure (owner-approved 28 December 2026)

1. Only reviewer-**normal** incoming images may provide support. (Reviewer-labelled defects provide zero candidates and zero votes.)
2. Restrict support candidates to the incoming image's `gated_top30` patches (§5: ranked descending by `d2(p, M0)`, tie-broken ascending by `patch_idx`, truncated to 30, then strictly passing `d2(p, M0) > tau_patch`).
3. Build candidate patch-to-entry pairs `(entry, patch)` over all currently active (`pending`) entries in `Q` and all `gated_top30` patches with FP32 squared-L2 distance `d2(patch, entry.vector) <= epsilon_corr`.
4. **Pre-filter ineligible pairs** before sorting: exclude any pair where `incoming_cluster_id == entry.origin_cluster_id` or `incoming_cluster_id in entry.support_cluster_ids`. Log excluded ineligible pairs for telemetry.
5. Sort remaining eligible pairs ascending by **`(distance, entry_id, input_patch_idx)`** (unchanged canonical order). *Determinism note:* because `entry_id` is a lowercase SHA-256 hex digest (`OD-25`), exact FP32 distance ties break deterministically by digest — **this is not an oldest-first age-priority rule**.
6. Greedily assign each incoming patch to **at most one** entry (track `consumed_patch_idxs`).
7. Ensure each entry receives **at most one vote from a given source cluster** (within the run and within the current step).
8. **Re-check entry eligibility inline during greedy assignment:** skip a pair if `incoming_cluster_id` is now already in `entry.support_cluster_ids` (added by an earlier accepted pair from the same image in this step).
9. **Support-patch disposal (owner-approved 28 December 2026):** immediately consume and discard each assigned patch as soon as it casts a support vote, **even when the supported entry does not immediately promote, later expires, or remains pending**. A consumed patch cannot vote again and cannot initialize a new quarantine entry. Record its identity, `supported_entry_id`, and (upon resolution or run end) the eventual fate (`promoted` | `expired` | `pending`) of its supported entry.
10. Unmatched `gated_top30` patches (never assigned in steps 6–9) may initialize new `pending` quarantine entries in step 8 of §10.
11. **No wasted eligibility:** a patch excluded from one entry in step 4 or skipped in step 8 remains eligible to match any other eligible entry later in the sorted pair list, or to initialize a new entry if left unmatched.

## 10. Canonical per-review state machine, TTL semantics, and post-budget freeze

Single authoritative operational step order for every reviewed alarm `r` (`1 <= r <= B_used <= 30`):

1. **Advance review step:** increment `r <- r + 1` (equivalently `B_used <- r`). Every reviewed alarm advances `r`, including reviewer-labelled defects.
2. **Simulate reviewer label:** draw reviewer response (`N` or `D`) using hidden truth inside the reviewer simulator only.
3. **Branch on reviewer label:**
   - If **`D` (defect):** skip candidate selection, matching, support, and insertion; jump directly to **step 7 (TTL expiry)** (step 6 is a no-op because zero votes were added).
   - If **`N` (normal):** proceed to step 4.
4. **Construct incoming candidates:** build `gated_top30` via rank-then-gate (§5). Record **geometric support opportunities** (§11.3) against currently active `pending` entries (before greedy competition).
5. **Match and consume (§9.3 steps 3–9):** filter ineligible pairs, sort by `(distance, entry_id, input_patch_idx)`, run greedy assignment with inline eligibility re-check, record accepted support votes and competition/lost-opportunity events, and immediately discard consumed support patches.
6. **Evaluate promotion (before expiry):** for every active `pending` entry with `len(support_cluster_ids) >= m`, append `entry.vector` (the **original** quarantined FP32 vector, never the supporting vector) to `M_dyn` (`OD-24` append-only), mark `status = promoted`, record `promotion_step = r`, promotion delay `r - step_added`, inter-vote delays, back-fill eventual fate `promoted` for its consumed support patches, and remove the entry from active `Q`.
   - *Final-step boundary:* an entry created at `r0` is eligible on steps `r0 + 1` through `r0 + 15`. On step `r = r0 + 15`, steps 5–6 execute **before** step 7, so it can receive its final support vote and promote before expiry.
7. **Expire unpromoted entries:** for every remaining `pending` entry with `r - step_added == TTL` (`r == step_added + 15`), mark `status = expired`, record `expiry_step = r` and `len(support_cluster_ids)` at expiry (`0` vs `1` under `m=2`), back-fill eventual fate `expired` for any consumed support patches pointing to it, and remove it from active `Q`.
8. **Insert unmatched new candidates (reviewer-`N` only):** for every patch in `gated_top30` **not** in `consumed_patch_idxs`, insert a new `pending` entry into `Q` with `step_added = r`, `entry_id` per `OD-25`, empty `support_cluster_ids`, and immutable copy of the patch's FP32 vector. **Newly inserted entries cannot support themselves on creation** because matching already ran in step 5. Assert `|Q| <= Qmax = 450` and `cumulative_created <= Kmax = 900`.
9. **Record step snapshot:** log `|Q|`, `|M_dyn|`, attempted vs appended admission counts, cumulative entries created, and memory state hash before scoring the next stream image (or next reference alarm under `OD-27`).

**Post-budget and stream-end boundary (TTL freeze):**
- Once `B_used == B = 30` (or the stream is exhausted with `B_used < 30`), unreviewed post-budget alarms do **not** advance `r` or TTL.
- Any entry still active in `Q` retains `status = pending` (right-censored), **not** `expired`. Back-fill eventual fate `pending` for any consumed support patches pointing to it.

## 11. Capacity bounds (`Qmax`, `Kmax`), horizon `E(r0)`, and support diagnostics

### 11.1 Capacity bounds and proof

- **`Qmax = 450`** maximum concurrent `pending` entries in `Q` at any point in a run.
- **`Kmax = 900`** maximum cumulative quarantine entries created during one run (`B <= 30` × `30` entries/review). Distinct from maximum patch-to-entry comparisons per step (`450 × 30 = 13,500`).
- **Proof:** at the start of step `r`, active entries come only from `[max(1, r - 15), r - 1]` (at most `450`). Step 7 removes remaining unpromoted entries from `r - 15`, leaving at most `14 × 30 = 420`. Step 8 inserts at most `30`, yielding `<= 450`. (Reversing expiry and insertion would transiently permit `480` at `r=16`.)

### 11.2 Remaining review horizon `E(r0)`

For an entry created at 1-indexed review step `r0` (`1 <= r0 <= B_used <= 30`):

`E(r0) = min(15, B_used - r0)`

- `1 <= r0 <= B_used - 15`: full window (`E(r0) = 15`); ends `expired` if unpromoted.
- `B_used - 14 <= r0 <= B_used - 2`: right-censored (`2 <= E(r0) <= 14`); reachable for `m=1,2`; ends `pending` if unpromoted.
- `r0 = B_used - 1`: `E(r0) = 1`; reachable for `m=1`, **structurally unreachable for `m=2`**; ends `pending` if unpromoted.
- `r0 = B_used`: `E(r0) = 0`; **structurally unreachable for both `m=1` and `m=2`**; ends `pending`.

Note: when `B_used = 30`, 15 of the 30 possible creation positions (`r0 in [16, 30]`, max creation capacity `450`) have shortened horizons `E(r0) <= 14`; the actual right-censored fraction depends strictly on the observed creation-step distribution.

### 11.3 Geometric vs assignment-realized support diagnostics

1. **`geometric_support_opportunity_count`:** distinct non-origin `cluster_id` values within `[r0 + 1, min(r0 + 15, B_used)]` that produce a reviewer-**normal** alarm AND contain at least one `gated_top30` patch satisfying `d2(patch, entry.vector) <= epsilon_corr`. Ignores 1-to-1 matching competition; never conflate with operational support.
2. **`assignment_realized_support_count`:** distinct non-origin `cluster_id` values whose patches win an eligible assignment under canonical greedy matching (§9.3). Equals `len(entry.support_cluster_ids)`.

Also log patch-competition losses, repeated `cluster_id` appearances, ineligible pairs (`origin_cluster` | `already_supported_cluster`), and split-vote dilution (sibling entries from the same `origin_image_id` holding disjoint partial votes without promoting).

## 12. Mandatory state invariants

1. `M0` is immutable; backbone weights remain frozen.
2. `M_dyn` is append-only (`OD-24`), containing only vectors admitted by the arm's rule (no dedup, no distance filter, no eviction).
3. No hidden ground-truth access inside queue selection, matching, promotion, or admission policies.
4. No duplicate `image_id` is processed more than once within one run.
5. One support vote per distinct deduplication-defined source cluster per quarantine entry (within a step and across steps).
6. One quarantine entry supported per incoming patch.
7. Promoted vector equals the original quarantined `entry.vector` byte-for-byte / array-equal, never an incoming support vector.
8. No support vote originates from ungated patches (`d2(p, M0) <= tau_patch`) or patches outside `top30`.
9. No support vote originates from reviewer-labelled-defect images.
10. No reuse of consumed support patches (neither for another vote nor as a new quarantine entry), regardless of supported entry fate.
11. No entry promotes after expiry; newly inserted entries cannot support themselves on creation.
12. No TTL advancement from unreviewed post-budget alarms; active entries at budget/stream end remain `pending` (right-censored).
13. Matching order and tie-breaking are deterministic: eligible pairs sorted `(distance, entry_id, input_patch_idx)` with `OD-25` cross-run `entry_id` and inline cluster-eligibility re-check.
14. `|Q| <= Qmax = 450` at every step boundary and `cumulative_created <= Kmax = 900` for `B <= 30`.
15. No Eval features or labels enter memory, thresholds, or `epsilon_corr`.
16. Replaying identical config, manifests, seeds, code, device, and thread configuration reproduces identical discrete decisions.
17. Composite key `(run_id, entry_id)` is unique within persistence; duplicate `entry_id` within a run is a hard failure.
18. `OD-03` invalidity (`M_cal < 5`, non-finite/`<=0` `tau_patch` or raw/final `epsilon_corr`, estimator failure) fails closed and never emits a fallback `epsilon_corr`.
