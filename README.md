# AdaptiveVision

**Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation**

> **Project status (28 December 2026): initial documentation publication is complete (`https://github.com/divyd162-debug/adaptivevision`, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`). Current work is documentation review and research-protocol consolidation. Research planning and engineering documentation remain in draft; the protocol is not frozen and no implementation is authorized.**

AdaptiveVision is a reproducible research system for studying whether incorrect human review feedback can poison the normal-feature memory of a frozen PatchCore industrial anomaly detector, and whether a deterministic patch-level quarantine mechanism can reduce that harm without preventing useful adaptation.

## Start here

1. [`docs/00_DOCUMENT_MAP.md`](docs/00_DOCUMENT_MAP.md) — how the documentation is organized and which document governs each topic.
2. [`docs/01_PROJECT_CHARTER.md`](docs/01_PROJECT_CHARTER.md) — project goals, scope and success conditions.
3. [`docs/research/01_RESEARCH_PROTOCOL_DRAFT.md`](docs/research/01_RESEARCH_PROTOCOL_DRAFT.md) — current research question, hypotheses and experimental design.
4. [`docs/governance/01_DECISION_REGISTER.md`](docs/governance/01_DECISION_REGISTER.md) — decisions still requiring owner approval.
5. [`docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) — operating rules for Antigravity.
6. [`docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) — completed historical publication prompt (do not run again; retained for audit history, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`).

## Core research idea

A frozen PatchCore detector stores feature vectors from normal training images. When a new image triggers an alarm, a human reviewer may label it normal or defective. If a defective image is incorrectly labelled normal and its novel patches are admitted to the normal memory, future similar defects may receive lower anomaly scores. AdaptiveVision tests that risk under an observable FIFO alarm queue and compares four memory policies:

- **A — Frozen:** never update memory.
- **B — Ungated immediate correction:** immediately admit the selected top novel patches from correctly or incorrectly normal-labelled reviews.
- **C — Novelty-gated immediate correction:** immediately admit only selected patches passing a calibration-derived novelty gate.
- **D — Novelty-gated quarantine:** hold gated candidates and promote the original candidate only after independent source-cluster corroboration within a fixed review-step TTL.

The intended main dataset is VisA, with candidate confirmatory categories `pcb4`, `pcb1`, `pcb2`, `capsules`, and `candle`. Pilot categories must be selected separately from the remaining VisA categories before pilot outcomes are inspected.

## Current governance status

| Item | Status |
|---|---|
| Initial GitHub documentation publication | Completed (`https://github.com/divyd162-debug/adaptivevision`, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`) |
| Current Antigravity task boundary | Documentation review and research-protocol consolidation only |
| Research direction | Agreed in principle |
| PatchCore baseline design | Specified provisionally |
| Four experimental arms | Agreed in principle |
| M0.4.1 correction addendum | Draft; independently audited in part |
| Dataset allocation | Not frozen; anomaly-shortfall rule needs owner approval |
| Epsilon estimator and target | Owner decision required |
| Quarantine quorum | Owner decision required |
| Pilot categories and gates | Owner decision required |
| Final statistical decision rule | Requires final reconciliation |
| Local hardware validation | Not performed |
| Protocol freeze | Not granted |
| Implementation authorization | Not granted |

## Scope boundary

This repository currently contains documentation only. Initial publication to GitHub is complete (`38bd567df03803084d0e92fcf3944e05a86ce8f8`). Several algorithm, data-allocation, pilot and statistical decisions remain open in `docs/governance/01_DECISION_REGISTER.md`; the draft protocol is not a frozen implementation contract. The repository must not contain VisA/MVTec datasets, extracted images, feature caches, model weights, experiment outputs, credentials or personal files. The current task boundary is documentation review and research-protocol consolidation only. Code implementation, environment setup, dataset acquisition and experiments start only after the owner explicitly authorizes them following protocol freeze and acceptance of the implementation plan.

## Primary references

- [VisA dataset registry](https://registry.opendata.aws/visa/)
- [Official PatchCore implementation](https://github.com/amazon-science/patchcore-inspection)
- [Abbas et al. (2026), Training-Free Human-in-the-Loop Anomaly Detection via Memory Bank Correction](https://arxiv.org/abs/2608.17775)
- [PyTorch 2.16 release announcement](https://pytorch.org/blog/pytorch-2-16-release-blog/)

See [`docs/governance/04_SOURCE_REGISTER.md`](docs/governance/04_SOURCE_REGISTER.md) for evidence notes and limitations, and [`docs/appendix/GLOSSARY.md`](docs/appendix/GLOSSARY.md) for terminology.
