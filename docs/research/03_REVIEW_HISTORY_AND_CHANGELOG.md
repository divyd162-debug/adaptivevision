# Research Review History and Change Log

**Status:** Historical summary through S0 (28 December 2026); does not replace original review reports or Git history.

| Stage / Commit | Work completed | Key decisions / outcomes |
|---|---|---|
| M0.1 | Initial literature search and paper collection | PatchCore and related industrial AD methods identified; initial Elicit material used (quota exhausted; never request Elicit again). |
| M0.2 | Consolidated literature and gap analysis | Narrowed question around memory adaptation and incorrect feedback risk. |
| M0.3 | Independent novelty review | Conditional GO to protocol development; Abbas et al. overlap acknowledged. |
| M0.3.1–M0.3.4 | Evidence reconciliation, dataset and design work | VisA selected provisionally; `pcb3` flagged; ShiftBench optional; MVTec AD2 and RoboCook-TAD excluded. |
| M0.4 | Gemini experimental protocol | Four arms, noise grid, gate, quarantine, metrics, allocations, Mac plan proposed. |
| Claude M0.4 freeze audit | Independent adversarial methodology audit | NOT READY TO FREEZE: pilot leakage, poisoning estimand, allocation discontinuity, epsilon calibration, preprocessing, statistical rules. |
| M0.4.1 | Gemini correction/consolidation addendum | Updated positioning, quantile method, cluster IDs, epsilon proposal, mask proxy, RNG, pilot gates (contained 50/51 discontinuity). |
| ChatGPT cross-audit | Independent reconciliation of M0.4.1 | Fix anomaly cap; refine epsilon semantics; pilot/confirmatory separation; clarify estimands, preprocessing, source pinning. |
| `38bd567df03803084d0e92fcf3944e05a86ce8f8` | Initial GitHub documentation publication | Complete planning baseline published. |
| `7631ed7cd59928b96dc8b7ad518794128c15e1dd` | Independent AdaptiveVision review reconciliation | Pilot G2 corrected from Arm B vs Frozen A to paired `Pi(100)` common-queue; tighter caveats across docs. |
| `10389a93245d4b5190382cb4bd3ef12e6d93b8fe` | Owner decisions & quarantine audit reconciliation | Approved `OD-02`, `OD-04`, `OD-05`, **`OD-06`**, `OD-07`, `OD-10`, `OD-18`, `OD-23`, support-patch disposal, and canonical 11-step matching. |
| `9439a54` → `60daf9f30143ec443f304cf9eef4712384fe45d9` | Planning/audit draft & Claude/ChatGPT rounds 1–3 | Created `DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md` (19-gap audit, acyclic `S0`–`S14` proposal, pre-S9 gate, `H4`, `U-Full` Eval, streaming Pixel AP, literature checks). |
| **S0 (on baseline `60daf9f30143ec443f304cf9eef4712384fe45d9`)** | **Pre-data protocol and specification closure** (`98b9e7c`) | Recorded standing owner authorization (28 Dec 2026); closed `OD-01`, `OD-03` (fail-closed), `OD-12`, `OD-16`, `OD-21`, `OD-24` (append-only `M_dyn`), `OD-25` (cross-run `entry_id`), `OD-27` (Frozen-A common-queue), `OD-28` (`B_boot=2,000` bootstrap); procedure-locked `OD-08` (Option P-1), `OD-11`, `OD-19`, `OD-26` (`Process B-dup`); reconciled G3/H4 definitions without inventing numeric thresholds; locked staged pre-S9 timing (`v0.98`); unified `S0`–`S14` roadmap; resolved 19-gap checklist (leaving `.gitignore` for `S1`); updated `04_SOURCE_REGISTER.md` & `02_LITERATURE_POSITIONING.md` with API-verified versioned records & honest status discipline; recorded `OD-22` observed `PUBLIC` visibility mismatch; marked planning draft historical. **`protocol-v0.9-pre-data` tag withheld pending independent S0 audit.** |
| **S0 audit follow-up (on `98b9e7cd80dcaf0ceb0f2c06b3a9c5a53cd816ed`)** | **H2 CI rule & `OD-28`/`H4` scope corrections** | Restored accepted H2 CI acceptance rule in `01_EVALUATION_AND_STATISTICS.md` §8.2 (`L_95(Delta_primary) > delta_min` via `OD-28`, plus co-primary anti-freeze; optional `Delta_alt` sensitivity `(Delta_alt - delta_min) > 2.8016 × SE(Delta_primary)` for CI criterion only, never comparing `delta_min` directly to `MDE80`); removed ambiguous `H4` contrasts from `OD-28` step 4 and clarified `OD-28` covers declared image-level AUROC/AP contrasts only (does not extend silently to H4 fixed-`tau0` FPR/TPR or decide any of the five open `OD-17` H4 inference choices). Synchronized across `01_DECISION_REGISTER.md`, `01_RESEARCH_PROTOCOL_DRAFT.md`, and `04_CLAUDE_GEMINI_CROSSWALK.md`. **`protocol-v0.9-pre-data` tag remains withheld pending independent ChatGPT audit.** |

