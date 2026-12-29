# AdaptiveVision

**Active working title (Option B pivot, `OD-30`, 29 December 2026):** *Evaluating Visual Retrieval and Cross-Domain Pair Verification Under Domain and Label-Semantic Shift*

*(Original PatchCore subtitle preserved as paused baseline: Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation)*

> **Project status (29 December 2026 — Option B Pivot Active, Phase `P8.2`):** Because qualified PCB/industrial domain experts are unavailable for manual duplicate adjudication, the owner selected **Option B (`OD-30`)**, removing PCB human adjudication from the active roadmap and pausing original **`S4`–`S14`** (no clustering, `N_eff`/`A_eff`, or `S4`). **`S0`–`S3`** remain preserved as completed historical work (with signed tag **`protocol-v0.9-pre-data`** unchanged: object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verified, GitHub API reports `unknown_key`, **not** a Verified badge; `S3` manual adjudication unexecuted). The external **TWIN supervised verifier pilot** is completed (transfer rejected). The **active research track is `P8.2`–`P8.6`**, governed by [`docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`](docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md). Expert-assisted continuation (`S4`–`S14`) remains optional future work. **Separately gated:** dataset/weight downloads, experiment execution, public release, repository visibility changes (`OD-22`), global/system edits, and destructive deletion.

## Start here

0. [`docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`](docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md) — **active Option B (`OD-30`) scope, `RQ1`–`RQ3`, excluded claims, predeclared `P8.3` analysis plan, and `P8.2`–`P8.6` roadmap.**
1. [`docs/00_DOCUMENT_MAP.md`](docs/00_DOCUMENT_MAP.md) — how the documentation is organized and which document governs each topic.
2. [`docs/01_PROJECT_CHARTER.md`](docs/01_PROJECT_CHARTER.md) — project goals, scope, constraints, and standing authorization.
3. [`docs/research/01_RESEARCH_PROTOCOL_DRAFT.md`](docs/research/01_RESEARCH_PROTOCOL_DRAFT.md) — research question, hypotheses, experimental design, and staged protocol states.
4. [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](docs/architecture/02_ALGORITHM_SPECIFICATION.md) — single canonical source of truth for algorithm mechanics, `OD-01`–`OD-05`, `OD-23`–`OD-25`, and `OD-27`.
5. [`docs/governance/01_DECISION_REGISTER.md`](docs/governance/01_DECISION_REGISTER.md) — owner decisions (`OD-01`–`OD-30`, incl. `OD-26`, `OD-29`, and Option B `OD-30`).
6. [`docs/implementation/01_IMPLEMENTATION_ROADMAP.md`](docs/implementation/01_IMPLEMENTATION_ROADMAP.md) — active `P8.2`–`P8.6` track and paused `S0`–`S14` dependency roadmap.
7. [`docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) — operating rules for Antigravity.
8. [`docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) — completed historical publication prompt (do not run again; retained for audit history, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`).

## Core research idea

A frozen PatchCore detector stores feature vectors from normal training images. When a new image triggers an alarm, a simulated human reviewer may label it normal or defective. If a defective image is incorrectly labelled normal and its novel patches are admitted to the normal memory, future similar defects may receive lower anomaly scores. AdaptiveVision tests that risk under an observable FIFO alarm queue (`B=30`, immediate sequential review per `OD-23`) and compares four memory policies:

- **A — Frozen:** never update memory (`M_dyn` remains empty).
- **B — Ungated immediate correction:** immediately append the selected `top30` M0-ranked patches on reviewer-normal alarms (`OD-24` append-only).
- **C — Novelty-gated immediate correction:** immediately append only `gated_top30` patches passing `d2(p, M0) > tau_patch` on reviewer-normal alarms (`OD-24` append-only).
- **D — Novelty-gated quarantine:** hold `gated_top30` candidates and promote the original FP32 vector only after corroboration across distinct deduplication-defined source clusters within `TTL=15` subsequent reviewed alarms (`m=2` primary, `m=1` sensitivity; a stricter corroboration requirement, not statistical independence or a guarantee against false promotion).

The intended main dataset is VisA, with candidate confirmatory categories `pcb4`, `pcb1`, `pcb2`, `capsules`, and `candle`. These cover complex-structure PCB (3) and multiple-instance (2) products and provide **zero single-instance category coverage**; generalization claims must be scoped accordingly. Two pilot categories are selected separately from the remaining six non-confirmatory VisA categories using the predeclared counts-only Option P-1 diversity procedure (`OD-08`) at `S4`.

## Current governance status (29 December 2026)

| Item | Status |
|---|---|
| Repository history | `38bd567` → `S0` (`bee219ee...`) → `S1` (`b627eb1...`) → `S2` (`f890374...`) → `S3` pins (`1301e17...`, `5c8a3bc...`) → `P8.2` (`OD-30`) |
| S0 status & tag | **Accepted, signed-tagged & unchanged** (`protocol-v0.9-pre-data`, object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`). Local SSH signature verification passed; GitHub API reports `unknown_key` (not a Verified badge) |
| Active research track (`OD-30`) | **Option B (`P8.2`–`P8.6`) active; `P8.3` not started.** Completed: `S0`–`S3` historical work (`S3` manual adjudication unexecuted), external TWIN pilot (transfer rejected), `P8.1` reassessment. **Original `S4`–`S14` PAUSED** (optional future work if qualified PCB experts become available) |
| Preserved protocols | `OD-26` (procedure-locked; checkpoint pinned), `OD-29` (identity-grid residual), and `adjudication_v3_identity_residual` (`0/1,602` reviewed) preserved unmodified |
| TWIN licensing note (`SRC-29`) | `MIT` declared in HF API metadata and `README.md` YAML frontmatter; **no standalone `LICENSE` file** present — preserved pending primary-source verification |
| Operational governance | `OD-22` (GitHub visibility mismatch recorded: remote is currently `PUBLIC` vs provisional private stance; **unchanged**, owner choice) |

