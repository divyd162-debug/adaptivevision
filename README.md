# AdaptiveVision

**Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation**

> **Project status (28 December 2026 — S0 Pre-Data Protocol and Specification Closure):** Initial publication commit `38bd567df03803084d0e92fcf3944e05a86ce8f8` was followed by reconciliations at `7631ed7`, `10389a9`, and planning-review baseline `60daf9f30143ec443f304cf9eef4712384fe45d9`. S0 reconciles the authoritative documentation as the **`protocol-v0.9-pre-data` candidate** (tag pending independent S0 acceptance review; **protocol is not yet frozen**). **Standing owner authorization (28 December 2026):** S0 and all future planned project software implementation phases are authorized without recurring per-phase authorization requests, subject to each phase's dependencies, acceptance criteria, and stop conditions. Dataset downloads, model-weight downloads, pilot/confirmatory experiment execution, public release, repository visibility changes, global/system-level modifications, and destructive deletion remain separately gated.

AdaptiveVision is a reproducible research system for studying whether defect-to-normal reviewer mislabelling can poison the normal-feature memory of a frozen PatchCore industrial anomaly detector under an observable alarm-driven FIFO review process, and whether a deterministic patch-level quarantine mechanism requiring corroboration across distinct deduplication-defined source clusters changes the trade-off between harmful memory admission and legitimate adaptation.

## Start here

1. [`docs/00_DOCUMENT_MAP.md`](docs/00_DOCUMENT_MAP.md) — how the documentation is organized and which document governs each topic.
2. [`docs/01_PROJECT_CHARTER.md`](docs/01_PROJECT_CHARTER.md) — project goals, scope, constraints, and standing authorization.
3. [`docs/research/01_RESEARCH_PROTOCOL_DRAFT.md`](docs/research/01_RESEARCH_PROTOCOL_DRAFT.md) — research question, hypotheses, experimental design, and staged protocol states.
4. [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](docs/architecture/02_ALGORITHM_SPECIFICATION.md) — single canonical source of truth for algorithm mechanics, `OD-01`–`OD-05`, `OD-23`–`OD-25`, and `OD-27`.
5. [`docs/governance/01_DECISION_REGISTER.md`](docs/governance/01_DECISION_REGISTER.md) — closed, procedure-locked, and remaining unresolved owner decisions (`OD-01`–`OD-28`).
6. [`docs/implementation/01_IMPLEMENTATION_ROADMAP.md`](docs/implementation/01_IMPLEMENTATION_ROADMAP.md) — acyclic `S0`–`S14` dependency roadmap.
7. [`docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) — operating rules for Antigravity.
8. [`docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) — completed historical publication prompt (do not run again; retained for audit history, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`).

## Core research idea

A frozen PatchCore detector stores feature vectors from normal training images. When a new image triggers an alarm, a simulated human reviewer may label it normal or defective. If a defective image is incorrectly labelled normal and its novel patches are admitted to the normal memory, future similar defects may receive lower anomaly scores. AdaptiveVision tests that risk under an observable FIFO alarm queue (`B=30`, immediate sequential review per `OD-23`) and compares four memory policies:

- **A — Frozen:** never update memory (`M_dyn` remains empty).
- **B — Ungated immediate correction:** immediately append the selected `top30` M0-ranked patches on reviewer-normal alarms (`OD-24` append-only).
- **C — Novelty-gated immediate correction:** immediately append only `gated_top30` patches passing `d2(p, M0) > tau_patch` on reviewer-normal alarms (`OD-24` append-only).
- **D — Novelty-gated quarantine:** hold `gated_top30` candidates and promote the original FP32 vector only after corroboration across distinct deduplication-defined source clusters within `TTL=15` subsequent reviewed alarms (`m=2` primary, `m=1` sensitivity; a stricter corroboration requirement, not statistical independence or a guarantee against false promotion).

The intended main dataset is VisA, with candidate confirmatory categories `pcb4`, `pcb1`, `pcb2`, `capsules`, and `candle`. These cover complex-structure PCB (3) and multiple-instance (2) products and provide **zero single-instance category coverage**; generalization claims must be scoped accordingly. Two pilot categories are selected separately from the remaining six non-confirmatory VisA categories using the predeclared counts-only Option P-1 diversity procedure (`OD-08`) at `S4`.

## Current governance status (28 December 2026)

| Item | Status |
|---|---|
| Repository history | Initial publication `38bd567` → reconciliations `7631ed7`, `10389a9` → planning-review baseline `60daf9f30143ec443f304cf9eef4712384fe45d9` |
| S0 phase boundary | Documentation and pre-data specification closure complete pending independent S0 audit (do not begin S1, downloads, or experiments inside S0) |
| Standing software implementation authorization | **Owner-authorized 28 December 2026** for S0 and all future planned software implementation phases (phase gates/dependencies/stop conditions still apply; separate gates remain for downloads, experiment runs, public release, visibility changes, global/system edits, and destructive deletion) |
| Scientific protocol freeze | **Not frozen** — S0 produces `protocol-v0.9-pre-data` candidate (tag withheld until independent S0 acceptance review passes); full confirmatory freeze is `protocol-v1.0-confirmatory-frozen` after S11 |
| Closed / owner-approved reasoning decisions | `OD-01`, `OD-02`, `OD-03` (fail-closed), `OD-04`, `OD-05`, `OD-06`, `OD-07`, `OD-10`, `OD-12`, `OD-16`, `OD-18` (with `OD-26` procedure), `OD-21`, `OD-23`, `OD-24` (append-only `M_dyn`), `OD-25` (cross-run `entry_id`), `OD-27` (Frozen-A common-queue), `OD-28` (`B_boot=2,000` paired stratified cluster bootstrap), support-patch disposal, canonical 11-step matching |
| Procedure-locked awaiting S3/S4 evidence | `OD-08` (Option P-1 counts-only pilot selection), `OD-11` (mask resize), `OD-19` (preprocessing exceptions), `OD-26` (exact B-dup checkpoint, calibrated similarity bands, manual adjudication records) |
| Pending pre-S9 owner gate (`v0.98-gates-locked`) | `OD-09` (G1–G3 numerical floors `theta_rel`, `K_min`, `U_min`, G2 cutoffs, block aggregation) and `OD-17` (`delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, optional `Delta_alt`, and 5 H4 inference choices) — strictly zero Eval outcomes visible |
| Pending measured S9 workload + `T_budget` | `OD-13` (`Fit-40` scope), `OD-14` (`S=5` vs `10`), `OD-15` (`T_budget`) |
| Optional / operational governance | `OD-20` (optional MVTec AD parity check — provisional), `OD-22` (GitHub visibility mismatch recorded: remote is currently `PUBLIC` vs provisional private stance; owner decision) |
| Local hardware validation | Not performed (belongs to S1/S6/S9) |

