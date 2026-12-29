# AdaptiveVision

**Application track:** *A human-in-the-loop visual retrieval and review system.* (`V0`–`V9` published on `main`; GitHub Actions CI passing on `ubuntu-24.04` for the model-free suite; local-only loopback app, not approved for remote/multi-user deployment.)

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

## Separate application track — AdaptiveVision Visual Retrieval & Review (`V0`–`V9` published; CI passing on model-free suite)

**AdaptiveVision Visual Retrieval & Review** is a **human-in-the-loop visual retrieval and review system** — **not** an automatic physical-product identity detector, **not** a production-hosted service, and **not** the resumed PatchCore `S4`–`S14` experiment. Option B research (`P8.2`–`P8.6`, `OD-30`/`OD-31`) remains complete and closed, VisA physical-instance identity evaluation was **not** completed, and no validated automatic identity-deduplication system exists.

```text
React 19 / TS 7.1 / Vite 8 SPA (apps/visual_review_web)
        │  single-origin loopback HTTP (Host / Origin / CSP / no-store diagnostics)
        ▼
FastAPI + Pydantic v2 API (.runtime/visual-review-venv, PYTHONPATH=src)
   ├── stdlib sqlite3 (0001–0003 migrations, FK=ON, WAL, BEGIN IMMEDIATE, append-only triggers)
   ├── Copy-only image store (0700/0600, O_NOFOLLOW SHA-256 reads, fail-closed Pillow limits)
   ├── Retrieval: raw SHA-256, canonical_rgb_v1, dhash/phash (S3-exact), FP64-acc Cosine, RRF-k60
   └── Offline subprocess ──► .runtime/bdup-venv (CPU DINOv2-small, local_files_only=True)
```

### Key Engineering Capabilities

