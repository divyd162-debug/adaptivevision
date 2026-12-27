# Implementation Roadmap (Gated; Not Yet Authorized)

**Status:** Proposed milestone plan for Antigravity. This is not implementation authorization.

## M0 — Research protocol and documentation freeze

**Goal:** reconcile M0.4 and M0.4.1, resolve owner decisions, freeze the protocol and approve software architecture.

Deliverables: signed decision register; final research protocol; literature positioning; dataset allocation rules; algorithm contracts; evaluation/statistics rules; hardware validation plan; implementation acceptance checklist.

Exit gate: explicit owner approval and frozen commit/tag. No code implementation before this gate.

## M1 — Repository and environment foundation

**Goal:** create source tree, dependency locks, config validation, logging/provenance skeleton and conservative `.gitignore`.

Tests: clean install/reproduction, source hash and config schema tests. No dataset or model work yet.

## M2 — Dataset inventory and integrity audit

**Goal:** acquire authorized dataset locally, inventory, hashes, duplicate candidate retrieval, cluster grouping, mask/header audit and deterministic partition manifest.

Tests: cross-label exclusion, cluster disjointness, split arithmetic, Fit-20 subset Fit-40, no data in Git.

Exit gate: owner reviews Stage 5 integrity report and approves category eligibility and splits.

## M3 — Feature extraction and cache

**Goal:** implement pinned WideResNet50-2 layer2/layer3 extraction, PatchCore-compatible patch embedding, FP32 chunked cache and provenance.

Tests: CPU parity, optional MPS parity, cache integrity, deterministic output, storage/resource measurements.

## M4 — PatchCore baseline, coreset and calibration

**Goal:** construct Fit memory, 10% coreset, AN-1 squared-L2 scoring, image scores/maps, Cal-only thresholds and baseline metrics.

Tests: upstream parity, quantile ranks, scoring and map behaviour, calibration leakage checks. A limited MVTec AD parity exercise may be run separately if the data license and compute are approved.

## M5 — Stream, FIFO queue and reviewer simulator

**Goal:** deterministic stream order, observable alarm-only queue, fixed review budget and asymmetric reviewer error simulator.

Tests: no ground-truth queue selection, FIFO, review budget, deterministic potential error draws and complete telemetry.

## M6 — Adaptation arms A/B/C

**Goal:** frozen baseline and immediate ungated/gated memory update policies.

Tests: candidate top-30, strict gate, M0 immutable, dynamic append, duplicate diagnostics and correct reviewer-conditioned updates.

## M7 — Quarantine Arm D

**Goal:** implement epsilon matching, independent cluster votes, deterministic one-to-one assignment, promotion, expiry and telemetry.

Tests: all invariants in algorithm/test documents, boundary tests, capacity bounds and reproducibility.

## M8 — Pilot on separate categories

**Goal:** run pilot gates on two categories not used in the five-category confirmatory study.

Exit: G1–G3 evaluated under approved definitions; any protocol amendments signed before confirmatory data are touched. A failed pilot is not hidden or retroactively reclassified.

## M9 — Confirmatory experiment

**Goal:** run five-category main noise grid with approved seed count, fixed splits, arms, queues and checkpoints.

Rules: no parameter tuning on Eval; no category substitution after results; every run manifest and event log archived.

## M10 — Evaluation and research report

**Goal:** calculate image/pixel metrics, estimands, conditional cluster bootstrap, between-seed variation, diagnostics, plots and limitations.

Deliverables: raw structured results, analysis scripts, figures, tables, research narrative and reproducibility guide.

## M11 — Optional portfolio presentation

A UI/report viewer may be considered only after core results are complete. It must not alter experimental outputs or introduce an unnecessary production platform. React/FastAPI is deferred and not a core dependency.

## Stage gates

- Each stage has an explicit authorized scope.
- Antigravity must inspect Git baseline and diff before mutations.
- No force push, history rewrite or unrelated scope expansion.
- Stop on unexpected branch, remote, dirty tree, data mismatch or failing acceptance test.
- Commit and push approved milestones normally; the project owner/independent reviewer inspects actual GitHub contents before acceptance.
