# Research Review History and Change Log

**Status:** Historical summary; does not replace original review reports.

| Stage | Work completed | Key decisions / outcomes |
|---|---|---|
| M0.1 | Initial literature search and paper collection | PatchCore and related industrial anomaly detection methods identified; initial Elicit material used. Elicit quota is exhausted and must not be requested again. |
| M0.2 | Consolidated literature and gap analysis | Research question narrowed around memory adaptation and the risk of incorrect feedback. Candidate datasets and methods compared. |
| M0.3 | Independent novelty review | Conditional GO to protocol development; Abbas et al. overlap acknowledged; observable alarm queue and reviewer mistakes identified as an empirical distinction. |
| M0.3.1–M0.3.4 | Evidence reconciliation, dataset and experimental-design work | VisA selected provisionally; `pcb3` flagged for duplicate audit; ShiftBench optional; MVTec AD2 and RoboCook-TAD excluded from mandatory dependencies. |
| M0.4 | Gemini experimental protocol | Four arms, reviewer-noise grid, candidate gate, quarantine, metrics, dataset allocations and Mac execution strategy proposed. |
| Claude M0.4 freeze audit | Independent adversarial methodology audit | NOT READY TO FREEZE. Identified pilot leakage, poisoning estimand ambiguity, allocation discontinuities, epsilon calibration, missing preprocessing and statistical decision rules. |
| M0.4.1 | Gemini correction/consolidation addendum | Corrected source positioning, quantile method, cluster IDs, epsilon proposal, mask proxy, statistical levels, RNG and pilot gates. It still contains open owner decisions and an anomaly-allocation discontinuity. |
| ChatGPT cross-audit | Independent reconciliation of M0.4.1 | Retain broad design; fix anomaly allocation rule; refine epsilon interpretation; ensure pilot/confirmatory separation; clarify estimands, pilot aggregation, preprocessing and source pinning. |
| Current documentation baseline | Full Antigravity document set drafted | Documents cover the project lifecycle but remain drafts. Owner decisions and local validation gates are explicit. |

## Key corrections that must survive into future versions

1. Abbas et al. already study human-guided PatchCore memory correction, novelty-gated insertion and a 10/20-image cold-start setting; do not claim these as novel. Their method uses ground-truth-derived error selection and simulated perfect feedback, and differs in feature/scoring/index details.
2. Primary review queue must be observable and alarm-driven; ground truth must not select queue candidates.
3. H1 poisoning harm is not B−A. Use B under noisy feedback versus B under the fixed `(0%,10%)` anchor, and report common-queue and closed-loop forms.
4. Closed-loop D−C is not a pure quarantine effect because future queues differ.
5. The Gemini M0.4.1 anomaly cap `A_eff-50` / `floor(0.35*A_eff)` jumps from 17 at A=50 to 1 at A=51. A continuous reserve-50 candidate rule is recorded, but remains owner approval.
6. Epsilon derived from normal Cal is a similarity heuristic; it cannot estimate defect-to-defect false corroboration or actual promotion probability in the operational queue.
7. Pilot categories must be separated from the five confirmatory categories.
8. The Mac's actual MPS parity, resource use and runtime remain unmeasured.

## Versioning

- M0.4 is the protocol baseline reviewed by Claude.
- M0.4.1 is Gemini's correction addendum, not a frozen protocol.
- This package is a consolidated documentation draft, not a new frozen research version. A formal M0.4.2 protocol revision should be issued only after owner decisions and the final independent audit.