- **Multi-channel visual candidate retrieval:** exact raw-byte `SHA-256`, canonical decoded-pixel `SHA-256` (`canonical_rgb_v1`), and S3-exact `dHash`/`pHash` kept as separate channels.
- **`DINOv2-small` image embeddings:** 384-D FP32 CLS descriptors computed in an isolated offline CPU subprocess (`local_files_only=True`, pinned `model.safetensors` SHA-256) with exact blocked cosine Top-K (`exact_blocked_cosine_fp64acc_v1`).
- **Deterministic hybrid ranking:** `rrf_k60_v1` display-only candidate ordering alongside independent per-channel ranks and scores — explicitly labeled *not identity confidence*.
- **Immutable indexing generations:** `0002_index_generations.sql` + `indexing.cli` write checksummed index files outside SQLite and promote active generations atomically.
- **Pairwise human review with supersession & audit history:** `VR-ADR-018` four-dimension ontology (`assessment_quality`, `physical_unit_relationship`, `product_model_relationship`, `visual_relationship`), `unknown` always valid, append-only `review_events` SQLite triggers, transactional supersession, idempotency, and authoritative SQL `is_current` status past `200` reviews.
- **Sanitized JSONL audit exports:** deterministic `review_audit_export_v1` exports with `content_sha256`, UUID download filename, and zero filesystem-path or `idempotency_key` leakage.
- **FastAPI + React/TypeScript architecture:** local-first single-origin loopback server (`127.0.0.1` / `::1`), strict Pydantic v2 configs, stdlib `sqlite3`, copy-only `0700`/`0600` storage, `Host`/`Origin`/CSP security headers, and React 19 + TypeScript 7.1 + Vite 8 UI.
- **Automated backend, frontend, and browser E2E testing:** hash-pinned Python lockfiles (`--require-hashes --no-deps`), `npm ci`, `.github/workflows/ci.yml` (full-SHA pinned actions, `ubuntu-24.04`, model-free CI run [`52609923491`](https://github.com/divyd162-debug/adaptivevision/actions/runs/52609923491) passing), and `./scripts/verify_local.sh` (`53` S1 + `75` CI / `1` local model-backed backend + `9` Vitest/RTL + `1` CI model-free / `1` local model-backed Playwright E2E).

### Quick Local Setup, Verification & Ephemeral Demo

```bash
# Deterministic local verification (default: CI-compatible, zero model weights)
./scripts/verify_local.sh
# Full verification including local offline DINOv2-small worker & E2E
./scripts/verify_local.sh --with-model-e2e
# Ephemeral 40-image synthetic demo (auto-cleaned on exit, loopback only)
PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.demo.cli \
  --serve --port 8765 \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"
```

### Synthetic Benchmark Snapshot

`synthetic_retrieval_bench_v1_1` (`40` generated images, `seed=20261229`, exact repeat digest `c538389d...`): Scope A (`28` same-digital-source pairs) `DINOv2` / `hybrid RRF` `Recall@10 = 0.929`, `MRR@10 = 1.000`, `Distractor@10 = 0.75` / `0.50`; Scope B (transformed only, `20` pairs) `exact`/`canonical` `Recall@10 = 0.000`, `DINOv2` `Recall@10 = 0.900`, `MRR@10 = 0.333`. `source_group_id` means *same generated digital source image*, **not** physical-unit identity.

### Security, Privacy & Known Limitations

- Loopback-only (`127.0.0.1` / `::1`), `Host` allowlist, mutating `Origin` check, defensive HTTP headers (`CSP`, `DENY`, `nosniff`, `no-referrer`, `CORP`, `COOP`), sanitized diagnostics (`no-store`), zero datasets/weights/DBs/screenshots in Git.
- **This is not an automatic physical-unit identity detector.**
- **Retrieval scores are not identity probabilities.**
- **Physical-unit ground-truth evaluation remains incomplete** (VisA physical-instance identity eval not completed; TWIN operational construct limits unchanged; Target C dataset not held).
- **Python vulnerability scanning has not been performed** (no `pip-audit`/`osv-scanner` installed locally; `npm audit` reported `0` vulnerabilities across `162` JS deps on `2026-12-30` and does not cover Python).
- **The historical V5 SBOM (`docs/visual_retrieval/v5_sbom_cyclonedx.json`) is not a current SBOM** (predates V7's `@playwright/test@1.66.1` addition).
- **The local application is not approved for multi-user remote deployment** (requires auth/RBAC/sessions, exact-origin CSRF tokens, TLS/reverse proxy, PostgreSQL concurrency & backups, containerized worker isolation, CSP tightening, Python CVE scan, and `OD-22` visibility review [`PUBLIC`, unchanged]).
- **Future work (gated, not started):** remote auth/TLS/PostgreSQL architecture, isolated Python vulnerability audit, SBOM refresh, ESLint/CSP polish, and construct-appropriate Target B/C dataset acquisition.

### Application-track documentation (`V0`–`V9` published; remote deployment gated)

- [`docs/visual_retrieval/V9_RELEASE_CANDIDATE_AUDIT.md`](docs/visual_retrieval/V9_RELEASE_CANDIDATE_AUDIT.md) — release-candidate audit, commit-range privacy/security/SBOM review, fresh-worktree reproduction, and `CONDITIONAL GO` portfolio decision.
- [`docs/visual_retrieval/V8_CI_AND_PORTFOLIO_READINESS.md`](docs/visual_retrieval/V8_CI_AND_PORTFOLIO_READINESS.md) — GitHub Actions CI jobs/triggers, test classification matrix, `verify_local.sh`, `npm audit` vs. Python scan gap, screenshot procedure, and carried-forward blockers.
- [`docs/visual_retrieval/V8_PORTFOLIO_DEMO_SCRIPT.md`](docs/visual_retrieval/V8_PORTFOLIO_DEMO_SCRIPT.md) — 5–7 minute interviewer-facing synthetic demo walkthrough.
- [`docs/visual_retrieval/V7_SECURITY_AND_RELEASE_READINESS.md`](docs/visual_retrieval/V7_SECURITY_AND_RELEASE_READINESS.md) — V7 security audit (`P0`–`P3`), loopback `Host`/`Origin`/CSP hardening, Playwright real-browser E2E results, and deployment blockers.
- [`docs/visual_retrieval/V6_DEMO_AND_SETUP_GUIDE.md`](docs/visual_retrieval/V6_DEMO_AND_SETUP_GUIDE.md) — fresh-checkout setup, ephemeral synthetic demo launcher (`demo.cli`), startup diagnostics, API overview, and portfolio-ready summary.
- [`docs/visual_retrieval/V5_1_CORRECTNESS_REPORT.md`](docs/visual_retrieval/V5_1_CORRECTNESS_REPORT.md) — conventional `MRR@10`, recall/coverage/distance stats (`synthetic_retrieval_bench_v1_1`), and >200-review targeted pair lookup.
- [`docs/visual_retrieval/V5_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V5_IMPLEMENTATION_REPORT.md) — V5 audit findings (P1 CLI fix), `synthetic_retrieval_bench_v1` results, hardened regression coverage, and SBOM/license findings.
- [`docs/visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](docs/visual_retrieval/V5_DATASET_SUITABILITY_AND_LEAKAGE.md) — Target A/B/C dataset suitability matrix and leakage safeguards.
- [`docs/visual_retrieval/V4_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V4_IMPLEMENTATION_REPORT.md) — V4 `VR-ADR-018` ontology, `0003_pairwise_reviews.sql`, supersession/idempotency APIs, sanitized JSONL export, `apps/visual_review_web/` workstation UI, and test/build verification.
- [`docs/visual_retrieval/V3_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V3_IMPLEMENTATION_REPORT.md) — V3 fingerprints, offline CPU DINOv2-small worker smoke test, bit-identical blocked Top-K, `rrf_k60_v1` hybrid union, immutable `0002_index_generations.sql`, CLI builder, and `/api/v1` retrieval routes.
- [`docs/visual_retrieval/V2_IMPLEMENTATION_REPORT.md`](docs/visual_retrieval/V2_IMPLEMENTATION_REPORT.md) — V2 backend foundation, `.runtime/visual-review-venv`, SQLite schema, validation, immutable copy-only storage, and ingestion API.
- [`docs/visual_retrieval/V1_BASELINE_AUDIT.md`](docs/visual_retrieval/V1_BASELINE_AUDIT.md) — V1 S1 reuse matrix, DINOv2-small & S3 checksum audit, fresh Mac measurements, and resolved architecture baseline.
- [`docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md`](docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md) — ordered `V0`–`V9` milestones, exit criteria, and stop conditions (remote deployment / public release remains separately gated).
- [`docs/visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md`](docs/visual_retrieval/06_DECISIONS_AND_OPEN_ITEMS.md) — product-track `VR-ADR-001`–`VR-ADR-031` and open gates (does not alter `OD-01`–`OD-31`).

> **Publication note:** `V0`–`V9` were published to `main` (`bd418ec`, GitHub Actions run [`52609923491`](https://github.com/divyd162-debug/adaptivevision/actions/runs/52609923491) passing on the model-free CI suite). No release tag, visibility change (`PUBLIC`, unchanged), remote deployment, or `V10` work has started.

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