## Scope boundary

`S1` established the project-local Python environment (no FAISS, no PyTorch yet), dependency lockfiles, sanitized Mac baseline, `.gitignore` hardening, `config/`/`provenance/` skeletons, and atomic cache helper. `S2` documents official VisA sources, CC BY 4.0 obligations, the external `DATA_ROOT` storage contract, and `OD-20` (MVTec AD excluded); it stops strictly before any dataset/model-weight download and before `S3`. Raw datasets, extracted images, masks, feature caches, model weights, temporary Pixel AP files, logs, experiment outputs, credentials, and personal files must never enter Git.

## Primary references

- [VisA dataset registry](https://registry.opendata.aws/visa/), [Spot-Diff repository (`amazon-science/spot-diff`)](https://github.com/amazon-science/spot-diff), and [CC BY 4.0 licence](https://creativecommons.org/licenses/by/4.0/)
- [Official PatchCore implementation](https://github.com/amazon-science/patchcore-inspection) and [PatchCore paper (arXiv:2106.08265v2)](https://arxiv.org/abs/2106.08265)
- [Abbas, Abbas & Adhikari (2026), arXiv:2608.17775v1](https://arxiv.org/abs/2608.17775)
- [Chae, Wang & Qin (2026), CLEANCON, arXiv:2608.23295v1](https://arxiv.org/abs/2608.23295)
- [Chae, Wang & Qin (2026), BoundarySupport, arXiv:2608.23299v2](https://arxiv.org/abs/2608.23299)
- [PyTorch 2.16 release announcement](https://pytorch.org/blog/pytorch-2-16-release-blog/)

See [`docs/governance/04_SOURCE_REGISTER.md`](docs/governance/04_SOURCE_REGISTER.md) for versioned bibliographic records and honest source-verification status notes, and [`docs/appendix/GLOSSARY.md`](docs/appendix/GLOSSARY.md) for terminology.
