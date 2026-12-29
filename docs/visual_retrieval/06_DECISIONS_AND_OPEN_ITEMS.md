# Design Decisions & Open Items — Visual Retrieval & Review

**Version:** 0.5 (V7-updated baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md)–[`V7_SECURITY_AND_RELEASE_READINESS.md`](V7_SECURITY_AND_RELEASE_READINESS.md))

**Date:** 29 December 2026

This is a product-track decision sheet. It does not edit or supersede the historical `OD-01`–`OD-31` records. New decisions, if required, should receive a separate, clearly prefixed application decision ID (for example `VR-ADR-001`) after the local repository baseline and P8.6 handoff are reconciled.

## 1. Recommended decisions for the MVP

| ID | Topic | Recommended decision | Reason | Revisit trigger |
|---|---|---|---|---|
| VR-ADR-001 | Product identity | Separate Visual Retrieval & Review application track in the existing repository; PatchCore S4–S14 remain paused. | Isolates the product from the completed research study. | If the owner chooses a separate repository. |
| VR-ADR-002 | Product claim | Candidate retrieval + human review; no automatic physical-unit identity or merge. | Existing evidence does not validate physical-unit identity. | Only after suitable identity-labelled evaluation. |
| VR-ADR-003 | Identity ontology | Keep capture/derived image, product-model and physical-unit relations distinct; `uncertain` and `insufficient` supported. | Avoids construct conflation. | After reviewer usability test. |
| VR-ADR-004 | Architecture | Local-first modular monolith; FastAPI + React/TypeScript; API and embedding worker separated. | Clear portfolio-grade application boundary with manageable ops. | After V1 resource and package audit. |
| VR-ADR-005 | Database | **Decided (V1): standard-library `sqlite3` (`3.54.0`)** behind a typed repository layer; no ORM in MVP. | Zero new dependency on 8 GiB Mac, native `STRICT` tables, FK=ON, WAL, `BEGIN IMMEDIATE`, `user_version` SQL migrations, Online Backup API. | If simultaneous reviewers or remote deployment become required (PostgreSQL). |
| VR-ADR-006 | Embedding | DINOv2-small 384-D global CLS descriptor as one retrieval channel only. | Reuses existing verified model profile and artifact if local hash checks pass. | If measured fine-grained retrieval is weak; consider local patch matching as a separate profile. |
| VR-ADR-007 | Hash channels | Keep exact SHA-256, decoded-pixel SHA-256, pHash and dHash separate. | Deterministic exact evidence differs from perceptual candidate evidence. | No change unless evaluation supports a versioned alternative. |
| VR-ADR-008 | Ranking | No uncalibrated weighted score or identity probability in v1; union channel Top-K results and show each channel's rank/score. | Avoids pretending incompatible scores share a scale. | After a labelled calibration study and predeclared fusion evaluation. |
| VR-ADR-009 | Vector search | Exact blocked cosine Top-K for MVP; no FAISS/vector DB initially. | Bounded and testable at current collection scale; respects existing isolation discipline. | Measured workload exceeds target or query latency is unacceptable. |
| VR-ADR-010 | Persistence | SQLite metadata + external content-addressed/object-style filesystem storage under `DATA_ROOT`. | Keeps large files out of Git and makes backup/provenance explicit. | Remote deployment / multi-user mode. |
| VR-ADR-011 | Model runtime | Isolated offline embedding worker; verify existing local checkpoint; no new download by default. | Prevents Torch/Transformers from contaminating API env. | If model artifact unavailable or profile changes. |
| VR-ADR-012 | Evaluation | Synthetic fixtures for software correctness; real retrieval metrics require a construct-appropriate labelled pair dataset. | Prevents misuse of VisA/TWIN as serial-level GT. | After owner supplies or approves an eligible dataset. |
| VR-ADR-013 | Deployment | Loopback-only local MVP. Remote/public deployment is separate owner gate. | Protects local image data and avoids premature security claims. | After full threat/security and hosting review. |
| VR-ADR-014 | App configuration | **Decided (V1):** separate `VisualReviewAppConfig` (`visual_review_app_v1`); do **not** repurpose S1 `RuntimeConfig`. | Preserves PatchCore S1 boundary (`tests/test_config.py`) while reusing strict Pydantic `extra="forbid"`, `strict=True`, `frozen=True` pattern and adding `DATA_ROOT` containment checks. | Schema version bump if app fields change. |
| VR-ADR-015 | Immutable image store | **Decided (V1):** managed copy-only store under `$DATA_ROOT/visual_review/collections/<id>/originals/<aa>/<asset_id>.<ext>` (`0700`/`0600`) with streaming raw-byte SHA-256 + separate UUID `asset_id`. | Protects against moved/mutated source files and symlink escapes; retains per-import provenance for byte-identical files. Duplicate bytes never silently merge provenance. | If storage volume approaches `25.0 GB` free hard stop. |
| VR-ADR-016 | API & UI serving | **Decided (V1):** single-origin loopback FastAPI serving built Vite SPA in local production mode; Vite `/api/v1` proxy in dev; zero wildcard CORS. | Minimizes local CORS/CSRF surface; uses pre-installed `node v22.19.0` / `npm 10.9.3`. | Remote deployment (V7). |
| VR-ADR-017 | Hybrid retrieval display | **Decided (V1):** keep exact SHA-256, decoded-pixel SHA-256, `pHash`/`dHash`, and `DINOv2-small` CLS ranks/raw scores separate; optional deterministic RRF ordering strictly labeled non-confidence queue aid; no FAISS/ANN in MVP. | Exact blocked NumPy scan on `10,821×384` FP32 (`16.6 MB`) fits 8 GiB RAM cleanly; prevents hiding `pHash`/`dHash` collapse or emitting fake probabilities. | Measured latency/scale exceeding MVP target or separate local-matcher evaluation. |
| VR-ADR-018 | Structured 4-D review ontology | **Accepted & Implemented (V4):** replaced flat overlapping enum with four explicit dimensions (`assessment_quality`, `physical_unit_relationship`, `product_model_relationship`, `visual_relationship`), 8 controlled evidence codes, strict semantic rules (incl. `insufficient_image_quality` → all `unknown`, `same` unit requires rationale + supporting evidence and ≠ `different` model), and UI-only derived display labels (`"Same product model, different physical units"`, `"Visually similar only"`). Reconciled in `00_PRODUCT_SPECIFICATION.md` §5. | Eliminates construct conflation between deterministic hashes, visual resemblance, product-model equivalence, and physical-unit assertions; keeps `unknown` safe and explicit. | Schema version bump if ontology changes. |
| VR-ADR-019 | Local security & DB hygiene | **Decided (V1):** `127.0.0.1` loopback, `0700`/`0600` permissions, `PRAGMA foreign_keys=ON`, append-only DB triggers, Online Backup API / `VACUUM INTO`, `.gitignore` hardened with narrow fixture/UI-asset exceptions. | Defense-in-depth for hostile images & WAL integrity without premature multi-user auth complexity. | Remote deployment / multi-user mode (V7). |
| VR-ADR-020 | Hashing / cache reuse | **Decided (V1):** reuse `adaptivevision.provenance.hashing` directly (add streaming `sha256_file` & `canonical_pair_key` wrappers); restrict `AtomicCache` to small/medium single-writer blobs behind validated `cache_dir`. | Avoids loading large originals/arrays in RAM (`AtomicCache` is in-memory) and avoids uncoordinated concurrent-writer races. | If multi-process caching becomes necessary. |
| VR-ADR-021 | V2 import limits & archive exclusion | **Accepted (V2):** `25 MiB`, `10,000 px` width/height, `25,000,000` total pixels, `JPEG`/`PNG`/`WEBP` (non-animated only; `.jpg`/`.jpeg` aliases), `1` ingestion worker, **archive imports not supported**. | Conservative engineering safety bounds for an `8.0 GiB` RAM loopback MVP; not scientific thresholds. | Documented amendment + regression tests. |
| VR-ADR-022 | V2 backend runtime isolation | **Accepted (V2):** isolated `.runtime/visual-review-venv` from hash-pinned `requirements-visual-review.lock` & `requirements-visual-review-dev.lock` (invoked with `PYTHONPATH=src` so root `pyproject.toml` stays untouched and `pip check` passes with zero PatchCore deps). | Keeps FastAPI/Uvicorn/multipart isolated from S1 `.venv`, `.runtime/bdup-venv`, and `.runtime/twin-venv`. | Packaging revisit in V3/V6. |
| VR-ADR-023 | V2 storage, API & fixture scope | **Accepted (V2):** copy-only `originals/<sha256[:2]>/<asset_id>.<ext>` (`0700`/`0600`), exact-byte duplicates preserved as distinct rows with duplicate-candidate counts, single-`fd` `O_NOFOLLOW` SHA-256 verification before content streaming, no deletion endpoints, synthetic-only test fixtures (zero VisA/TWIN ingestion). | Preserves provenance, blocks symlink/path/corrupt reads, prevents premature data loss or dataset misuse. | V3/V4 milestones. |
| VR-ADR-024 | V3 fingerprints, worker, Top-K & RRF | **Accepted (V3):** `canonical_rgb_v1`, `rgba_over_white_v1` alpha compositing, `ignore_icc_raw_decoded_rgb_v1`, S3-exact `dhash_64_s3_v1`/`phash_64_s3_v1`, offline CPU `DINOv2-small` worker (`batch_size=1`, `.runtime/bdup-venv`), FP64 row-wise accumulation over stored FP32 vectors (`exact_blocked_cosine_fp64acc_v1`, bit-identical across block sizes), `rrf_k60_v1` display-only rank fusion (zero confidence/probability), timestamp-free deterministic `generation_id`, immutable SQLite `0002_index_generations.sql` + separate mutable `collection_active_index`. | Eliminates BLAS block-size jitter, preserves S3 hash compatibility, enforces offline/checksum provenance, avoids `N×N` allocations and Torch-in-API bloat. | Pre-V4 evaluation or local-matcher amendment. |
| VR-ADR-025 | V4 review storage, export & React frontend | **Accepted (V4):** forward-only `0003_pairwise_reviews.sql` (`user_version = 3`), canonical unordered `pair_key` (`adaptivevision:pair_key:v1\x00`), append-only `review_events` triggers + transactional `review_pair_current` pointer (`BEGIN IMMEDIATE`), strict supersession & idempotency (`409` conflicts), `retrieval_snapshot` preservation (or explicit `manual`), deterministic sanitized JSONL export (`review_audit_export_v1`, `content_sha256` excluding `exported_at`), React 19 + TypeScript 7.1 + Vite 8 + `jsdom` 29.1.1 (Node `22.19.0`-compatible) frontend in `apps/visual_review_web/` with zero heavy UI framework, and optional single-origin FastAPI `spa_dist_dir` serving (never swallowing `/api/*`). | Auditable immutable review history, crisp industrial workstation UI, zero extra CSS framework bloat, reproducible exports with zero path/metadata leakage. | V5 evaluation / V6 packaging / V7 remote auth gate. |
| VR-ADR-026 | V5 synthetic benchmark, dataset decision & SBOM | **Accepted (V5):** `synthetic_retrieval_bench_v1` / `synthetic_fixture_v1` (`40` generated `256×256` images, `seed=20261229`, offline CPU `DINOv2-small`, `same_digital_source_image_group` semantics — NOT physical-unit identity), formal Target A/B/C dataset decision record (`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`), P1 UI CLI command fix (`indexing.cli` with `--worker-python`/`--model-dir`), CycloneDX 1.5 SBOM via stdlib metadata (`185` components, `0` unknown licenses, `npm audit` `0` vulns; Python scanner gap recorded). | Reproducible evaluation without conflating visual similarity with physical identity or altering frozen V3 retrieval algorithms. | V6 packaging / future owner-approved Target B/C dataset gate. |
| VR-ADR-027 | V5.1 metric semantics & targeted pair lookup | **Accepted (V5.1):** `synthetic_retrieval_bench_v1_1` adds strict top-10 `mrr_at_10` (over all queries incl. misses; `<= query_hit_rate_at_10`), separate diagnostic `conditional_mrr_at_10` (`null` on zero hits), `pair_recall_coverage_in_returned_set`, non-missing `returned_score_or_distance_stats`, and `Distractor@5/10` labeling (retaining `v5_benchmark_results.json` untouched); added `GET /api/v1/collections/{collection_id}/reviews/lookup` so `ComparePage.tsx` handles >200 reviews without unbounded fetches. | Eliminates ambiguous metric reporting and bounded-list lookup misses with minimal non-breaking change. | V6 packaging. |
| VR-ADR-028 | V6 ephemeral demo, diagnostics & authoritative history status | **Accepted (V6):** ephemeral-only synthetic demo CLI (`demo.cli --self-test` / `--serve` in `TemporaryDirectory` outside Git; zero persistent demo DB), sanitized loopback `GET /api/v1/diagnostics` (verifies pinned model SHA-256s without loading weights or leaking paths), authoritative SQL `is_current` on `review_events` / `list_pair_events` / `list_current_by_collection` (removes `HistoryPage.tsx` 200-row lookup), and fresh-checkout setup/portfolio guide (`V6_DEMO_AND_SETUP_GUIDE.md`). | End-to-end reproducible local demo with zero data pollution and exact pagination-safe history badges. | V7 security/E2E hardening. |
| VR-ADR-029 | V7 loopback hardening, E2E & release-readiness boundary | **Accepted (V7, local-only):** enforce loopback `Host` allowlist (`127.0.0.1`, `::1`, `localhost`; `400 INVALID_HOST`), mutating `Origin` check (`403 CROSS_ORIGIN_REJECTED`), defensive HTTP headers (`CSP`, `DENY`, `nosniff`, `no-referrer`, `CORP`, `COOP`, `no-store` on diagnostics), fix `indexing ↔ services` circular import and `demo/__init__.py` `runpy` warning, add dev-only `@playwright/test@1.66.1` full-stack real-browser E2E (zero backend mocks), retain `StarletteDeprecationWarning` & unperformed Python vuln-scan status honestly, and keep remote deployment / public release strictly behind a separate future gate (`V7_SECURITY_AND_RELEASE_READINESS.md`). | Closes local DNS-rebinding/CSRF/header gaps and verifies real browser + offline worker integration without unauthorized downloads or premature remote-readiness claims. | Separate remote deployment / auth / public-release gate. |

