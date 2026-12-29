# AdaptiveVision

**Active research title (`OD-31`, 29 December 2026; supersedes `OD-30` working wording while preserving `OD-30` as historical `P8.2` record):** *Evaluating Visual Retrieval and Cross-Domain Pair Verification Under Domain and Construct-Operational Shift*

*(Original PatchCore subtitle preserved as paused baseline: Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation)*

> **Project status (29 December 2026 — Option B Research Closeout `P8.6` / `OD-31`):** All Option B quantitative, audit, manuscript, and construct-remediation phases are closed (`P8.2`: Complete; `P8.3` `A1`–`A6`: Complete [`A1_audit`: `PASS`; `A2_audit`–`A5_audit`: `PASS WITH CAVEATS`]; `P8.4`: `PASS WITH CAVEATS`; `P8.5`: Manuscript and `12` polished figures complete; `P8.5.1`: `PASS WITH CAVEATS` [`ERR-P85-01`, `ERR-P85-02`, and `DISC-01`–`DISC-05` tracked/reconciled]; `P8.6`: **Final closeout**). Because qualified PCB/industrial domain experts were unavailable, **physical-instance identity evaluation on VisA was NOT completed**, and **AdaptiveVision does NOT currently have a validated automatic identity-deduplication system** (implementation is a separate future project track). Original **`S4`–`S14`** remain **PAUSED** (optional future expert-assisted work). Signed tag **`protocol-v0.9-pre-data`** (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local ED25519 SSH verified, GitHub API `unknown_key`) and protocols **`OD-26`**, **`OD-29`**, and **`OD-30`** remain preserved. **Separately gated:** closeout release tag, dataset/weight downloads, software implementation, public release/announcement, repository visibility changes (`OD-22`, currently observed `PUBLIC`), and destructive deletion.

## Start here

0. [`docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`](docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md) — **Option B (`OD-30` historical `P8.2` record + `OD-31` `P8.6` construct/literature addendum):** revised title, `RQ1`–`RQ3`, scientific distinctions, excluded claims, predeclared `P8.3` plan, and finalized `P8.2`–`P8.6` closeout status.
1. [`docs/00_DOCUMENT_MAP.md`](docs/00_DOCUMENT_MAP.md) — how the documentation is organized and which document governs each topic.
2. [`docs/01_PROJECT_CHARTER.md`](docs/01_PROJECT_CHARTER.md) — project goals, scope, constraints, and standing authorization.
3. [`docs/research/01_RESEARCH_PROTOCOL_DRAFT.md`](docs/research/01_RESEARCH_PROTOCOL_DRAFT.md) — research question, hypotheses, experimental design, and staged protocol states.
4. [`docs/architecture/02_ALGORITHM_SPECIFICATION.md`](docs/architecture/02_ALGORITHM_SPECIFICATION.md) — single canonical source of truth for algorithm mechanics, `OD-01`–`OD-05`, `OD-23`–`OD-25`, and `OD-27`.
5. [`docs/governance/01_DECISION_REGISTER.md`](docs/governance/01_DECISION_REGISTER.md) — owner decisions (`OD-01`–`OD-31`, incl. `OD-26`, `OD-29`, historical `OD-30`, and `OD-31` construct/literature addendum).
6. [`docs/implementation/01_IMPLEMENTATION_ROADMAP.md`](docs/implementation/01_IMPLEMENTATION_ROADMAP.md) — finalized `P8.2`–`P8.6` research closeout, paused `S0`–`S14` baseline, and separate future implementation track.
7. [`docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md`](docs/implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md) — operating rules for Antigravity.
8. [`docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md`](docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md) — completed historical publication prompt (do not run again; retained for audit history, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`).

## Separate application track — Visual Retrieval & Review (`V0`–`V7` complete locally; remote deployment gated)

`V0` (`7a1a646`), `V1` (`72382e0`), `V2` (`c45a113`), `V3` (`035a486`), `V4` (`58fb928`), `V5` (`0f9a17b`), `V5.1` (`dbf4774`), `V6` (`2dee14d`), and `V7` (loopback `Host`/`Origin`/CSP security hardening, circular-import & `runpy` warning fixes, and real Chromium Playwright E2E; `53` S1 + `76` V2–V7 + `9` Vitest/RTL + `1` full-stack Playwright E2E passing) are complete locally on the active **separate application track**, not the resumed PatchCore `S4`–`S14` experiment. Option B research (`P8.2`–`P8.6`, `OD-30`/`OD-31`) remains complete and closed, VisA physical-instance identity evaluation was **not** completed, and no validated automatic identity-deduplication system exists.

- [`docs/visual_retrieval/V7_SECURITY_AND_RELEASE_READINESS.md`](docs/visual_retrieval/V7_SECURITY_AND_RELEASE_READINESS.md) — V7 security audit (`P0`–`P3`), loopback `Host`/`Origin`/CSP hardening, Playwright real-browser E2E results, Python/JS audit status, and deployment blockers.
- [`docs/visual_retrieval/V6_DEMO_AND_SETUP_GUIDE.md`](docs/visual_retrieval/V6_DEMO_AND_SETUP_GUIDE.md) — fresh-checkout setup, ephemeral synthetic demo launcher (`demo.cli`), startup diagnostics, API overview, and portfolio-ready summary.
- [`docs/visual_retrieval/V5_1_CORRECTNESS_REPORT.md`](docs/visual_retrieval/V5_1_CORRECTNESS_REPORT.md) — conventional `MRR@10`, recall/coverage/distance stats (`synthetic_retrieval_bench_v1_1`), and >200-review targeted pair lookup.
- [`docs/visual_retrieval/V5_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V5_IMPLEMENTATION_REPORT.md) — V5 audit findings (P1 CLI fix), `synthetic_retrieval_bench_v1` results, hardened regression coverage, and SBOM/license findings.
- [`docs/visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](docs/visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md) — Target A/B/C dataset suitability matrix and leakage safeguards.
- [`docs/visual_retrieval/V4_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V4_IMPLEMENTATION_REPORT.md) — V4 `VR-ADR-018` ontology, `0003_pairwise_reviews.sql`, supersession/idempotency APIs, sanitized JSONL export, `apps/visual_review_web/` workstation UI, and test/build verification.
- [`docs/visual_retrieval/V3_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V3_IMPLEMENTATION_REPORT.md) — V3 fingerprints, offline CPU DINOv2-small worker smoke test, bit-identical blocked Top-K, `rrf_k60_v1` hybrid union, immutable `0002_index_generations.sql`, CLI builder, and `/api/v1` retrieval routes.
- [`docs/visual_retrieval/V2_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V2_IMPLEMENTATION_REPORT.md) — V2 backend foundation, `.runtime/visual-review-venv`, SQLite schema, validation, immutable copy-only storage, and ingestion API.
- [`docs/visual_retrieval/V1_BASELINE_AUDIT.md`](docs/visual_retrieval/V1_BASELINE_AUDIT.md) — V1 S1 reuse matrix, DINOv2-small & S3 checksum audit, fresh Mac measurements, and resolved architecture baseline.
- [`docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md`](docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md) — ordered `V0`–`V7` milestones, exit criteria, and stop conditions (remote deployment / public release remains separately gated).
- [`docs/visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md`](docs/visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md) — product-track `VR-ADR-001`–`VR-ADR-029` and open gates (does not alter `OD-01`–`OD-31`).