## Key corrections preserved in S0

1. Abbas et al. (2026) already study HITL PatchCore memory correction, novelty-gated insertion, and 10/20-image cold-start settings (GT error pool, perfect simulated feedback); no first-ever claims.
2. Primary review queue is strictly observable and alarm-driven (`OD-23`); zero ground-truth queue selection.
3. H1 poisoning harm is `Pi(eta) = AUROC_B(eta,10%) - AUROC_B(0%,10%)`, never `B - A`; pilot G2 uses paired `Pi(100)` under Frozen-A common-queue replay (`OD-27`).
4. Closed-loop `D - C` is not a pure quarantine effect; common-queue replay is diagnostic only and never blended with closed-loop results.
5. **Owner-approved `OD-06` (`10389a9`, 28 Dec 2026):** continuous `anomaly_cap = max(0, A_eff - 50)` replaced the discontinuous M0.4.1 `50/51` branch (`17 -> 1`); Capsules also enforces `N_eff >= 140` (added in S0).
6. `epsilon_corr` from normal-only `Cal` is a similarity quantile (`OD-01`/`OD-02`), never an operational promotion or defect false-corroboration probability; invalid cases fail closed (`OD-03`: `M_cal < 5`, non-finite/`<=0` `tau_patch` or raw/final `epsilon_corr`).
7. Pilot categories are disjoint from the five confirmatory categories (selected at `S4` via Option P-1 counts-only rule, `OD-08`); confirmatory categories provide zero single-instance coverage.
8. `OD-09` and `OD-17` lock strictly post-`S7` and pre-`S9` (`protocol-v0.98-gates-locked`) with zero Eval outcomes visible; no numeric thresholds invented in S0. H2's CI rule (`L_95(Delta_primary) > delta_min` via `OD-28`, plus co-primary anti-freeze) is specified separately from the five open `H4` inference choices; `OD-28` covers declared image-level AUROC/AP contrasts only and does not silently govern H4 fixed-`tau0` FPR/TPR intervals.
9. `M_dyn` is append-only (`OD-24`), `entry_id` excludes `run_id` (`OD-25`), and persistent per-run FP32 pixel maps are prohibited (exact streaming Pixel AP only).
10. Local Mac M2 MPS parity, RAM, disk, and runtime remain unmeasured until `S1`/`S6`/`S9`.

## Versioning

- `M0.4` / `M0.4.1`: historical protocol drafts.
- `S0` output: `protocol-v0.9-pre-data` **candidate** (tag withheld until independent S0 audit passes).
- Subsequent staged tags: `protocol-v0.95-split-locked` (`S4`) → `protocol-v0.98-gates-locked` (post-`S7`, pre-`S9`) → `protocol-v1.0-pilot-ready` (`S9`/`S10`) → `protocol-v1.0-confirmatory-frozen` (post-`S11` Go).
