# Document Map and Authority Rules

**Status (28 December 2026 — S0 closure):** Active documentation index. Historical publication commit: `38bd567df03803084d0e92fcf3944e05a86ce8f8`; subsequent reconciliations: `7631ed7`, `10389a9`; pre-S0 planning-review baseline: `60daf9f30143ec443f304cf9eef4712384fe45d9`. S0 reconciles the authoritative documentation set into the **`protocol-v0.9-pre-data` candidate** (tag withheld pending independent S0 audit; **scientific protocol is not yet frozen**). Standing owner authorization (28 December 2026) covers S0 and all future planned software implementation phases, subject to per-phase dependencies, acceptance criteria, stop conditions, and separately gated actions (dataset/weight downloads, pilot/confirmatory runs, public release, visibility changes, global/system edits, destructive deletion).

## Reading order

| Order | Document | Purpose | Authority / status |
|---:|---|---|---|
| 1 | [`01_PROJECT_CHARTER.md`](01_PROJECT_CHARTER.md) | Project purpose, scope, constraints, and standing authorization | Project-level authority (`v0.9-pre-data` candidate) |
| 2 | [`research/01_RESEARCH_PROTOCOL_DRAFT.md`](research/01_RESEARCH_PROTOCOL_DRAFT.md) | Research question, hypotheses, arms, staged protocol tags, and experimental design | Reconciled pre-data draft (`v0.9-pre-data` candidate; not frozen) |
| 3 | [`research/02_LITERATURE_POSITIONING.md`](research/02_LITERATURE_POSITIONING.md) | Related work, novelty limits, narrow novelty statement, and targeted search notes | Updated in S0; full-PDF checks remain incomplete where explicitly noted |
| 4 | [`research/03_REVIEW_HISTORY_AND_CHANGELOG.md`](research/03_REVIEW_HISTORY_AND_CHANGELOG.md) | Review history and reconciliation changelog through S0 | Historical summary |
| 5 | [`research/04_CLAUDE_GEMINI_CROSSWALK.md`](research/04_CLAUDE_GEMINI_CROSSWALK.md) | Claude S1–S12 / Gemini C1–C12 status crosswalk synced to S0 | Reconstructed crosswalk |
| 6 | [`data/01_DATASET_AND_INTEGRITY_PROTOCOL.md`](data/01_DATASET_AND_INTEGRITY_PROTOCOL.md) | Dataset acquisition, `Process B-dup` audit, `OD-06`/`OD-07`/`OD-10`/`OD-18`/`OD-26`, pilot Option P-1, and partition rules | Pre-data protocol (`OD-08`/`OD-11`/`OD-19`/`OD-26` checkpoints locked at S3–S4) |
| 7 | [`architecture/01_SYSTEM_ARCHITECTURE.md`](architecture/01_SYSTEM_ARCHITECTURE.md) | Acyclic component architecture (`Process B-dup` isolated from `S6`), runtime separation, and failure containment | Reconciled architecture (`v0.9-pre-data` candidate) |
| 8 | [`architecture/02_ALGORITHM_SPECIFICATION.md`](architecture/02_ALGORITHM_SPECIFICATION.md) | **Canonical single source of truth** for operational step order, rank-then-gate, `OD-01`–`OD-05`, `OD-23`–`OD-25`, `OD-27`, matching, disposal, TTL, `Qmax`/`Kmax`, `E(r0)`, invariants | Canonical pre-data spec (`v0.9-pre-data` candidate; not frozen) |
| 9 | [`architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md`](architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md) | Data schemas, cross-run `entry_id` (`OD-25`), manifests, event-log telemetry, caches, and persistent pixel-map prohibition | Reconciled contracts (`v0.9-pre-data` candidate) |
| 10 | [`evaluation/01_EVALUATION_AND_STATISTICS.md`](evaluation/01_EVALUATION_AND_STATISTICS.md) | Metrics, strict-`>` ROC, exact Pixel AP, `OD-16`/`OD-21`/`OD-28` bootstrap, G3/H4 definitions, workload arithmetic, pre-S9 timing | Reconciled evaluation spec (`OD-09`/`OD-17` numeric values open until pre-S9) |
| 11 | [`validation/01_HARDWARE_AND_ENVIRONMENT.md`](validation/01_HARDWARE_AND_ENVIRONMENT.md) | Mac execution plan and environment constraints | Unmeasured reference (note: legacy `"Stage 6"` text left untouched in S0 scope; sync in S1) |
| 12 | [`validation/02_TESTING_AND_PARITY.md`](validation/02_TESTING_AND_PARITY.md) | Test layers, 16 quarantine edge cases, exact Pixel AP parity, parity denominator, hardened G1–G3 structure | Reconciled validation contract (`OD-09` numeric floors open until pre-S9) |
| 13 | [`implementation/01_IMPLEMENTATION_ROADMAP.md`](implementation/01_IMPLEMENTATION_ROADMAP.md) | Acyclic `S0`–`S14` dependency roadmap and staged protocol tags | Active staged roadmap (replaces legacy `M0`–`M11`) |
| 14 | [`implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) | Persistent operating rules and standing authorization record for Antigravity | Mandatory agent instruction |
| 15 | [`implementation/03_MILESTONE_ACCEPTANCE.md`](implementation/03_MILESTONE_ACCEPTANCE.md) | `S0`–`S14` deliverables, acceptance evidence, and stop conditions | Active acceptance matrix |
| 16 | [`governance/01_DECISION_REGISTER.md`](governance/01_DECISION_REGISTER.md) | Closed, procedure-locked, and open owner decisions (`OD-01`–`OD-28`) with staged lock timing | Active single decision register |
| 17 | [`governance/02_THREATS_TO_VALIDITY.md`](governance/02_THREATS_TO_VALIDITY.md) | Scientific and engineering validity threats | Living risk register |
| 18 | [`governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md`](governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md) | Reproducibility, RNG derivation, staged protocol tags, amendment control, and Git workflow | Mandatory operating policy |
| 19 | [`governance/04_SOURCE_REGISTER.md`](governance/04_SOURCE_REGISTER.md) | Versioned bibliographic records and honest verification-status notes | Evidence register (updated in S0) |
| 20 | [`appendix/GLOSSARY.md`](appendix/GLOSSARY.md) | Terminology for PatchCore, feedback, quarantine, evaluation, and governance | Expanded reference (updated in S0) |
| 21 | [`prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) | Historical publication prompt (audit record only) | COMPLETED — DO NOT RUN AGAIN (commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`) |
| 22 | [`planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md`](planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md) | Historical planning/audit artifact capturing the pre-S0 integrated review and 19-gap audit | **HISTORICAL PLANNING/AUDIT ARTIFACT** — superseded as operational guidance by the canonical documents above; **not** an alternative source of truth |

## Status vocabulary

- **DRAFT / CANDIDATE:** proposed or reconciled text awaiting acceptance review or tag approval.
- **OWNER-APPROVED / CLOSED:** explicitly adopted by owner decision (recorded with date and register ID in `governance/01_DECISION_REGISTER.md`).
- **PROCEDURE-LOCKED:** deterministic selection, calibration, or audit procedure is locked, while exact numeric outputs/checkpoints await scheduled non-Eval evidence (`S3`–`S4`, `S7`, or `S9`).
- **OWNER DECISION (OPEN):** a genuine scientific, practical-utility, budget, or governance choice that must not be invented or silently guessed by an AI agent.
- **VALIDATION GATE:** a test or audit that must pass before the dependent stage proceeds.
- **FROZEN (`protocol-v1.0-confirmatory-frozen`):** complete confirmatory protocol locked after `S11` passes predeclared gates and before any confirmatory Eval outcome is inspected. Staged tags (`v0.9-pre-data`, `v0.95-split-locked`, `v0.98-gates-locked`, `v1.0-pilot-ready`) lock subsets progressively.

## Authority order

1. The latest owner-approved protocol tag / frozen specification governs scientific behaviour (`02_ALGORITHM_SPECIFICATION.md` is the canonical single source of truth for algorithm mechanics).
2. `governance/01_DECISION_REGISTER.md` governs approved, procedure-locked, and open choices. An open item is never permission for an agent to invent a value.
3. Authoritative architecture, data, evaluation, validation, and implementation documents govern software structure, contracts, and stage gates.
4. `planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md` and `prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md` are historical audit records and must never override canonical documents.
5. Antigravity reports, generated notes, and unverified implementation assumptions are not authoritative unless reviewed and accepted.
6. External sources support facts about published methods, datasets, and software; they do not decide project-specific experimental parameters or licensing outside their explicit terms.

When two canonical documents conflict, stop the affected task, show the exact conflict, and seek owner direction. Do not choose whichever document is newer without checking approval status.