> **Authorization note:** `V7` covers local-only security hardening, Playwright browser E2E, and release-readiness documentation (no remote hosting, auth rollout, VisA/TWIN ingestion, persistent demo DB, unauthorized downloads, release tags, visibility changes under `OD-22`, pushes, or public announcement). Remote deployment / public release has **not** started.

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
| Repository history | `38bd567` → `S0` (`bee219ee...`) → `S1` (`b627eb1...`) → `S2` (`f890374...`) → `S3` pins (`1301e17...`, `5c8a3bc...`) → `P8.2` (`6dcdcf7...`, `OD-30`) → `P8.6` (`OD-31` closeout) |
| S0 status & tag | **Accepted, signed-tagged & unchanged** (`protocol-v0.9-pre-data`, object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`). Local ED25519 SSH signature verified; GitHub API reports `unknown_key` (not a Verified badge) |
| Option B track (`OD-30` / `OD-31`) | **`P8.2` Complete; `P8.3` (`A1`–`A6`) Complete; `P8.4` `PASS WITH CAVEATS`; `P8.5` Complete; `P8.5.1` `PASS WITH CAVEATS`; `P8.6` Closeout Complete on commit.** VisA physical-instance identity evaluation **NOT completed**; zero validated automatic deduplication system exists. **Original `S4`–`S14` PAUSED** |
| Preserved protocols | `OD-26` (procedure-locked; checkpoint pinned), `OD-29` (identity-grid residual), `OD-30` (historical `P8.2` record), and `adjudication_v3_identity_residual` (`0/1,602` reviewed) preserved unmodified |
| TWIN construct & licensing (`SRC-29`, `OD-31`) | **CVPR 2026 Highlight, pp. 17303–17315** (no confirmed DOI; local `arXiv:2512.23592v2`). Neither *"SKU-only"* nor independently verified serial-level unit identity (see `OD-31`). Licensing: HF dataset `MIT` metadata only (**no standalone `LICENSE` file**); GitHub code `license: None` (**no `LICENSE`**); checkpoints separate (`CC-BY-NC-4.0` noted on checkpoint card) |
| Operational governance | `OD-22` (GitHub visibility mismatch: remote observed `PUBLIC` vs provisional private stance; **unchanged**, owner choice). Closeout release tag separately gated |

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
