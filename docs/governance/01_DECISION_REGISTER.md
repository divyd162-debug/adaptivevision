# Owner Decision Register

**Status date:** 28 December 2026. Items below are unresolved unless explicitly marked otherwise.

| ID | Decision | Current recommendation | Trade-off / consequence | Status |
|---|---|---|---|---|
| OD-01 | Epsilon estimator | Per-candidate cross-cluster support estimator, described as similarity heuristic | Better operational analogue than pooled pair quantile, but Cal reference pool is small and not representative of reviewed alarm queue | OWNER DECISION |
| OD-02 | `alpha_sup` | Choose and preregister (candidate values 0.20/0.30/0.50) | Larger alpha widens epsilon and can reduce starvation while raising false corroboration risk | OWNER DECISION |
| OD-03 | Epsilon unstable fallback | Primary 0.50×tau_patch; 0.25 and 0.75 sensitivity only | Must be fixed before Eval; fallback is not calibrated | PROPOSED / OWNER CONFIRMATION |
| OD-04 | Quarantine quorum | Compare m=2 additional vs m=1 additional; do not choose silently | m=2 (3 total) stronger against coincidences but higher starvation; m=1 more promotable but weaker protection | OWNER DECISION |
| OD-05 | TTL | 15 subsequent reviewed steps | More time raises promotion opportunity and delay; shorter time may starve entries | PROVISIONAL |
| OD-06 | Anomaly allocation cap | Recommended `max(0, A_eff-50)` for all A_eff | Removes 17-to-1 reversal, preserves >=50 anomaly clusters for Eval where possible; A_eff<=50 yields k=0 and category ineligible for primary stream unless owner chooses otherwise | OWNER DECISION |
| OD-07 | One representative per duplicate cluster | Canonical lowest lexical path; report all members | Prevents cluster overweighting but discards within-cluster variation | OWNER DECISION |
| OD-08 | Pilot categories | Two from cashew, chewinggum, fryum, macaroni1, macaroni2, pipe_fryum after integrity audit | Pilot and confirmatory categories must remain disjoint | OWNER DECISION |
| OD-09 | Pilot G1/G2/G3 | Fit-20 primary, Fit-40 sensitivity; G2 uses paired `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP delta) in common-queue replay with identical reviewed inputs and deterministic paired draws (not Arm B vs Frozen A), closed-loop retained as operational diagnostics | Numeric thresholds remain provisional/unapproved; require telemetry for realized false-normal reviews, on-mask/off-mask admission proxies, image AUROC/Pixel AP, and category-seed block results; block aggregation, denominators, and G1/G3 queue modes remain open. G2 failure means poisoning not demonstrated under pilot conditions, not disproved in general | OWNER DECISION |
| OD-10 | Split seed | Fixed split_seed=0 across all experimental seeds | Enables paired Eval cluster resampling; seed variation then excludes split-partition variation | OWNER DECISION |
| OD-11 | Mask resize policy | Prefer predeclared any-positive area pooling for small-defect retention, or nearest with one category-wide contingency | Area pooling can dilate defects; nearest can erase small masks | OWNER DECISION |
| OD-12 | Mask spatial proxy | Report 8×8 cell and optionally 3×3 neighbourhood proxy | Neither is the true CNN receptive field | OWNER CONFIRMATION |
| OD-13 | Fit size | 20 primary; 40 sensitivity | Smaller bank has operational cold-start meaning; 40 sensitivity checks stability | PROVISIONAL |
| OD-14 | Seed count | 5 or 10 based on measured full-run runtime and budget | Compute vs run variability; no estimate before Stage 6 | OWNER DECISION |
| OD-15 | Wall-clock budget | Owner supplies max unattended runtime `T_budget` | Used to choose S deterministically, not post-hoc | OWNER DECISION |
| OD-16 | Primary aggregation | Equal-weight mean over categories of seed-averaged paired D−B AUROC deltas | Mean emphasizes magnitude; median is descriptive sensitivity | OWNER CONFIRMATION |
| OD-17 | Primary success / anti-freeze | Define numerical delta interval and clean-feedback adaptation floor | Avoids winning by admitting almost nothing; denominator must be unambiguous | OWNER DECISION |
| OD-18 | Dedup cluster assignment | Complete-linkage/diameter-bound and manual review policy | Cluster granularity changes effective N/A and allocation | OWNER CONFIRMATION after audit protocol |
| OD-19 | Preprocessing exceptions | Reject/adjudicate non-opaque alpha and unsupported modes; freeze exact target-size formula | Prevents silent image/mask geometry inconsistencies | OWNER CONFIRMATION |
| OD-20 | Optional MVTec check | Five-category partial baseline only; not main study | Consumes storage/time but can validate implementation | PROVISIONAL |
| OD-21 | AU-PRO | Exclude unless exact definition and license/implementation are settled | Avoid ambiguous metric or incompatible implementation | PROPOSED EXCLUSION |
| OD-22 | Main repository visibility | Private during protocol development | Public release later after dataset/license review and cleanup | PROVISIONAL |
| OD-23 | Review queue service timing | Score stream sequentially; immediately review each alarm FIFO until B=30, then continue scoring without reviews | Simpler closed-loop semantics, but no human service delay/backlog model; adding delay changes queue exposure. Remains open until owner chooses sequential immediate review versus delayed/backlog review model | OWNER CONFIRMATION |

## Decisions already supported in principle

- Keep four arms A/B/C/D.
- Keep observable FIFO alarm-driven review queue and no ground-truth queue selection.
- Keep `M0` immutable and backbone frozen.
- Main noise grid `(0,0)`, `(0,10)`, `(15,10)`, `(30,10)`; positive control `(100,10)` pilot only.
- Main five candidate categories remain provisional subject to data integrity.
- Keep pilot categories separate from confirmatory categories.
- Keep `N_fit=20` primary and 40 sensitivity as current working design.
- Keep FAISS out of main runtime initially; use isolated parity reference only if required.

## Decision closure template

For each OD item, record: decision, chosen option/value, rationale, date, owner, affected documents, protocol version and commit. Once decided, update all dependent documents in one reviewed change. Never resolve an OD only in a chat response while leaving repository documents inconsistent.
