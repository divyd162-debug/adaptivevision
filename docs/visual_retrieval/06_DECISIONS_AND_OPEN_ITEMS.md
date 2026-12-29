# Design Decisions & Open Items — Visual Retrieval & Review

**Version:** 0.1 (V1-reconciled baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md))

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
| VR-ADR-018 | Expanded review ontology | **Proposed (V1 reconciliation — owner sync on `00_PRODUCT_SPECIFICATION.md` §5 prior to V4):** add explicit `different_physical_unit`, `same_product_model_different_physical_unit`, and `visually_similar_only` alongside existing enum values (`02_DATA_MODEL_AND_API_CONTRACTS.md` §3). | Resolves V0 overload of `different` and separates "same model, different unit" from "visually similar only". | Owner approval prior to V4 UI/DB lock. |
| VR-ADR-019 | Local security & DB hygiene | **Decided (V1):** `127.0.0.1` loopback, `0700`/`0600` permissions, `PRAGMA foreign_keys=ON`, append-only DB triggers, Online Backup API / `VACUUM INTO`, `.gitignore` hardened with narrow fixture/UI-asset exceptions. | Defense-in-depth for hostile images & WAL integrity without premature multi-user auth complexity. | Remote deployment / multi-user mode (V7). |
| VR-ADR-020 | Hashing / cache reuse | **Decided (V1):** reuse `adaptivevision.provenance.hashing` directly (add streaming `sha256_file` & `canonical_pair_key` wrappers); restrict `AtomicCache` to small/medium single-writer blobs behind validated `cache_dir`. | Avoids loading large originals/arrays in RAM (`AtomicCache` is in-memory) and avoids uncoordinated concurrent-writer races. | If multi-process caching becomes necessary. |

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

**Open items carried into V2/V3 (resolve with evidence or owner input):**
1. **Restore dev test tooling (`pytest`):** `requirements-dev.lock` is **not** installed in `.venv`; S1 tests must run and pass before V2 builds on `hashing.py` / `cache.py`.
2. **App dependency isolation:** keep root `requirements.lock` untouched; decide exact app-API lockfile (`fastapi`, `uvicorn`, etc.) and keep embedding worker isolated in `.runtime/bdup-venv` (never mixed with `.runtime/twin-venv`).
3. **Sync `00_PRODUCT_SPECIFICATION.md` §5 (`VR-ADR-018`):** owner approval to adopt the expanded relation enum (`same_product_model_different_physical_unit`, `different_physical_unit`, `visually_similar_only`) prior to V4.
4. **Numeric import/pixel/storage limits:** confirm `max_file_bytes`, `max_width`, `max_height`, `max_pixels`, and archive-import scope before V2 ingest coding.
5. **Representative benchmark targets:** measure import/index/search latency and RSS once V2/V3 workloads exist (on `8.0 GiB` RAM Mac with `3.63 GiB` baseline swap used).
6. **First demo collection:** decide between deterministic synthetic fixtures only vs. also a local-only read-only VisA retrieval-stress index (never redistribute TWIN; never claim identity GT on VisA).
7. **Standalone model manifest (optional):** consider adding non-Git `models/facebook_dinov2-small/SHA256SUMS.txt` alongside `process_bdup_manifest.json` in V3.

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
