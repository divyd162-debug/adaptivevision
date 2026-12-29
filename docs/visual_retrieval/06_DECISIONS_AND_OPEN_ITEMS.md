# Design Decisions & Open Items — Visual Retrieval & Review

**Version:** 0.1 (proposed baseline)  
**Date:** 29 December 2026

This is a product-track decision sheet. It does not edit or supersede the historical `OD-01`–`OD-31` records. New decisions, if required, should receive a separate, clearly prefixed application decision ID (for example `VR-ADR-001`) after the local repository baseline and P8.6 handoff are reconciled.

## 1. Recommended decisions for the MVP

| ID | Topic | Recommended decision | Reason | Revisit trigger |
|---|---|---|---|---|
| VR-ADR-001 | Product identity | Separate Visual Retrieval & Review application track in the existing repository; PatchCore S4–S14 remain paused. | Isolates the product from the completed research study. | If the owner chooses a separate repository. |
| VR-ADR-002 | Product claim | Candidate retrieval + human review; no automatic physical-unit identity or merge. | Existing evidence does not validate physical-unit identity. | Only after suitable identity-labelled evaluation. |
| VR-ADR-003 | Identity ontology | Keep capture/derived image, product-model and physical-unit relations distinct; `uncertain` and `insufficient` supported. | Avoids construct conflation. | After reviewer usability test. |
| VR-ADR-004 | Architecture | Local-first modular monolith; FastAPI + React/TypeScript; API and embedding worker separated. | Clear portfolio-grade application boundary with manageable ops. | After V1 resource and package audit. |
| VR-ADR-005 | Database | SQLite for single-user MVP behind a repository layer. | Avoid operational overhead on an 8-GB Mac; PostgreSQL later if multi-user. | If simultaneous reviewers or remote deployment become required. |
| VR-ADR-006 | Embedding | DINOv2-small 384-D global CLS descriptor as one retrieval channel only. | Reuses existing verified model profile and artifact if local hash checks pass. | If measured fine-grained retrieval is weak; consider local patch matching as a separate profile. |
| VR-ADR-007 | Hash channels | Keep exact SHA-256, decoded-pixel SHA-256, pHash and dHash separate. | Deterministic exact evidence differs from perceptual candidate evidence. | No change unless evaluation supports a versioned alternative. |
| VR-ADR-008 | Ranking | No uncalibrated weighted score or identity probability in v1; union channel Top-K results and show each channel's rank/score. | Avoids pretending incompatible scores share a scale. | After a labelled calibration study and predeclared fusion evaluation. |
| VR-ADR-009 | Vector search | Exact blocked cosine Top-K for MVP; no FAISS/vector DB initially. | Bounded and testable at current collection scale; respects existing isolation discipline. | Measured workload exceeds target or query latency is unacceptable. |
| VR-ADR-010 | Persistence | SQLite metadata + external content-addressed/object-style filesystem storage under `DATA_ROOT`. | Keeps large files out of Git and makes backup/provenance explicit. | Remote deployment / multi-user mode. |
| VR-ADR-011 | Model runtime | Isolated offline embedding worker; verify existing local checkpoint; no new download by default. | Prevents Torch/Transformers from contaminating API env. | If model artifact unavailable or profile changes. |
| VR-ADR-012 | Evaluation | Synthetic fixtures for software correctness; real retrieval metrics require a construct-appropriate labelled pair dataset. | Prevents misuse of VisA/TWIN as serial-level GT. | After owner supplies or approves an eligible dataset. |
| VR-ADR-013 | Deployment | Loopback-only local MVP. Remote/public deployment is separate owner gate. | Protects local image data and avoids premature security claims. | After full threat/security and hosting review. |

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

## 3. Open items for V1 (resolve with evidence, not guesswork)

1. Confirm exact local repository path, HEAD, branch, clean/dirty state and `origin/main`.
2. Read the complete `$DATA_ROOT/phase8_analysis/P8_6_closeout/implementation_readiness_and_handoff.md` and reconcile its inventory with local files.
3. Inspect the current `src/adaptivevision` public APIs and tests; decide which S1 primitives are safe to reuse.
4. Verify the external DATA_ROOT path, volume, free space and non-symlink status.
5. Verify availability and checksums of the S3 DINOv2-small model files, preprocessing config, descriptors, hash JSONL and manifests.
6. Confirm whether current external artifact set can act as an engineering demonstration index without new data operations.
7. Measure a representative import/index/search workload before setting numeric performance targets.
8. Choose the actual API DB layer (stdlib sqlite3 vs SQLAlchemy) after testing migration and transaction needs.
9. Decide whether the UI is a React SPA served by Vite in development or a packaged static bundle for local launch.
10. Confirm import format policy, file-size/pixel limits and archive import requirements.
11. Decide whether the first demo uses only a deterministic synthetic fixture or also a local-only VisA retrieval stress index.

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