## 2. Already established facts to carry forward

- P8.6 repository baseline inspected: `main` at `2d740014c29d78c5e10d23e25d2a1224cf5539d9`.
- Original `protocol-v0.9-pre-data` annotated signed tag must remain unchanged.
- Original PatchCore `S4–S14` remains paused.
- VisA physical-instance identity evaluation was not completed; no validated automatic identity-deduplication system exists.
- Existing S1 code includes Python config/provenance/cache foundations and root `pyproject.toml` targets Python `>=3.12,<3.13`.
- The existing root package dependencies include NumPy, SciPy, Pillow, scikit-learn, threadpoolctl and Pydantic; the root project has no FastAPI/UI stack at the inspected commit.
- S3 external artifacts include VisA pHash/dHash outputs and DINOv2-small CLS descriptors under `DATA_ROOT`; re-use requires manifest/checksum/profile audit.
- Historical S3 pHash/dHash results show severe template collapse for some VisA categories; pHash/dHash must remain candidate-generation channels only.
- TWIN is not independently verified serial-level physical-unit ground truth from its released row-level identifiers; its licence surfaces require careful handling.
- Repository visibility was observed `PUBLIC` in P8.6. Do not change it; public release/announcement remains separately gated.

## 3. V1 Audit Status & Remaining Open Items for V2

