# Claude S1–S12 to Gemini M0.4.1 C1–C12 Crosswalk

**Status:** Reconstructed against the Claude audit pasted in the conversation and Gemini M0.4.1. This is not a one-to-one mapping by row number. Several Gemini ledger entries combine multiple Claude findings.

| Claude finding | Subject | Gemini ledger coverage | Independent status after M0.4.1 |
|---|---|---|---|
| S1 | Exact quantile/order-statistic and ties | C8 | Mostly resolved: `method="higher"`, ranks and strict inequalities defined. Still pin NumPy version and test ties. |
| S2 | tau0/tau_patch and candidate selection logic | C8 plus Replacement 1.2 | Resolved with condition: immutable M0, append-only memory and max-patch score. Does not prove candidate overlaps defect. |
| S3 | Epsilon estimator, dependence and fallback | C1/C11 | Partially resolved: improved cluster-vote estimator, but small Cal-emitting pool, alpha owner choice and fallback primary selection remain. |
| S4 | Quarantine starvation diagnostics | C11/C12 | Partially resolved: TTL/support telemetry proposed; quorum still owner choice and promotion starvation is plausible. |
| S5 | Tier A/capsules allocation and cross-label duplicates | C2 | Partially resolved: split hash and cross-label rule improved, but anomaly cap has 50/51 discontinuity and must be replaced. |
| S6 | Patch-to-mask mapping | C7 | Partially resolved: nominal 8x8 cell proxy defined. Ensure it is not represented as receptive field; consider neighbourhood proxy. |
| S7 | Pilot acceptance criteria | C12 | Partially resolved: G1–G3 numeric proposals exist, but G2 comparator had to be corrected from Arm B vs Frozen A to paired `Pi(100)` in common-queue replay (see item 7 below); aggregation, denominators, thresholds, and zero cases remain owner decisions (`OD-09`). |
| S8 | Preprocessing completeness | C9 | Partially resolved: EXIF/RGB/resize/norm described, but target geometry, modes/alpha, mask rule need one binding specification. |
| S9 | Cross-label duplicate handling | C2 | Resolved in principle: mixed-label clusters excluded; implementation must verify manual adjudication. |
| S10 | RNG and cache-key completeness | C10 | Partially resolved: domain-separated seeds and cache fields proposed; canonical serialization, full algorithm hashes and RNG scope still need exact tests. |
| S11 | Disk thresholds and numerical precision/search parity | C10/C12 | Partially resolved: disk tiers and numeric tolerances proposed; thresholds remain estimates until local measurements. |
| S12 | Abbas overlap, research framing and contribution boundary | C5/C6 | Mostly resolved: no novelty claim for HITL PatchCore/cold-start/gating; targeted literature search still needed. |

## Additional Claude blockers not reducible to one ledger row

1. **Pilot contamination:** Claude required pilot categories to be outside the five confirmatory categories. M0.4.1 lists separate candidate pilot categories but must explicitly lock two before pilot outcomes and keep confirmatory Eval untouched.
2. **Poisoning estimand:** H1 must compare Arm B under eta_D_to_N noise with the `(0%,10%)` anchor, not B versus Frozen A. Evaluation document specifies `Pi(eta)` for H1 and `Pi(100)` for pilot G2, but final aggregation/decision interval and thresholds require owner confirmation.
3. **Identifiability:** closed-loop D−C is not pure quarantine effect; common-queue contrasts are diagnostics. This rule must appear in every analysis/report.
4. **Cold-start label:** call it small-bank/cold-start operational setting unless coverage limitation is independently demonstrated. Remove mandatory 200-image reference bank.
5. **Workload arithmetic:** two Fit sizes produce 360 adaptive pilot cells +12 frozen bases =372; primary Fit-20 gates use 180 adaptive +6 bases =186.
6. **Local hardware:** no target-Mac measurements exist. Keep MPS, memory, runtime and package claims as unvalidated until measured.
7. **Pilot G2 positive-control comparator (independent ChatGPT audit finding):** `docs/validation/02_TESTING_AND_PARITY.md` previously compared Arm B at `(100%,10%)` against Frozen Arm A, confounding poisoning with overall adaptation. Corrected across `02_TESTING_AND_PARITY.md`, `01_RESEARCH_PROTOCOL_DRAFT.md`, `01_EVALUATION_AND_STATISTICS.md`, and `OD-09` in `01_DECISION_REGISTER.md` to use the paired poisoning-specific contrast `Pi(100) = AUROC_B(100%,10%) - AUROC_B(0%,10%)` (and paired Pixel AP difference) under common-queue replay with identical reviewed input images and deterministic paired random draws. Closed-loop results remain operational diagnostics; existing numerical thresholds remain provisional/unapproved (`OD-09`); telemetry must cover realized false-normal reviews, on-mask and off-mask admission proxies, image AUROC and Pixel AP, and category-seed block results; G2 failure means poisoning was not demonstrated under pilot conditions, not that memory poisoning is disproved in general.

## Freeze use

Before freeze, verify each row against the original Claude audit and the complete source M0.4/M0.4.1 texts. If a source passage is more specific than this summary, update the governing document.
