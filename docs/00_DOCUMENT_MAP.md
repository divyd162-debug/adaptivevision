# Document Map and Authority Rules

**Status (29 December 2026 — Option B Closeout `P8.6` / `OD-31`):** Active documentation index. **`S0`–`S3`** remain preserved (`protocol-v0.9-pre-data` signed annotated tag, object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`, **unchanged**; local ED25519 SSH verified, GitHub API `unknown_key`). Option B research **`P8.2`–`P8.5.1`** is complete (`P8.4` and `P8.5.1` both **`PASS WITH CAVEATS`**) and **`P8.6`** closes out documentation governance (`OD-31` addendum). **VisA physical-instance identity evaluation was NOT completed.** **Original `S4`–`S14` PatchCore research remains PAUSED** (`OD-26`, `OD-29`, `OD-30` preserved unmodified). Software implementation is a separate future track. **Active separate application track (`V0`–`V5` complete; `V6` not started):** [`docs/visual_retrieval/`](visual_retrieval/00_PRODUCT_SPECIFICATION.md) holds the *AdaptiveVision Visual Retrieval & Review* specifications and [`V1_BASELINE_AUDIT.md`](visual_retrieval/V1_BASELINE_AUDIT.md)–[`V5_IMPLEMENTATION_REPORT.md`](visual_retrieval/V5_IMPLEMENTATION_REPORT.md) (not the resumed PatchCore experiment; `V6` requires separate authorization).

## Reading order

| Order | Document | Purpose | Authority / status |
|---:|---|---|---|
| 1 | [`research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`](research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md) | **Option B pivot (`OD-30`, `P8.2`) + `OD-31` (`P8.6`) construct/literature addendum:** revised title (*Construct-Operational Shift*), `RQ1`–`RQ3`, distinctions A–F, excluded claims, `P8.3` plan, and `P8.2`–`P8.6` closeout status | **ACTIVE CLOSEOUT RECORD** (`OD-30` preserved + `OD-31` addendum, 29 Dec 2026; `v0.9-pre-data` unchanged) |
| 2 | [`01_PROJECT_CHARTER.md`](01_PROJECT_CHARTER.md) | Original PatchCore project purpose, scope, constraints, and standing authorization | Preserved paused baseline (`S0`–`S3`; original `S4`–`S14` paused per `OD-30`) |
| 2 | [`research/01_RESEARCH_PROTOCOL_DRAFT.md`](research/01_RESEARCH_PROTOCOL_DRAFT.md) | Research question, hypotheses, arms, staged protocol tags, and experimental design | Reconciled pre-data spec (published `S0` baseline `protocol-v0.9-pre-data`; `OD-20` excluded at `S2`; not frozen) |
| 3 | [`research/02_LITERATURE_POSITIONING.md`](research/02_LITERATURE_POSITIONING.md) | Related work, novelty limits, narrow novelty statement, and targeted search notes | Updated in S0; full-PDF checks remain incomplete where explicitly noted |
| 4 | [`research/03_REVIEW_HISTORY_AND_CHANGELOG.md`](research/03_REVIEW_HISTORY_AND_CHANGELOG.md) | Review history and reconciliation changelog through S0 | Historical summary |
| 5 | [`research/04_CLAUDE_GEMINI_CROSSWALK.md`](research/04_CLAUDE_GEMINI_CROSSWALK.md) | Claude S1–S12 / Gemini C1–C12 status crosswalk synced to published `S0` baseline | Reconstructed crosswalk (published `S0` pre-data baseline; not frozen) |
| 6 | [`data/01_DATASET_AND_INTEGRITY_PROTOCOL.md`](data/01_DATASET_AND_INTEGRITY_PROTOCOL.md) | Dataset acquisition, `Process B-dup` audit, `OD-06`/`OD-07`/`OD-10`/`OD-18`/`OD-20`/`OD-26`, pilot Option P-1, and partition rules | Pre-data protocol (`S2` rights/`DATA_ROOT`/`OD-20` closed; zero downloads; `OD-08`/`OD-11`/`OD-19`/`OD-26` checkpoints pending `S3`–`S4`) |
| 7 | [`architecture/01_SYSTEM_ARCHITECTURE.md`](architecture/01_SYSTEM_ARCHITECTURE.md) | Acyclic component architecture (`Process B-dup` isolated from `S6`), runtime separation, and failure containment | Reconciled architecture (published `S0` pre-data baseline; `S6`/`S9` unmeasured; not frozen) |
| 8 | [`architecture/02_ALGORITHM_SPECIFICATION.md`](architecture/02_ALGORITHM_SPECIFICATION.md) | **Canonical single source of truth** for operational step order, rank-then-gate, `OD-01`–`OD-05`, `OD-23`–`OD-25`, `OD-27`, matching, disposal, TTL, `Qmax`/`Kmax`, `E(r0)`, invariants | Canonical pre-data spec (published `S0` baseline; data-, pre-`S9`-, and `S9`-dependent decisions open; not frozen) |
| 9 | [`architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md`](architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md) | Data schemas, cross-run `entry_id` (`OD-25`), manifests, event-log telemetry, caches, and persistent pixel-map prohibition | Reconciled contracts (published `S0` pre-data baseline; `S1` `.gitignore`/cache implemented; not frozen) |
| 10 | [`evaluation/01_EVALUATION_AND_STATISTICS.md`](evaluation/01_EVALUATION_AND_STATISTICS.md) | Metrics, strict-`>` ROC, exact Pixel AP, `OD-16`/`OD-21`/`OD-28` bootstrap, G3/H4 definitions, workload arithmetic, pre-S9 timing | Reconciled evaluation spec (published `S0` pre-data baseline; `OD-09`/`OD-17` numeric values & 5 H4 choices open until pre-`S9`; not frozen) |
| 11 | [`validation/01_HARDWARE_AND_ENVIRONMENT.md`](validation/01_HARDWARE_AND_ENVIRONMENT.md) | Mac execution plan and environment constraints | `S1` host baseline measured (legacy `"Stage 6"` synced to `S9` in `S1`); `S6`/`S9` workload benchmarks pending |
| 12 | [`validation/02_TESTING_AND_PARITY.md`](validation/02_TESTING_AND_PARITY.md) | Test layers, 16 quarantine edge cases, exact Pixel AP parity, parity denominator, hardened G1–G3 structure | Reconciled validation contract (published `S0` pre-data baseline; `OD-09` numeric floors open until pre-`S9`; not frozen) |
| 13 | [`implementation/01_IMPLEMENTATION_ROADMAP.md`](implementation/01_IMPLEMENTATION_ROADMAP.md) | Completed Option B `P8.2`–`P8.6` closeout, paused `S0`–`S14` roadmap, and separate future implementation track | Active closeout roadmap |
| 14 | [`implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) | Persistent operating rules and standing authorization record for Antigravity | Mandatory agent instruction |
| 15 | [`implementation/03_MILESTONE_ACCEPTANCE.md`](implementation/03_MILESTONE_ACCEPTANCE.md) | `S0`–`S14` deliverables, acceptance evidence, and stop conditions | Active acceptance matrix |
| 16 | [`governance/01_DECISION_REGISTER.md`](governance/01_DECISION_REGISTER.md) | Closed, procedure-locked, and open owner decisions (`OD-01`–`OD-31`, incl. historical `OD-30` & `OD-31` addendum) with staged lock timing | Active single decision register |
| 17 | [`governance/02_THREATS_TO_VALIDITY.md`](governance/02_THREATS_TO_VALIDITY.md) | Scientific and engineering validity threats | Living risk register |
| 18 | [`governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md`](governance/03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md) | Reproducibility, RNG derivation, staged protocol tags, amendment control, and Git workflow | Mandatory operating policy |
| 19 | [`governance/04_SOURCE_REGISTER.md`](governance/04_SOURCE_REGISTER.md) | Versioned bibliographic records and honest verification-status notes (`SRC-01`–`SRC-29`; `P8.5.1`/`P8.6` `19/25` full-PDF verification synced for `SRC-29`/core sources) | Evidence register (updated in `P8.6`) |
| 20 | [`appendix/GLOSSARY.md`](appendix/GLOSSARY.md) | Terminology for PatchCore, feedback, quarantine, evaluation, and governance | Expanded reference (updated in S0) |
| 21 | [`prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) | Historical publication prompt (audit record only) | COMPLETED — DO NOT RUN AGAIN (commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`) |
| 22 | [`planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md`](planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md) | Historical planning/audit artifact capturing the pre-S0 integrated review and 19-gap audit | **HISTORICAL PLANNING/AUDIT ARTIFACT** — superseded as operational guidance by the canonical documents above; **not** an alternative source of truth |