**Resolved in V1 (see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md)):**
1. Local repository path, `HEAD` (`7a1a6466...`), `origin/main` (`2d740014...`), clean tree, and `protocol-v0.9-pre-data` tag — **verified**.
2. Complete P8.6 `implementation_readiness_and_handoff.md` and `P8_6_closeout/` reports — **read and reconciled**.
3. `src/adaptivevision` public APIs & tests — **audited statically** (reusable matrix recorded; runtime test run blocked by missing `pytest` in `.venv`).
4. External `DATA_ROOT` (`$HOME/Datasets/AdaptiveVision`), volume, free space (`81.071 GB` decimal), and non-symlink status — **verified** (`2026-12-29T16:18:08Z`).
5. S3 `DINOv2-small` files, config/preprocessor metadata, VisA archive/audit JSONL/NPY digests, and manifests — **verified read-only** (note `process_a_perceptual_candidates.jsonl` is truncated at `500,000 / 2,997,551` rows; do not treat as complete candidate set).
6. API DB layer — **decided**: stdlib `sqlite3` (`3.54.0`; `VR-ADR-005`).
7. UI serving model — **decided**: single-origin FastAPI serving built SPA locally, Vite `/api/v1` proxy in dev (`VR-ADR-016`).

**Resolved in V2 (see [`V2_IMPLEMENTATION_REPORT.md`](V2_IMPLEMENTATION_REPORT.md)):**
- `.venv` `requirements-dev.lock` (`pytest==9.2.0`) installed; `53/53` S1 tests passing.
- Isolated `.runtime/visual-review-venv` created with hash-pinned `requirements-visual-review.lock` & `requirements-visual-review-dev.lock` (`pip check` clean; `48/48` V2 synthetic tests passing).
- Numeric import limits and archive-import exclusion decided and enforced (`VR-ADR-021`).

