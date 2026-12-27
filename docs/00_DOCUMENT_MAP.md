# Document Map and Authority Rules

**Status:** Active documentation index. Initial documentation publication is complete at `https://github.com/divyd162-debug/adaptivevision` (commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`). Current work is documentation review and research-protocol consolidation; the project protocol is not frozen and no implementation is authorized.

## Reading order

| Order | Document | Purpose | Authority/status |
|---:|---|---|---|
| 1 | [`01_PROJECT_CHARTER.md`](01_PROJECT_CHARTER.md) | Project purpose, scope and constraints | Project-level authority after owner approval |
| 2 | [`research/01_RESEARCH_PROTOCOL_DRAFT.md`](research/01_RESEARCH_PROTOCOL_DRAFT.md) | Research question, hypotheses, arms and current proposed protocol | Draft; not frozen |
| 3 | [`research/02_LITERATURE_POSITIONING.md`](research/02_LITERATURE_POSITIONING.md) | Related work, novelty limits and positioning | Provisional; targeted final search required |
| 4 | [`research/03_REVIEW_HISTORY_AND_CHANGELOG.md`](research/03_REVIEW_HISTORY_AND_CHANGELOG.md) | Review history and key corrections | Historical summary |
| 5 | [`research/04_CLAUDE_GEMINI_CROSSWALK.md`](research/04_CLAUDE_GEMINI_CROSSWALK.md) | Claude S1–S12 / Gemini C1–C12 coverage | Reconstructed crosswalk |
| 6 | [`data/01_DATASET_AND_INTEGRITY_PROTOCOL.md`](data/01_DATASET_AND_INTEGRITY_PROTOCOL.md) | Dataset acquisition, audit, deduplication and partitioning | Draft; `OD-06`/`OD-07`/`OD-10`/`OD-18` approved; `OD-11`/`OD-19` open |
| 7 | [`architecture/01_SYSTEM_ARCHITECTURE.md`](architecture/01_SYSTEM_ARCHITECTURE.md) | Components, processes and data flow | Draft architecture |
| 8 | [`architecture/02_ALGORITHM_SPECIFICATION.md`](architecture/02_ALGORITHM_SPECIFICATION.md) | **Canonical single source of truth** for operational step order, rank-then-gate, `OD-02` estimator, matching, disposal, TTL, `Qmax`/`Kmax`, `E(r0)`, invariants | Canonical provisional spec (protocol not frozen) |
| 9 | [`architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md`](architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md) | Data schemas, manifests, event-log telemetry, caches and outputs | Draft contracts |
| 10 | [`evaluation/01_EVALUATION_AND_STATISTICS.md`](evaluation/01_EVALUATION_AND_STATISTICS.md) | Metrics, estimands, quarantine reporting, statistical analysis | Draft; `OD-09`/`OD-16`/`OD-17`/`OD-21` open |
| 11 | [`validation/01_HARDWARE_AND_ENVIRONMENT.md`](validation/01_HARDWARE_AND_ENVIRONMENT.md) | Mac execution plan and environment constraints | Unmeasured until local validation |
| 12 | [`validation/02_TESTING_AND_PARITY.md`](validation/02_TESTING_AND_PARITY.md) | Tests, 16 quarantine edge cases, parity & pilot gates | Proposed gates; `OD-09` open |
| 13 | [`implementation/01_IMPLEMENTATION_ROADMAP.md`](implementation/01_IMPLEMENTATION_ROADMAP.md) | Ordered implementation milestones | Gated plan; implementation not authorized |
| 14 | [`implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) | Persistent rules for Antigravity | Mandatory agent instruction |
| 15 | [`implementation/03_MILESTONE_ACCEPTANCE.md`](implementation/03_MILESTONE_ACCEPTANCE.md) | Milestone deliverables and evidence requirements | Proposed acceptance contract |
| 16 | [`governance/01_DECISION_REGISTER.md`](governance/01_DECISION_REGISTER.md) | Approved (28 Dec 2026) and unresolved decisions with detailed analysis | Active register; protocol not frozen |
| 17 | [`governance/02_THREATS_TO_VALIDITY.md`](governance/02_THREATS_TO_VALIDITY.md) | Scientific and engineering validity threats | Living risk register |
| 18 | [`governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md`](governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md) | Reproducibility, provenance and change control | Mandatory operating policy |
| 19 | [`governance/04_SOURCE_REGISTER.md`](governance/04_SOURCE_REGISTER.md) | External evidence and source limitations | Evidence register |
| 20 | [`appendix/GLOSSARY.md`](appendix/GLOSSARY.md) | Terminology for PatchCore, feedback, memory and evaluation | Reference |
| 21 | [`prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) | Historical publication prompt (audit record only) | COMPLETED — DO NOT RUN AGAIN (commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`) |
| 22 | [`planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md`](planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md) | Draft consolidated integrated project review and proposed `S0`–`S14` roadmap (review baseline `10389a93245d4b5190382cb4bd3ef12e6d93b8fe`) | **DRAFT FOR INDEPENDENT REVIEW** — awaiting ChatGPT and owner evaluation; **NOT** owner-approved; proposed `S0`–`S14` roadmap is **NOT** approved; does **NOT** replace existing protocol/roadmap documents or authorize `S0`/implementation |

## Status vocabulary

- **DRAFT:** proposed text requiring review.
- **PROVISIONAL:** technically plausible design not yet owner-approved or locally validated.
- **OWNER DECISION:** a genuine scientific/operational choice that must not be silently chosen by an AI agent.
- **VALIDATION GATE:** a test that must pass before the dependent implementation stage or full experiment.
- **FROZEN:** explicitly approved by the project owner and recorded with date/commit. No document in this package is currently frozen.

## Authority order

1. The latest explicitly owner-approved frozen research protocol governs scientific behaviour.
2. The latest owner-approved architecture and implementation specification govern software structure.
3. This decision register governs unresolved choices. An unresolved item is not permission for an agent to guess.
4. Antigravity reports, generated notes and implementation assumptions are not authoritative unless reviewed and accepted.
5. External sources support facts about published methods, datasets and software; they do not decide project-specific experimental parameters.

When two documents conflict, stop the affected task, show the exact conflict and request owner direction. Do not choose whichever document is newer without checking approval status.
