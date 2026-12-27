# Threats to Validity and Risk Register

**Status:** Living register; not exhaustive until final literature and implementation audits.

| ID | Threat | Why it matters | Mitigation / required report |
|---|---|---|---|
| TV-01 | Reviewer noise is simulated, not real experts | Error rates and dependence may not match factory review behaviour | Explicitly call this controlled simulation; future expert study is separate |
| TV-02 | Alarm-only queue conditions the sample | Only images above tau0 are reviewed; false-normal exposure depends on detector recall and queue composition | Report queue composition and common-queue diagnostics |
| TV-03 | Small review budget | At B=30 and low eta_D_to_N, some runs may experience zero false-normal events | Report realized dose; pilot positive control; do not infer no risk from zero events |
| TV-04 | Quorum starvation | Under `OD-04`/`OD-05` (`m=2`, `TTL=15`, `B=30`), reaching 3 distinct deduplication-defined clusters inside 15 reviewed alarms may be rare, especially when defects consume TTL steps | Report geometric support opportunities vs assignment-realized votes, expiries (`0` vs `1` vote), `pending` right-censoring via `E(r0)`, and `m=1` sensitivity |
| TV-05 | Recurrent defects can corroborate | Distinct deduplication-defined clusters sharing a defect subtype can still corroborate and satisfy `m=2` | Report defect-subtype recurrence and offline-only support-label composition; never claim `m=2` prevents poisoning or that normal-only `epsilon_corr` bounds defect corroboration |
| TV-06 | Patch-mask proxy is not feature causality | CNN receptive fields overlap beyond nominal grid cells | Call it spatial-overlap proxy; report alternate windows and caveats |
| TV-07 | Duplicate clustering errors | Complete-linkage/manual review (`OD-18`) cannot guarantee removal of all same-specimen captures (pose/lighting shifts) or batch correlation | Audit candidate recall/precision, record excluded members, and avoid claiming physical-specimen or statistical independence |
| TV-08 | One-representative-per-cluster (`OD-07`) | Discards intra-cluster variation from modelling partitions and can shift sample composition | Approved 28 Dec 2026; retain all excluded members permanently in the audit manifest and document discarded counts |
| TV-09 | Five purposive categories | Results do not generalize to all manufacturing categories | Restrict claims to selected VisA categories |
| TV-10 | Fixed split across seeds (`OD-10`) | `split_seed=0` means between-seed variability excludes split-partition variability | Approved 28 Dec 2026; state conditional scope explicitly |
| TV-11 | Small number of seeds | Seed SD/quantiles unstable | Report all seed-level deltas; avoid overclaiming inferential strength |
| TV-12 | Epsilon Cal sample is small and selected | `alpha_sup=0.20` (`OD-02`) acts on ~29 Tier A / ~19 Capsules emitting clusters (assuming no ties); heuristic is normal-only | Report `M_cal`, `K`, tie counts, empirical Cal support distribution, and `OD-03` fallback status; never call `alpha_sup` an operational or defect probability |
| TV-13 | Gate and quarantine change memory volume | D may appear safer by barely adapting | Anti-freeze rule (`OD-09`/`OD-17`), clean-feedback adaptation floor, and `|M_dyn|` / promotion / expiry diagnostics |
| TV-14 | Closed-loop queues diverge | Arm contrasts combine adaptation and exposure changes | Report common-queue diagnostic separately alongside closed-loop operational results; common-queue never replaces closed-loop |
| TV-15 | Feature extraction backend differences | MPS/CPU discrepancies can change scores and decisions | Validate parity, use one backend for study, store backend provenance |
| TV-16 | Approximate coreset randomness | Different starting points/projection seeds change M0 | Seed both NumPy and Torch, pin source and log selected indices |
| TV-17 | Dataset/license ambiguity | Paper claims do not prove archive rights/access | Use official registry/source terms; exclude unverified datasets |
| TV-18 | Evaluation operating points use Eval | Post-hoc thresholds are not deployment calibrated | Label as retrospective diagnostics; report fixed Cal tau0 separately |
| TV-19 | Patch feature contamination may be off-mask | On/off mask proxy underestimates RF bleed | Report proxy limitations and any admission-level mask fractions as descriptive only |
| TV-20 | Positive control too artificial | 100% D→N may not represent realistic noise | Use only as exposure/mechanism test (`Pi(100)`, common-queue replay); not main study condition |
| TV-21 | Consumed partial-support patch loss (`m=2`) | Under immediate support-patch disposal, a normal patch casting vote #1 on an entry that later expires or stays pending is permanently discarded | Log consumed support patch ID, supported entry ID, and eventual fate (`promoted`/`expired`/`pending`); compare `m=1` sensitivity |
| TV-22 | Split-vote dilution across sibling Q entries | Correlated `gated_top30` patches from one origin image can hold disjoint partial votes from different supporting clusters under 1-to-1 matching | Report split-vote dilution counts, patch-competition losses, and geometric vs assignment-realized support counts |
| TV-23 | Review-budget horizon right-censoring | With `B=30` and `TTL=15`, entries at `r0 >= B_used - 14` are right-censored (`r0 = B_used - 1` cannot reach `m=2`; `r0 = B_used` cannot reach `m=1,2`) | Record as `pending` (not `expired`), report `E(r0) = min(15, B_used - r0)`, and separate censoring from TTL expiry |

## Failure interpretation

- If baseline parity fails, downstream results are not interpretable as PatchCore-based findings.
- If G1 fails, queue exposure is inadequate for the planned experiment.
- If G2 fails, the current setup did not show measurable poisoning under positive-control conditions; diagnose mechanism/exposure before claiming safety.
- If G3 fails, quarantine may starve or anti-freeze may fail; this can be an informative method limitation after validity checks.
- If D underperforms, report it. Do not tune against Eval and rerun as if confirmatory.