**Resolved in V3 (see [`V3_IMPLEMENTATION_REPORT.md`](V3_IMPLEMENTATION_REPORT.md)):**
- Canonical decoded-pixel hashing (`canonical_rgb_v1`), `rgba_over_white_v1`, `ignore_icc_raw_decoded_rgb_v1`, S3-exact `pHash`/`dHash`, offline `.runtime/bdup-venv` CPU DINOv2-small worker (verified on 3 synthetic images), bit-identical blocked Top-K search, `rrf_k60_v1` hybrid union, immutable index generations (`0002_index_generations.sql`), CLI builder, and `/api/v1` retrieval endpoints (`59/59` V2+V3 + `53/53` S1 tests passing).

**Resolved in V4 (see [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md)):**
- `VR-ADR-018` 4-dimension review ontology accepted, reconciled in `00_PRODUCT_SPECIFICATION.md` §5, enforced in DB/API/UI (`0003_pairwise_reviews.sql`, `repositories/reviews.py`, `OntologyForm.tsx`).
- Pairwise append-only review events, supersession, idempotency, retrieval-evidence snapshot preservation, `review_audit_export_v1` sanitized JSONL export, optional single-origin `spa_dist_dir` serving, and all 7 React/TypeScript/Vite workstation screens implemented and tested (`64` backend + `53` S1 + `5` Vitest/RTL tests passing; `tsc --noEmit` & `vite build` green).

