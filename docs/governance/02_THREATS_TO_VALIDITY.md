# Threats to Validity and Risk Register

**Status:** Living register; not exhaustive until final literature and implementation audits.

| ID | Threat | Why it matters | Mitigation / required report |
|---|---|---|---|
| TV-01 | Reviewer noise is simulated, not real experts | Error rates and dependence may not match factory review behaviour | Explicitly call this controlled simulation; future expert study is separate |
| TV-02 | Alarm-only queue conditions the sample | Only images above tau0 are reviewed; false-normal exposure depends on detector recall and queue composition | Report queue composition and common-queue diagnostics |
| TV-03 | Small review budget | At B=30 and low eta_D_to_N, some runs may experience zero false-normal events | Report realized dose; pilot positive control; do not infer no risk from zero events |
| TV-04 | Quorum starvation | Three total clusters may be rare within 15 reviewed steps | Log structurally promotable entries, support opportunities, expiry and promotions |
| TV-05 | Recurrent defects can corroborate | Similar defect subtypes may be repeated and falsely support one another | Report defect subtype recurrence and acknowledge normal-only epsilon cannot bound this |
| TV-06 | Patch-mask proxy is not feature causality | CNN receptive fields overlap beyond nominal grid cells | Call it spatial-overlap proxy; report alternate windows and caveats |
| TV-07 | Duplicate clustering errors | False merges or missed near duplicates alter effective sample counts/leakage | Candidate recall/precision audits, manual review and cluster sensitivity |
| TV-08 | One-representative-per-cluster | Discards intra-cluster variation and can bias sample composition | Owner approval; report members discarded and alternative cluster-level analysis if warranted |
| TV-09 | Five purposive categories | Results do not generalize to all manufacturing categories | Restrict claims to selected VisA categories |
| TV-10 | Fixed split across seeds | Between-seed variability excludes split variability | State conditional scope; separate split sensitivity only if predeclared |
| TV-11 | Small number of seeds | Seed SD/quantiles unstable | Report all seed-level deltas; avoid overclaiming inferential strength |
| TV-12 | Epsilon Cal sample is small and selected | Candidate-emitting Cal clusters are about 20% under q80 threshold; statistic is a heuristic | Report M_cal, interval, candidate support distribution and fallback |
| TV-13 | Gate and quarantine change memory volume | D may appear safer by barely adapting | Anti-freeze rule, clean-feedback adaptation floor and volume diagnostics |
| TV-14 | Closed-loop queues diverge | Arm contrasts combine adaptation and exposure changes | Report common-queue diagnostic separately; avoid pure causal claims |
| TV-15 | Feature extraction backend differences | MPS/CPU discrepancies can change scores and decisions | Validate parity, use one backend for study, store backend provenance |
| TV-16 | Approximate coreset randomness | Different starting points/projection seeds change M0 | Seed both NumPy and Torch, pin source and log selected indices |
| TV-17 | Dataset/license ambiguity | Paper claims do not prove archive rights/access | Use official registry/source terms; exclude unverified datasets |
| TV-18 | Evaluation operating points use Eval | Post-hoc thresholds are not deployment calibrated | Label as retrospective diagnostics; report fixed Cal tau0 separately |
| TV-19 | Patch feature contamination may be off-mask | On/off mask proxy underestimates RF bleed | Report proxy limitations and any admission-level mask fractions as descriptive only |
| TV-20 | Positive control too artificial | 100% D→N may not represent realistic noise | Use only as exposure/mechanism test; not main study condition |

## Failure interpretation

- If baseline parity fails, downstream results are not interpretable as PatchCore-based findings.
- If G1 fails, queue exposure is inadequate for the planned experiment.
- If G2 fails, the current setup did not show measurable poisoning under positive-control conditions; diagnose mechanism/exposure before claiming safety.
- If G3 fails, quarantine may starve or anti-freeze may fail; this can be an informative method limitation after validity checks.
- If D underperforms, report it. Do not tune against Eval and rerun as if confirmatory.