## Scope boundary

This repository currently contains documentation only. S0 stops at documentation and specification closure; no source code, package installation, `.gitignore` edits (S1), dataset acquisition, model-weight downloads, feature extraction, or experiments occur in S0. Raw datasets, extracted images, masks, feature caches, model weights, temporary Pixel AP files, experiment outputs, credentials, and personal files must never enter Git.

## Primary references

- [VisA dataset registry](https://registry.opendata.aws/visa/) and [Spot-Diff repository](https://github.com/amazon-research/spot-diff)
- [Official PatchCore implementation](https://github.com/amazon-science/patchcore-inspection) and [PatchCore paper (arXiv:2106.08265v2)](https://arxiv.org/abs/2106.08265)
- [Abbas, Abbas & Adhikari (2026), arXiv:2608.17775v1](https://arxiv.org/abs/2608.17775)
- [Chae, Wang & Qin (2026), CLEANCON, arXiv:2608.23295v1](https://arxiv.org/abs/2608.23295)
- [Chae, Wang & Qin (2026), BoundarySupport, arXiv:2608.23299v2](https://arxiv.org/abs/2608.23299)
- [PyTorch 2.16 release announcement](https://pytorch.org/blog/pytorch-2-16-release-blog/)

See [`docs/governance/04_SOURCE_REGISTER.md`](docs/governance/04_SOURCE_REGISTER.md) for versioned bibliographic records and honest source-verification status notes, and [`docs/appendix/GLOSSARY.md`](docs/appendix/GLOSSARY.md) for terminology.