**Resolved in V5 (see [`V5_IMPLEMENTATION_REPORT.md`](V5_IMPLEMENTATION_REPORT.md)):**
- Fixed P1 UI CLI instruction mismatch (`indexing.cli` + `--worker-python` + `--model-dir`).
- Added deterministic offline `synthetic_retrieval_bench_v1` (`40` images, repeat-run SHA-256 verified), [`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md), CycloneDX 1.5 SBOM ([`v5_sbom_cyclonedx.json`](v5_sbom_cyclonedx.json), `185` components, `0` unknown licenses, `npm audit` `0` vulns), and hardened backend/frontend regression coverage (`67` V2–V5 + `53` S1 + `7` Vitest/RTL tests passing).

**Open items carried into V6 / future gates:**
1. **Local packaging & startup (V6):** one-command loopback startup script, synthetic-only demo workflow, and setup documentation.
2. **Python vulnerability scanner gap:** run `pip-audit` or `osv-scanner` inside an isolated audit env when available.
3. **Target B/C evaluation dataset:** remains open and separately gated (no physical-unit GT dataset is held today).
4. **Optional follow-ups:** standalone `pyproject.toml` for `visual_review` (avoids `PYTHONPATH=src`), `httpx2` migration for `starlette.testclient` deprecation warning, ESLint setup in `apps/visual_review_web/`, pagination lookup >200 reviewed pairs in `ComparePage.tsx`.

## 4. Explicitly gated future decisions

- Any new dataset acquisition/download or additional use of TWIN beyond the completed analyses.
- Any new model-weight download or model substitution.
- Any pilot/confirmatory experiment or human-subject/reviewer study.
- Any remote deployment, hosted image storage, external API or public demo.
- Any repository visibility change, release tag, public announcement or redistribution of assets.
- Any destructive cleanup, automatic image merging or deletion.
- Any attempt to resume original PatchCore S4–S14.

## 5. Decision change protocol

Every accepted design change records: ID, previous value, new value, rationale, affected docs/contracts/tests, provenance evidence, date and owner authorization. Changes to model profile, canonicalization, candidate ranking or relation ontology increment the relevant schema/profile version and invalidate affected caches/indexes. Never silently reinterpret prior review events.
