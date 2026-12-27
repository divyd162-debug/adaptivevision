# Owner Decision Register

**Status date:** 28 December 2026.  
**Protocol status:** **NOT FROZEN.** Owner approval of specific items below does **not** freeze the protocol or authorize code implementation, environment setup, dataset acquisition, or experiments. Items not explicitly marked `OWNER-APPROVED` remain unresolved.

## 1. Decision summary table

| ID | Decision | Selected value / current position | Trade-off / rationale / caveat | Status |
|---|---|---|---|---|
| OD-01 | Epsilon estimator form | Per-candidate cross-cluster support similarity heuristic (detailed in `02_ALGORITHM_SPECIFICATION.md` §4b) | Operational analogue aligned with `OD-02`, using normal-only Cal emitting clusters (`M_cal`). Small Cal pool; not a calibrated operational or defect corroboration probability | PROPOSED / PENDING FREEZE CONFIRMATION |
| OD-02 | `alpha_sup` and estimator semantics | Primary `alpha_sup=0.20`; sensitivity `0.30` and `0.50` (`28 Dec 2026`). Estimator, pool, `method="higher"` order statistic, median aggregation and ties specified in `02_ALGORITHM_SPECIFICATION.md` §4b | Lower `alpha_sup` tightens `epsilon_corr` and raises starvation risk while curbing coincidental matches. Not an operational support probability or defect false-promotion probability; normal-only Cal limitation preserved | OWNER-APPROVED (28 December 2026) |
| OD-03 | Epsilon unstable fallback | Proposed primary `0.50×tau_patch`; `0.25` and `0.75` sensitivity only | Must be settled before Eval; fallback is uncalibrated | PROPOSED / OWNER CONFIRMATION |
| OD-04 | Quarantine quorum | Primary `m=2` (2 additional distinct supporting deduplication-defined source clusters; 3 total); sensitivity `m=1` (1 additional; 2 total) (`28 Dec 2026`) | Stricter corroboration requirement, **not** statistical independence or a guarantee against false promotion; recurring defect subtypes can still corroborate. Higher starvation risk under `B=30`, `TTL=15` | OWNER-APPROVED (28 December 2026) |
| OD-05 | Quarantine TTL | Primary `TTL=15` subsequent reviewed alarms (`28 Dec 2026`). Origin review excluded; every subsequent reviewed alarm (including defects) advances TTL; matching/promotion precede expiry on final eligible step; post-budget unreviewed alarms do not advance TTL; active entries at budget/stream end recorded `pending` (right-censored) | Balances corroboration window against staleness and `Qmax=450` bound; induces right-censoring for `r0 >= B_used - 14` (`r0 = B_used - 1` impossible for `m=2`; `r0 = B_used` impossible for `m=1,2`) | OWNER-APPROVED (28 December 2026) |
| OD-06 | Anomaly allocation cap | `anomaly_cap = max(0, A_eff - 50)` for all `A_eff` (`28 Dec 2026`); stream anomaly count `k` bounded by `anomaly_cap`, `k_max`, and normal-pool bound `floor(G/d)` | Eliminates 50/51 discontinuity (`17 -> 1`) and preserves 50 anomaly clusters for Eval wherever feasible. If insufficient (`k=0` or `k<=16`), flag category rather than silently substituting or shrinking Eval post-hoc | OWNER-APPROVED (28 December 2026) |
| OD-07 | Representative policy per duplicate cluster | Retain one canonical representative per verified duplicate cluster in modelling partitions: lexicographically smallest POSIX relative path (`28 Dec 2026`); retain all excluded members in the audit manifest | Prevents duplicate-cluster overweighting in Fit/Cal/Stream/Eval while keeping full audit traceability. Discards within-cluster visual variation from modelling partitions; does not eliminate all same-specimen or batch correlation | OWNER-APPROVED (28 December 2026) |
| OD-08 | Pilot categories | Two disjoint categories from `cashew`, `chewinggum`, `fryum`, `macaroni1`, `macaroni2`, `pipe_fryum` selected after Stage 5 integrity audit | Pilot and five confirmatory categories must remain strictly disjoint | OWNER DECISION |
| OD-09 | Pilot G1/G2/G3 definitions & aggregation | Fit-20 primary, Fit-40 sensitivity. G2 uses corrected paired `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP delta) in common-queue replay with identical reviewed inputs and deterministic paired draws (not Arm B vs Frozen A); closed-loop retained as operational diagnostics. Failure means poisoning not demonstrated under pilot conditions, not disproved in general | Numeric thresholds, G1/G3 queue modes, denominators, zero-denominator handling, G3 anti-freeze criterion, and category-seed block aggregation remain unresolved | OWNER DECISION |
| OD-10 | Split seed | Fixed `split_seed=0` for all experimental runs (`28 Dec 2026`). Fit/Cal/Stream/Eval cluster memberships stay fixed; Fit-20 is a nested prefix/subset of Fit-40; other seeds govern stream order, reviewer draws, and coreset randomness | Enables paired Eval cluster resampling across arms/noise/seeds; between-seed variation excludes split-partition variance | OWNER-APPROVED (28 December 2026) |
| OD-11 | Mask resize policy | Prefer predeclared any-positive area pooling for small-defect retention, or nearest with one category-wide contingency | Area pooling can dilate tiny defects; nearest can erase tiny masks | OWNER DECISION |
| OD-12 | Mask spatial proxy | Report 8×8 cell and optionally 3×3 neighbourhood proxy | Neither is the true CNN receptive field | OWNER CONFIRMATION |
| OD-13 | Fit size | 20 primary; 40 sensitivity | Cold-start operational meaning; 40 sensitivity checks stability | PROVISIONAL |
| OD-14 | Main-study seed count | `S=5` or `S=10`, chosen deterministically from measured Stage 6 runtime and `T_budget` | Compute vs run-to-run variability; cannot be guessed before measurement | OWNER DECISION |
| OD-15 | Wall-clock budget | Owner supplies maximum unattended runtime `T_budget` | Drives deterministic choice of `S`, not post-hoc | OWNER DECISION |
| OD-16 | Primary aggregation | Proposed equal-weight mean over categories of seed-averaged paired `D−B` AUROC deltas | Mean emphasizes magnitude; median/worst-category descriptive sensitivity | OWNER CONFIRMATION |
| OD-17 | Primary success / anti-freeze rule | Define numerical delta interval and clean-feedback adaptation floor (with unambiguous denominator) | Prevents winning by admitting almost nothing; must be locked before Eval | OWNER DECISION |
| OD-18 | Duplicate clustering | Complete-linkage or diameter-bounded grouping to prevent single-linkage chaining (`28 Dec 2026`); deterministic raw & decoded-RGB duplicate detection; near-duplicate candidates require retrieval and manual adjudication | Reduces false chains and catches exact/near-duplicate files; does **not** prove physical-specimen or statistical independence | OWNER-APPROVED (28 December 2026) |
| OD-19 | Preprocessing exceptions | Reject/adjudicate non-opaque alpha and unsupported modes; freeze exact target-size formula | Prevents silent image/mask geometry inconsistencies | OWNER CONFIRMATION |
| OD-20 | Optional MVTec AD check | Five-category partial baseline check only; not main study | Consumes storage/time; validates baseline parity | PROVISIONAL |
| OD-21 | AU-PRO metric | Exclude unless exact definition, integration limit, connectivity, license, and implementation are frozen | Avoids ambiguous metric or incompatible implementation | PROPOSED EXCLUSION |
| OD-22 | Repository visibility | Private during protocol development | Public release later only after license/data review and cleanup | PROVISIONAL |
| OD-23 | Review queue service timing | Immediate sequential review in primary experiment (`28 Dec 2026`): score each stream image in order; if it alarms and budget remains, review it FIFO before scoring the next image; after `B=30`, continue scoring remaining stream without further reviews or TTL advancement | Clear closed-loop semantics without an unmodelled reviewer-delay/backlog process. Delayed-review backlog is excluded from the primary study | OWNER-APPROVED (28 December 2026) |

### Companion owner-approved quarantine operational rules (28 December 2026)

In addition to the numbered OD items above, the owner approved two operational rules whose **single canonical specification** lives in [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](../architecture/02_ALGORITHM_SPECIFICATION.md):

- **Support-patch disposal:** An incoming patch is consumed and discarded immediately after it casts a support vote, regardless of whether the supported entry promotes, later expires, or remains pending. It cannot vote again or initialize a new quarantine entry. Its fate and its supported entry's eventual fate must be logged. (Canonical: `02_ALGORITHM_SPECIFICATION.md` §§9–10.)
- **Canonical 11-step matching procedure & rank-then-gate:** Support candidates are restricted to gated top-30 M0-novel patches (`rank` descending by `d2(p, M0)` tie-break ascending `patch_idx`, **then** `gate` strictly `> tau_patch`) of reviewer-normal incoming images; ineligible pairs are pre-filtered without blocking a patch from matching other entries; pairs are sorted `(distance, entry_id, input_patch_idx)`; greedy assignment re-checks cluster eligibility inline; consumed patches are discarded immediately; unmatched gated candidates may insert new entries after matching, promotion, and expiry. (Canonical: `02_ALGORITHM_SPECIFICATION.md` §§5, 9–10.)

*(Affected documents for all 28 Dec 2026 approvals: `01_DECISION_REGISTER.md`, `02_ALGORITHM_SPECIFICATION.md`, `01_RESEARCH_PROTOCOL_DRAFT.md`, `03_DATA_AND_ARTIFACT_CONTRACTS.md`, `01_DATASET_AND_INTEGRITY_PROTOCOL.md`, `02_TESTING_AND_PARITY.md`, `01_EVALUATION_AND_STATISTICS.md`, `02_THREATS_TO_VALIDITY.md`, `02_LITERATURE_POSITIONING.md`, `01_PROJECT_CHARTER.md`, `README.md`, `00_DOCUMENT_MAP.md`. Recorded pending commit on `main` following baseline `7631ed7cd59928b96dc8b7ad518794128c15e1dd`.)*

## 2. Decisions supported in principle (not separately OD-closed)

- Four arms `A` (frozen), `B` (ungated immediate), `C` (gated immediate), `D` (gated quarantine).
- Observable FIFO alarm-driven review queue; zero ground-truth queue selection.
- `M0` immutable and backbone weights frozen.
- Main noise grid `(0,0)`, `(0,10)`, `(15,10)`, `(30,10)` percent; positive control `(100,10)` pilot only.
- Five candidate confirmatory categories (`pcb4`, `pcb1`, `pcb2`, `capsules`, `candle`) provisional pending Stage 5 integrity audit.
- Separate pilot categories disjoint from confirmatory categories.
- Keep FAISS out of main runtime initially; isolated parity reference only if required.

## 3. Detailed analysis of remaining unresolved decisions

None of the items below is owner-approved or frozen.

### `OD-01` — Formal confirmation of the per-candidate epsilon estimator form
1. **Precise unresolved question:** Whether to formally sign off the per-candidate cross-cluster support estimator (`02_ALGORITHM_SPECIFICATION.md` §4b) as the sole primary estimator alongside `OD-02`.
2. **Defensible options:** (a) Confirm the specified per-candidate cross-cluster estimator; (b) pair-level pooled quantile heuristic across emitting pairs; (c) fixed fraction of `tau_patch` (uncalibrated).
3. **Recommendation and rationale:** Option (a), already aligned with `OD-02` because it respects cluster grouping (one min-distance vote per other emitting cluster) rather than overweighting high-candidate clusters.
4. **Data/pilot evidence required:** Actual emitting-cluster counts `M_cal` and empirical per-candidate Cal support-rate distribution (normal-only).
5. **Settle before Eval?** **Yes** — must be locked prior to pilot/confirmatory Eval.

### `OD-03` — Epsilon fallback when normal-only Cal cannot produce a valid estimator value
1. **Precise unresolved question:** What minimum emitting-cluster count `M_cal` (or instability criterion, e.g., degenerate ties / `epsilon_corr == 0` / nonfinite values) triggers fallback, and what exact deterministic fallback value replaces `epsilon_corr`.
2. **Defensible options:** (a) Hard fail / flag category ineligible when `M_cal < M_min`; (b) predeclared `0.50 × tau_patch` primary fallback (`0.25` and `0.75 × tau_patch` sensitivities only), flagging the category; (c) another predeclared fraction of `tau_patch` or median cross-cluster patch distance from all Cal normals.
3. **Recommendation and rationale:** Define an explicit trigger (e.g., `M_cal < 5` or `epsilon_corr <= 0` or nonfinite) and use Option (b) only if the category must stay runnable; keep flagged categories clearly separated from calibrated categories in reporting. Never select the fallback multiplier using Eval.
4. **Data/pilot evidence required:** Post-dedup `M_cal` counts, tie frequency at `tau_patch`, and `epsilon_corr` dispersion across Cal-emitting clusters (no Eval needed).
5. **Settle before Eval?** **Yes** — must be locked before any pilot or confirmatory Eval is examined.

### `OD-08` — Pilot category selection
1. **Precise unresolved question:** Which exact two VisA categories outside `{pcb4, pcb1, pcb2, capsules, candle}` serve as the pilot categories (from `{cashew, chewinggum, fryum, macaroni1, macaroni2, pipe_fryum}`).
2. **Defensible options:** (a) Predeclared deterministic selection among eligible post-audit categories (e.g., highest `A_eff` / `N_eff` satisfying allocation rules, or one object + one multi-instance category); (b) purposive selection before running any detector/pilot outcome.
3. **Recommendation and rationale:** Option (a) using Stage 5 integrity/allocation counts only (zero model scores inspected), choosing categories representative of different defect scales/structures if >2 are eligible.
4. **Data/pilot evidence required:** Verified Stage 5 `N_eff`, `A_eff`, subtype counts, and eligibility flags across the six candidate categories.
5. **Settle before Eval?** **Yes** — must be locked before pilot runs begin (and never swapped after seeing pilot or confirmatory outcomes).

### `OD-09` — Pilot G1/G3 definitions, G2 approval, denominators, and category-seed block aggregation
1. **Precise unresolved question:** Exact pass/fail numeric thresholds, queue mode (common-queue vs closed-loop) for G1 and G3, zero-denominator handling, and aggregation rule across the six category-seed blocks (e.g., pooled mean across blocks vs per-category mean vs minimum-block rule); final owner sign-off of provisional G2 thresholds (`Pi(100) <= -0.020` or Pixel AP delta `<= -0.030`, plus `>= 1` on-mask-proxy poison admission).
2. **Defensible options:** (a) Per-category mean across seeds requiring both categories to pass; (b) equal-weight mean across the 6 category-seed blocks (with every block reported); (c) majority-of-blocks rule (e.g., ≥4/6 blocks) for noisy gates. For G1/G3 queue mode: closed-loop reflects operational exposure; common-queue controls input exposure for G2 (already fixed to common-queue).
3. **Recommendation and rationale:** Require reporting **every** category-seed block alongside summary aggregation; prefer per-category checks (Option a) so one healthy category cannot hide starvation or non-exposure in the second category; fix G1 on operational closed-loop exposure (plus report common-queue), G2 on common-queue `Pi(100)` (already fixed), and G3 on closed-loop `(0%,0%)` (with common-queue diagnostic). Keep numeric values provisional until Stage 5 confirms attainable cluster/stream counts.
4. **Data/pilot evidence required:** Stage 5 `k` and `Stream_N`/`Stream_A` counts confirm whether `B_used >= 24/30`, `>= 8` true defects, and `>= 8` true normals are even attainable; pilot run outcomes test mechanism exposure without touching confirmatory Eval.
5. **Settle before Eval?** **Yes** — must be locked before running the pilot (and strictly before confirmatory Eval is examined).

### `OD-09` / `OD-17` — G3 anti-freeze criterion & main-study primary success / noninferiority rule
1. **Precise unresolved question:** Exact minimum clean-feedback adaptation floor (numerator, denominator, zero-denominator behaviour), tolerated AUROC loss relative to Frozen A under `(0%,0%)` (`H4`), and primary confirmatory `D−B` success interval/threshold (`OD-17`).
2. **Defensible options:** (a) Dual-branch floor (unique correctly reviewed normal-alarm images contributing `>=1` promotion vs ratio of Arm D promotions to Arm C admissions, as currently proposed for G3) plus explicit noninferiority margin vs Frozen A; (b) absolute promotion-count floor plus relative-to-C fraction; (c) joint co-primary criterion requiring both positive `D−B` CI lower bound at `(30%,10%)` and anti-freeze pass at `(0%,0%)`.
3. **Recommendation and rationale:** Option (c) structurally prevents a degenerate "never-admit" Arm D from winning `D−B`. Pair any fraction with mandatory raw counts (zero denominator = fail/undefined, never pass). Do **not** invent numeric noninferiority margins before fixing the study's minimum practically meaningful AUROC effect.
4. **Data/pilot evidence required:** Pilot `(0%,0%)` admission volumes and Arm C/D promotion counts help diagnose scale/feasibility (remembering pilot adjustments keep pilot categories permanently excluded from confirmatory claims); confirmatory Eval must remain untouched.
5. **Settle before Eval?** **Yes** — must be frozen before confirmatory Eval is examined.

### `OD-11` — Mask resize policy
1. **Precise unresolved question:** Single binding mask-downsampling rule when mapping native VisA pixel masks to the transformed canvas.
2. **Defensible options:** (a) Any-positive area pooling (preserves sub-pixel/tiny defects, dilates area); (b) nearest-neighbour resize (preserves area scale, can erase tiny defects); (c) bilinear followed by explicit threshold (e.g., `> 0` or `>= 0.5`).
3. **Recommendation and rationale:** Option (a) if small-defect retention matters more for localization audit, paired with a mandatory Stage 5 report comparing empty/near-empty masks and positive-area dilation against Option (b). Never switch per image based on results.
4. **Data/pilot evidence required:** Stage 5 audit of native mask positive-pixel counts and post-resize empty-mask rates across categories (no model scores needed).
5. **Settle before Eval?** **Yes** — must be frozen before Stage 5 manifest lock / feature & Eval scoring.

### `OD-12` — Mask spatial proxy
1. **Precise unresolved question:** Primary reported patch-to-mask overlap proxy (`8×8` stride cell vs `3×3` grid-neighbourhood proxy, or both).
2. **Defensible options:** (a) Nominal `8×8` cell only; (b) `8×8` primary plus separately labelled `3×3` neighbourhood sensitivity proxy; (c) continuous positive-pixel fraction inside the cell alongside binary any-positive indicator.
3. **Recommendation and rationale:** Option (b)+(c): report binary `8×8`, positive fraction in `8×8`, and labelled `3×3` neighbourhood proxy together, always noting none equals the true CNN receptive field.
4. **Data/pilot evidence required:** None strictly required for definition; transformed mask sizes are inspected in Stage 5.
5. **Settle before Eval?** **Yes** (before locking telemetry schema and pilot G2 on-mask proxy rule).

### `OD-13` — Fit size confirmation (`20` primary, `40` sensitivity)
1. **Precise unresolved question:** Final confirmation that `N_fit = 20` is primary and `N_fit = 40` is sensitivity (and whether `Fit-40` runs on all main-study conditions or a predeclared subset).
2. **Defensible options:** (a) Keep `Fit-20` primary, full `Fit-40` sensitivity (doubles cells); (b) `Fit-20` primary, `Fit-40` limited to `(0%,10%)` and `(30%,10%)` / pilot only if compute-constrained.
3. **Recommendation and rationale:** Option (a) if Stage 6 runtime fits `T_budget`; otherwise Option (b) predeclared deterministically before runs.
4. **Data/pilot evidence required:** Stage 6 measured runtime and `T_budget` (`OD-15`).
5. **Settle before Eval?** **Yes** — before confirmatory runs begin.

### `OD-14` & `OD-15` — Main-study seed count (`S`) and wall-clock budget (`T_budget`)
1. **Precise unresolved question:** Owner-declared maximum unattended runtime `T_budget` and deterministic rule selecting `S=5` vs `S=10` (plus whether pilot/main workload includes OFAT `m=1` and `alpha_sup in {0.30, 0.50}` sensitivity runs).
2. **Defensible options:** (a) `S=5` (625 core cells, or 1,250 with Fit-40); (b) `S=10` (1,250 core cells, or 2,500 with Fit-40); (c) predeclared formula picking the largest `S` in `{10, 5}` whose extrapolated Stage 6 runtime (including OFAT sensitivities + safety margin) fits `T_budget`.
3. **Recommendation and rationale:** Option (c); do not guess runtime or drop sensitivities silently. Clearly separate core matrix (`125S` cells per Fit size) from OFAT `m=1` and `alpha_sup` sensitivity cells in the workload budget.
4. **Data/pilot evidence required:** Measured Stage 6 end-to-end representative category timing, disk/RAM telemetry on the target Mac, and owner-provided `T_budget`.
5. **Settle before Eval?** **Yes** — before confirmatory runs begin (never increase/decrease `S` after viewing Eval).

### `OD-16` — Primary cross-category aggregation summary
1. **Precise unresolved question:** Final primary summary across the 5 confirmatory categories (`mean` vs `median` of seed-averaged paired `D−B` AUROC deltas).
2. **Defensible options:** (a) Equal-weight mean across categories (with median, worst-category, and all 5 category deltas reported); (b) median across categories (robust to one outlier category, hides magnitude in tails).
3. **Recommendation and rationale:** Option (a) because equal-weight mean reflects average magnitude across the 5 predeclared categories while mandatory per-category and worst-category displays expose sign reversals.
4. **Data/pilot evidence required:** None required (design choice); avoid choosing based on Eval distributions.
5. **Settle before Eval?** **Yes** — before confirmatory Eval is examined.

### `OD-19` — Preprocessing exceptions and exact target-size formula
1. **Precise unresolved question:** Binding policy for non-opaque alpha, palette/CMYK/16-bit modes, EXIF edge cases, anti-alias/interpolation details, and final target-size rounding formula.
2. **Defensible options:** (a) Hard-reject non-RGB/L and non-opaque alpha for manual adjudication; replicate L to RGB; `exif_transpose`; short side 224, long side `16 * floor((224 * long / short) / 16 + 0.5)`; Pillow bilinear; (b) allow explicit alpha compositing onto a fixed background if dataset inspection reveals non-opaque alpha masks/images.
3. **Recommendation and rationale:** Option (a) fail-closed policy so zero silent conversions distort images or masks.
4. **Data/pilot evidence required:** Stage 5 raw inventory checking actual image modes, alpha channels, EXIF tags, and dimensions in VisA.
5. **Settle before Eval?** **Yes** — before Stage 5 manifest lock and feature extraction.

### `OD-20` — Optional MVTec AD parity check
1. **Precise unresolved question:** Whether to run a limited 5-category MVTec AD baseline check (separate 256-to-224 center-crop path) strictly for PatchCore implementation parity.
2. **Defensible options:** (a) Run optional parity check (verify disk/license separately); (b) omit MVTec AD and rely on pinned upstream PatchCore code-fixture parity tests only.
3. **Recommendation and rationale:** Option (b) unless upstream-source fixture parity leaves ambiguity or disk budget comfortably accommodates MVTec AD without squeezing VisA FP32 shards.
4. **Data/pilot evidence required:** Measured free SSD space, download/license confirmation.
5. **Settle before Eval?** **No** (does not touch VisA Eval; parity check must precede VisA main runs if enabled).

### `OD-21` — AU-PRO inclusion
1. **Precise unresolved question:** Whether to omit or include AU-PRO alongside Pixel AP (and Pixel AUROC if reported).
2. **Defensible options:** (a) Exclude AU-PRO (keep Pixel AP primary localization metric); (b) include only with pinned integration limit (e.g., 0.30), connectivity, normalization, canvas resolution, license-clean implementation, and reference tests.
3. **Recommendation and rationale:** Option (a) unless a verified, unambiguous implementation is pinned prior to evaluation.
4. **Data/pilot evidence required:** None from VisA; implementation/license review only.
5. **Settle before Eval?** **Yes** — before locking evaluation suite / examining Eval.

### `OD-22` — Repository visibility
1. **Precise unresolved question:** When/whether the private repository transitions to public.
2. **Defensible options:** (a) Remain private throughout protocol development and execution; (b) publish sanitized code/docs/aggregates after final license/data/secret review.
3. **Recommendation and rationale:** Option (a) until completion and audit.
4. **Data/pilot evidence required:** Final license, secret, and artifact-exclusion audit.
5. **Settle before Eval?** **No** (operational governance, independent of scientific Eval).

## 4. Decision closure template

For any newly resolved OD item, record: decision, chosen option/value, rationale, date, owner, affected documents, protocol version, and Git commit. Update all dependent documents in one reviewed change. Never resolve an OD solely in chat while leaving repository documents inconsistent.
