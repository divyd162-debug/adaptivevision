# AdaptiveVision

**Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation**

> **Project status (28 December 2026 — S0 signed-tagged; S1 accepted; S2 completed; S3 not started):** Initial publication commit `38bd567df03803084d0e92fcf3944e05a86ce8f8` was followed by reconciliations at `7631ed7`, `10389a9`, planning-review baseline `60daf9f30143ec443f304cf9eef4712384fe45d9`, accepted S0 commits `98b9e7c`, `bc164ae`, and `bee219ee021d26dfe0fa1236ebe1795b91919a16`, and accepted S1 commits `bc4ac6f1863dfb1307433964bf502ae7974a5467`, `e9987cd894bd34cd4ef67a3bfde97c8ae053bc90`, and `a190f81229878b6a893a21c88d4278b0a2be37af` (status sync `b627eb1fca58e7e20d56481bba5027e12ff37669`). S0 remains accepted with signed annotated tag **`protocol-v0.9-pre-data`** (object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`); local SSH signature verification succeeded, while GitHub's API currently reports `unknown_key` (**not** a GitHub Verified badge). The protocol remains pre-data and is **not** fully frozen. **S2 (dataset rights, official VisA source/CC BY 4.0 verification, external `DATA_ROOT` plan, and `OD-20` exclusion of optional MVTec AD) is complete.** **No datasets or model weights have been downloaded, and S3 has not started.** Standing owner authorization (28 December 2026) covers planned software implementation phases subject to each phase's dependencies, acceptance criteria, and stop conditions; dataset/model-weight downloads, pilot/confirmatory experiment execution, public release, repository visibility changes, global/system edits, and destructive deletion remain separately gated.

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
| Repository history | `38bd567` → `7631ed7` → `10389a9` → `60daf9f` → S0 (`98b9e7c`, `bc164ae`, `bee219ee021d26dfe0fa1236ebe1795b91919a16`) → S1 (`bc4ac6f`, `e9987cd`, `a190f81`, `b627eb1fca58e7e20d56481bba5027e12ff37669`) → S2 |
| S0 status & tag | **Accepted and signed-tagged** (`protocol-v0.9-pre-data`, object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`). Local SSH signature verification passed; GitHub API reports `unknown_key` (not a Verified badge) |
| Current implementation stage | **S1 accepted; S2 completed** (rights, source verification, external `DATA_ROOT` plan, `OD-20` excluded). **Zero datasets or model weights downloaded; S3 has not started** |
| Standing software implementation authorization | **Owner-authorized 28 December 2026** for planned software implementation phases (phase gates/dependencies/stop conditions still apply; separate gates remain for downloads, experiment runs, public release, visibility changes, global/system edits, and destructive deletion) |
| Scientific protocol freeze | **Not frozen** — pre-data tag `protocol-v0.9-pre-data` published; full confirmatory freeze is `protocol-v1.0-confirmatory-frozen` after S11 |
| Closed / owner-approved reasoning decisions | `OD-01`, `OD-02`, `OD-03` (fail-closed), `OD-04`, `OD-05`, `OD-06`, `OD-07`, `OD-10`, `OD-12`, `OD-16`, `OD-18` (with `OD-26` procedure), `OD-20` (MVTec AD excluded, S2), `OD-21`, `OD-23`, `OD-24` (append-only `M_dyn`), `OD-25` (cross-run `entry_id`), `OD-27` (Frozen-A common-queue), `OD-28` (`B_boot=2,000` paired stratified cluster bootstrap), support-patch disposal, canonical 11-step matching |
| Procedure-locked awaiting S3/S4 evidence | `OD-08` (Option P-1 counts-only pilot selection), `OD-11` (mask resize), `OD-19` (preprocessing exceptions), `OD-26` (exact B-dup checkpoint, calibrated similarity bands, manual adjudication records) |
| Pending pre-S9 owner gate (`v0.98-gates-locked`) | `OD-09` (G1–G3 numerical floors `theta_rel`, `K_min`, `U_min`, G2 cutoffs, block aggregation) and `OD-17` (`delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, optional `Delta_alt`, and 5 H4 inference choices) — strictly zero Eval outcomes visible |
| Pending measured S9 workload + `T_budget` | `OD-13` (`Fit-40` scope), `OD-14` (`S=5` vs `10`), `OD-15` (`T_budget`) |
| Operational governance | `OD-22` (GitHub visibility mismatch recorded: remote is currently `PUBLIC` vs provisional private stance; owner decision) |
| Local hardware validation | S1 baseline measured (`src/adaptivevision/provenance/env_baseline.json`); MPS parity (`S6`) and workload benchmarks (`S9`) not yet performed |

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
