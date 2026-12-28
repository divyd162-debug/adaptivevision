# Claude S1–S12 to Gemini M0.4.1 C1–C12 Crosswalk

**Status:** Reconstructed crosswalk synchronized through S0 (`protocol-v0.9-pre-data` candidate, 28 December 2026). Not a one-to-one mapping by row number; several Gemini ledger entries combine multiple Claude findings.

| Claude finding | Subject | Gemini ledger coverage | Status after S0 (28 Dec 2026) |
|---|---|---|---|
| S1 | Exact quantile/order-statistic and ties | C8 | **Resolved at spec level:** `np.quantile(..., method="higher")`, ranks, strict `>` alarms/gate, inclusive `<=` match, strict `>` for both retrospective ROC operating points. Pin NumPy & test ties in `S1`/`S8`. |
| S2 | `tau0`/`tau_patch` and candidate selection logic | C8 + Replacement 1.2 | **Resolved:** immutable `M0`, append-only `M_dyn` (`OD-24`), rank-then-gate (`top30` → `gated_top30`), `min(d2_M0, d2_Mdyn)` guard. Does not guarantee defect overlap. |
| S3 | Epsilon estimator, dependence, and invalidity | C1/C11 | **Resolved at spec level (`OD-01`, `OD-02`, `OD-03` closed):** per-candidate cross-cluster estimator (`alpha_sup=0.20` primary; `0.30`/`0.50` sensitivity), normal-only Cal caveat preserved, and **fail-closed `OD-03`** (`M_cal < 5`, non-finite/`<=0` `tau_patch` or raw/final `epsilon_corr`, no fallback multiplier). |
| S4 | Quarantine quorum, TTL, and starvation diagnostics | C11/C12 | **Resolved at spec level (`OD-04`, `OD-05`, `OD-25` closed):** `m=2` primary (`m=1` sensitivity), `TTL=15`, immediate disposal, `E(r0)`, geometric vs assignment-realized support, 3-tuple `(origin; s1, s2)` promos, `OD-25` cross-run `entry_id`. Empirical starvation assessed at `S11`. |
| S5 | Tier A/Capsules allocation & cross-label duplicates | C2 | **Resolved (`OD-06`, `OD-07`, `OD-10`, `OD-18`, `OD-26`):** continuous `anomaly_cap = max(0, A_eff - 50)`, Capsules `N_eff >= 140` guard added in S0, `deduplication-defined source clusters` terminology standardized, Option P-1 pilot formula procedure-locked (`OD-08`). Awaits `S3` counts in `S4`. |
| S6 | Patch-to-mask mapping | C7 | **Resolved (`OD-12` closed):** binary `8×8`, positive fraction in `8×8`, and labelled `3×3` neighbourhood sensitivity proxy; explicit caveat that none is true CNN receptive field or exact causal attribution. |
| S7 | Pilot acceptance criteria & pre-S9 timing | C12 | **Structure resolved; numerics open (`OD-09`):** G2 uses paired `Pi(100)` + Pixel AP delta under Frozen-A common-queue (`OD-27`); G3 hardened (`N_norm_correct`, `N_promo_D`, `U_promo_D`, `R_D_to_C`, zero-denom FAIL, `<= 1/(1+m)` common-queue bound, co-joint floor). Numeric `theta_rel`, `K_min`, `U_min`, G1/G2 cutoffs, and block aggregation lock strictly **post-`S7`, pre-`S9`** (`v0.98-gates-locked`). |
| S8 | Preprocessing completeness | C9 | **Procedure-locked (`OD-11`, `OD-19`):** any-positive area pooling recommended primary with nearest comparison; single dataset/category-wide rule; fail-closed mode/alpha policy. Finalized at `S4` after `S3` archive inspection. |
| S9 | Cross-label duplicate handling | C2 | **Resolved (`OD-18`, `OD-26`):** mixed-label verified clusters excluded from all partitions; independent `Process B-dup` + `must-link`/`cannot-link` + smallest-distance-first complete-linkage + conflict escalation. Checkpoint/bands calibrated in `S3`. |
| S10 | RNG, `entry_id`, and cache-key completeness | C10 | **Resolved at spec level (`OD-25`, `OD-28`):** canonical UTF-8 JSON SHA-256 seed derivation, `PCG64`, legacy NumPy + Torch RNG coreset note, cross-run `entry_id` without `run_id` (composite key `(run_id, entry_id)`), full cache-key fields; `OD-28` scoped to declared image-level AUROC/AP contrasts (does not decide H4 inference). Verified by `S1`/`S7`/`S8` tests. |
| S11 | Disk thresholds, pixel-map ban & parity denom | C10/C12 | **Resolved at spec level:** persistent FP32 pixel maps prohibited; exact bounded-memory external-sort Pixel AP specified; parity denominator pinned to `max(||ref||_2, 1e-12)` with per-patch vs Frobenius distinction and zero discrete flips. Actual Mac M2 benchmarks deferred to `S1`/`S6`/`S9`. |
| S12 | Abbas overlap, literature matrix & novelty boundary | C5/C6 | **Updated in S0:** versioned records for Abbas (`2608.17775v1`), CLEANCON (`2608.23295v1`), BoundarySupport (`2608.23299v2`), InReaCh, Online-InReaCh, MeDS (`PMLR 306:106818–106844`), SoftPatch/+, Artola et al. (`10.1137/24M168492X`), diffusion GLAD, DMAD, FOADS (`2403.18201v2`), LeMO, FUN-AD (`WACV 2025`), plus S0 search candidates; honest verification-status discipline and narrow novelty statement applied. |