## Separate application track — AdaptiveVision Visual Retrieval & Review (`V0`–`V5` complete; `V6` not started)

`V0` (`7a1a646`), `V1` (`72382e0`), `V2` (`c45a113`), `V3` (`035a486`), `V4` (`58fb928`), and `V5` (synthetic retrieval benchmark, dataset suitability & leakage record, regression hardening, CycloneDX 1.5 SBOM) are complete locally on the active **separate application track**, not the resumed PatchCore `S4`–`S14` experiment. Option B research (`P8.2`–`P8.6`, `OD-30`/`OD-31`) remains complete and closed. `V6` has **not** started.

| Order | Document | Purpose | Authority / status |
|---:|---|---|---|
| V0.1 | [`visual_retrieval/00_PRODUCT_SPECIFICATION.md`](visual_retrieval/00_PRODUCT_SPECIFICATION.md) | Product goal, scope, `VR-ADR-018` four-dimension relationship ontology, workflows, FRs, and non-goals | V4-reconciled baseline (`§5` updated for `VR-ADR-018`) |
| V0.2 | [`visual_retrieval/01_SYSTEM_ARCHITECTURE.md`](visual_retrieval/01_SYSTEM_ARCHITECTURE.md) | Local-first modular monolith, runtime/worker isolation, storage layout, SPA serving, and index-generation contract | V4-updated baseline |
| V0.3 | [`visual_retrieval/02_DATA_MODEL_AND_API_CONTRACTS.md`](visual_retrieval/02_DATA_MODEL_AND_API_CONTRACTS.md) | Entities, SQLite contract, implemented V2–V4 `/api/v1` routes, `review_event_v1`, and `review_audit_export_v1` | V4-updated baseline |
| V0.4 | [`visual_retrieval/03_EVALUATION_AND_ACCEPTANCE.md`](visual_retrieval/03_EVALUATION_AND_ACCEPTANCE.md) | Engineering validation vs. identity-GT eligibility, synthetic fixtures, retrieval metrics, and release gates | V5-updated baseline (`53` S1 + `67` V2–V5 + `7` UI tests passing) |
| V0.5 | [`visual_retrieval/04_IMPLEMENTATION_ROADMAP.md`](visual_retrieval/04_IMPLEMENTATION_ROADMAP.md) | Ordered `V0`–`V7` application milestones, exit criteria, and stop conditions | V5-updated baseline (`V6` next, not started) |
| V0.6 | [`visual_retrieval/05_GOVERNANCE_SECURITY_AND_LICENSING.md`](visual_retrieval/05_GOVERNANCE_SECURITY_AND_LICENSING.md) | Claim boundaries, dataset/model licensing, local protection, threat model, and public-release checklist | V4-updated baseline |
| V0.7 | [`visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md`](visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md) | Application-track `VR-ADR-001`–`VR-ADR-026`, V1–V5 resolution status, V6 open items, and gated decisions | V5-updated baseline (does not edit or supersede `OD-01`–`OD-31`) |
| V1.1 | [`visual_retrieval/V1_BASELINE_AUDIT.md`](visual_retrieval/V1_BASELINE_AUDIT.md) | V1 preflight, S1 reuse matrix, DINOv2 & S3 checksums, machine baseline, and architecture decisions | **V1 audit complete** |
| V2.1 | [`visual_retrieval/V2_IMPLEMENTATION_REPORT.md`](visual_retrieval/V2_IMPLEMENTATION_REPORT.md) | Isolated `.runtime/visual-review-venv`, config/DB/storage/validation/API summary, and test results | **V2 complete** |
| V3.1 | [`visual_retrieval/V3_IMPLEMENTATION_REPORT.md`](visual_retrieval/V3_IMPLEMENTATION_REPORT.md) | Fingerprints, offline DINOv2 worker smoke test, blocked Top-K, `rrf_k60_v1`, immutable indexes, and retrieval API | **V3 complete** |
| V4.1 | [`visual_retrieval/V4_IMPLEMENTATION_REPORT.md`](visual_retrieval/V4_IMPLEMENTATION_REPORT.md) | `VR-ADR-018`, `0003_pairwise_reviews.sql`, supersession/idempotency APIs, JSONL export, and React/TS/Vite frontend | **V4 complete** |
| V5.1 | [`visual_retrieval/V5_IMPLEMENTATION_REPORT.md`](visual_retrieval/V5_IMPLEMENTATION_REPORT.md) | P1 CLI fix, deterministic synthetic benchmark (`synthetic_retrieval_bench_v1`), regression hardening, SBOM/license audit | **V5 complete** (local commit; not pushed) |
| V5.2 | [`visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md) | Target A/B/C dataset suitability matrix and leakage safeguards | **V5 decision record** |
| V5.3 | [`visual_retrieval/V5_1_CORRECTNESS_REPORT.md`](visual_retrieval/V5_1_CORRECTNESS_REPORT.md) | Conventional `MRR@10`, recall/coverage/distance stats (`v5_1_benchmark_results.json`), and >200-review targeted pair lookup | **V5.1 complete** (local commit; not pushed) |

## Status vocabulary

- **DRAFT / CANDIDATE:** genuinely unapproved future proposals, amendments, or draft material awaiting acceptance review or a future staged tag (does **not** describe the already-published `protocol-v0.9-pre-data` baseline).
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
7. `visual_retrieval/` governs **only** the separate *AdaptiveVision Visual Retrieval & Review* application track (`V0` proposed baseline). It does not override, amend, or reopen the completed Option B research closeout (`P8.2`–`P8.6`, `OD-30`/`OD-31`), the paused PatchCore protocol (`S0`–`S14`), `OD-01`–`OD-31`, or the signed tag `protocol-v0.9-pre-data`.

When two canonical documents conflict, stop the affected task, show the exact conflict, and seek owner direction. Do not choose whichever document is newer without checking approval status.