## Additional Claude blockers tracked through S0

1. **Pilot contamination:** pilot categories strictly disjoint from the five confirmatory categories; selected at `S4` via counts-only Option P-1 (`OD-08`).
2. **Poisoning estimand:** H1 uses `Pi(eta) = AUROC_B(eta,10%) - AUROC_B(0%,10%)`; pilot G2 uses paired `Pi(100)` + Pixel AP delta under Frozen-A common-queue (`OD-27`).
3. **Identifiability:** closed-loop `D−C` is not a pure quarantine effect; Frozen-A common-queue contrasts are diagnostic only and never blended with closed-loop results.
4. **Cold-start label:** operational small-bank/cold-start setting only (no unproven coverage claim).
5. **Workload arithmetic:** `125S` core / `245S` overall w/ OFAT per Fit size (`Fit-40` separate); pilot `372` core (`186`/Fit; optional OFAT `+180`/Fit).
6. **Local hardware:** zero target-Mac measurements exist prior to `S1`/`S6`/`S9`.
7. **Pre-S9 `OD-09`/`OD-17` gate, H2 CI rule & `H4`:** resolved timing mismatch across `01_DECISION_REGISTER.md` and `01_EVALUATION_AND_STATISTICS.md`; `OD-09` and `OD-17` lock strictly post-`S7` and pre-`S9` (`v0.98`), with zero Eval visible. The H2 CI acceptance rule is specified separately (`L_95(Delta_primary) > delta_min` via `OD-28`, plus co-primary anti-freeze; optional `Delta_alt` sensitivity `(Delta_alt - delta_min) > 2.8016 × SE(Delta_primary)` is CI-criterion-only, `delta_min` numeric value still open). `OD-28` does **not** silently extend to H4 fixed-`tau0` FPR/TPR measures; H4 retains 3 paired fixed-`tau0` measures + represented-distribution caveat + 5 open inference choices under `OD-17`.
8. **Confirmatory single-instance coverage gap:** `{pcb4, pcb1, pcb2, capsules, candle}` has zero single-instance coverage; claims scoped explicitly.

## Audit note

Before confirmatory freeze (`v1.0-confirmatory-frozen`), verify any archived original M0.4/M0.4.1 citations if exact historical quotations are used in the final report (`S14`).
