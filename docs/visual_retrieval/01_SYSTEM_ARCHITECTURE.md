# System Architecture — Visual Retrieval & Review

**Version:** 0.1 (proposed baseline)  
**Architecture style:** Local-first modular monolith with a separate embedding/index worker boundary.  
**Status:** Design baseline only; no implementation or dependency installation is authorized by this document.

## 1. Architecture principles

1. Keep the new application track isolated from the paused PatchCore experiment.
2. Reuse existing S1 configuration/provenance primitives only after tests and API compatibility are verified.
3. Keep source images, model weights, descriptors, caches and generated artifacts outside Git under the configured external `DATA_ROOT`.
4. Treat hashes and embeddings as independent retrieval signals, not identity verdicts.
5. Preserve raw evidence and append-only reviewer decisions.
6. Start with exact, bounded-memory retrieval; add approximate indexing only after measured need and parity tests.
7. No external image, embedding, LLM or analytics service in the MVP.

## 2. Logical architecture

```text
                 ┌────────────────────────────────┐
                 │ React + TypeScript Review UI   │
                 │ collection / search / compare  │
                 └───────────────┬────────────────┘
                                 │ HTTP / JSON
                 ┌───────────────▼────────────────┐
                 │ FastAPI Application API        │
                 │ auth boundary: local-only MVP  │
                 │ collection / search / review   │
                 └──────┬────────────┬─────────────┘
                        │            │
            ┌───────────▼──────┐  ┌──▼────────────────┐
            │ Application DB  │  │ Retrieval service │
            │ SQLite (MVP)    │  │ exact + hash +    │
            │ assets/events   │  │ cosine Top-K      │
            └─────────────────┘  └───────┬────────────┘
                                        │
                           ┌────────────▼─────────────┐
                           │ External DATA_ROOT       │
                           │ originals / thumbnails  │
                           │ hashes / embeddings     │
                           │ index & run manifests   │
                           └────────────▲─────────────┘
                                        │
                           ┌────────────┴─────────────┐
                           │ Offline indexing worker │
                           │ Pillow / NumPy / DINOv2 │
                           │ deterministic manifests │
                           └──────────────────────────┘
```

The API is the control plane and review/audit interface. The index worker performs expensive decode and embedding jobs. The frontend never reads the database or storage directly.

## 3. Proposed technology baseline

| Layer | Recommended baseline | Rationale / constraints |
|---|---|---|
| Language | Python 3.12 for backend/core; TypeScript for UI | Matches existing root package requirement `>=3.12,<3.13`. |
| API | FastAPI + Pydantic v2 | Typed request/response contracts; local OpenAPI. Install only in an app-specific environment or optional extra. |
| UI | React + TypeScript + Vite | Review queue, image comparison, filters and audit timeline. Keep UI separate from Python package. |
| Database | SQLite for single-user MVP | Low operational overhead; one reviewer at a time. Use a repository layer and explicit migrations so PostgreSQL can be evaluated later. |
| Persistence | SQLAlchemy 2.x or a thin typed SQLite repository | Choose after the V1 dependency/reuse audit; do not add an ORM solely by habit. |
| Image decoding | Pillow, existing root dependency | Strict limits, EXIF orientation policy, canonical RGB decode for derived pixels. |
| Numerical retrieval | NumPy exact chunked cosine search | Avoid a vector DB/FAISS in the first release; collection size is modest and the actual workload must be benchmarked. |
| Perceptual hashes | Existing pHash/dHash implementation only after provenance and code review | Distances remain separate evidence channels; shared-template collapse is already observed in VisA. |
| Visual embedding | `facebook/dinov2-small`, pinned revision already used in S3 (`ed25f3a31f01632728cabb09d1542f84ab7b0056`), 384-D CLS descriptor | Existing checkpoint is Apache-2.0 according to prior project verification. The local artifact must still be checksum-verified before reuse. No new download is authorized here. |
| Model runtime | Isolated embedding worker environment | Keep PyTorch/Transformers separate from the API environment; no Torch dependency imported at API startup. |
| Test | pytest backend; Vitest/RTL frontend; Playwright smoke tests later | Unit/contract tests first; browser E2E after stable API/UI. |
| Packaging | Local CLI + local API + Vite UI | Local-first MVP. Remote deployment is a separate security/storage gate. |

**Dependency rule:** Do not modify the existing root `requirements.lock` as part of the first documentation integration. Decide whether API dependencies belong in an app-specific lock or an explicit optional extra only after the V1 audit. Do not silently add FAISS or PyTorch to the main environment.

## 4. Repository boundaries

Proposed application layout (subject to local tree inspection):

```text
AdaptiveVision/
├── src/adaptivevision/              # existing S1 research/provenance package; preserve
├── tests/                            # existing tests; preserve
├── docs/visual_retrieval/            # new product/architecture authority
├── apps/visual_review_api/           # new API application, isolated dependencies
├── apps/visual_review_web/           # React + TypeScript frontend
├── tools/visual_review/              # import/index/export CLI orchestration
└── ... existing research docs ...    # historical PatchCore / P8.6 sources of truth
```

Do not create this tree during the documentation-only task. Exact code layout is confirmed in V1 after inspecting the current tree and package boundaries.

The existing `src/adaptivevision/` namespace may later host small reusable, backend-agnostic primitives (canonical hashing, manifest validation). Do not turn it into an API/UI package or change its research semantics without a tested migration plan. A separate app package avoids dependency contamination.

## 5. Data and indexing flow

### 5.1 Collection import

`source files → safe path enumeration → file size/type sniff → bounded decode → EXIF orientation normalization for derived pixels → canonical RGB representation → byte SHA-256 + decoded-pixel SHA-256 → asset record → immutable original storage`

Preserve the original file bytes. Canonicalization creates derived evidence; it does not rewrite the original.

### 5.2 Candidate generation

For each image, compute independent signals:

1. **Byte identity:** SHA-256 over original bytes. Exact deterministic duplicate group.
2. **Decoded-pixel identity:** SHA-256 over canonical decoded RGB bytes plus width/height and canonicalization version. Exact deterministic decoded duplicate group.
3. **pHash and dHash:** 64-bit descriptors; use Hamming distance. Candidate thresholds are configuration for retrieval only and must be chosen by observed workload/evaluation, never treated as merge thresholds.
4. **DINOv2-small CLS:** pinned 384-D FP32 L2-normalized image descriptor. Cosine similarity is candidate evidence, not physical-instance verification.

Each channel generates its own ranked list. The first release should **not** collapse them into one probability or one undocumented weighted score. The union of channel Top-K results is deduplicated by unordered asset pair while preserving each channel's rank and raw score/distance.

### 5.3 Search

- Search can be query-image-to-collection or asset-to-neighbours.
- Exact scan uses bounded blocks over normalized descriptors. Do not materialize a full N×N similarity matrix.
- Stable tie-breaking: primary score/distance, then canonical `asset_id` lexical order.
- Persist a `retrieval_run` record and the selected evidence rows so an audit can reproduce what the reviewer saw.
- Candidate filters may include collection, file type, category/source metadata and previously reviewed status; labels/ground truth must not influence candidate admission in evaluation runs.

### 5.4 Review

Candidate pair → image comparison → relation ontology → evidence level + rationale → append-only review event → audit log. Review decisions do not mutate source assets or embeddings.

## 6. Runtime and process separation

Recommended local process boundaries:

- **API process:** FastAPI, DB repository and NumPy ranking. No model import at process startup.
- **UI process:** Vite dev server during development; static build served locally later.
- **Import worker:** Pillow and hashing; bounded image decode; can run without PyTorch.
- **Embedding worker:** isolated environment with PyTorch/Transformers/safetensors; loads only the verified local model revision and emits FP32 descriptors plus manifest.
- **Export command:** reads committed DB/index manifests and writes sanitized CSV/JSON report files under `DATA_ROOT`.

For MVP, indexing can be an explicit CLI task. A persistent DB-backed job queue is deferred until batch imports and failure recovery are required. Do not use FastAPI `BackgroundTasks` as a durable job system for long-running embedding extraction.

## 7. Storage layout

Example only; the exact root is discovered and verified by the local agent, not hardcoded in application code:

```text
$DATA_ROOT/visual_review/
  collections/<collection_id>/
    originals/<asset_id>.<ext>
    thumbnails/<asset_id>.webp
    canonical/<asset_id>.rgb.bin          # optional; only if justified
    hashes/<profile_id>.jsonl
    embeddings/<model_profile_id>/part-*.npy
    indexes/<index_generation_id>/
      asset_order.json
      manifest.json
      checksums.sha256
    exports/<export_id>/
  database/visual_review.sqlite3
  temp/
```

Prefer not to duplicate decoded RGB arrays if deterministic re-decode is cheap. If canonical pixels or thumbnails are cached, include transform/version/hash in their provenance. Use atomic writes and checksums for manifests and large artifacts. Temporary files must be on the same volume as their atomic destination where atomic rename is required, and cleanup must be in `finally` blocks.

## 8. Index-generation contract

An index generation is immutable and includes:
- schema version and `index_generation_id`;
- collection manifest hash and sorted asset ID list hash;
- original byte/pixel hash policy version;
- pHash/dHash profile and implementation revision;
- embedding model name, exact immutable revision, model-file SHA-256, preprocessor config SHA-256;
- embedding dimensionality, dtype, normalization, output token/pooling definition;
- backend/device, batch size and relevant runtime versions;
- source package commit, dependency lock digest and creation timestamp;
- counts of expected/completed/failed assets;
- output artifact checksums.

A query must not silently mix descriptors from different model or preprocessing profiles. Incompatible profiles create separate index generations.

## 9. Failure handling

- Corrupt, oversized, unsupported or maliciously malformed images are rejected with an explicit reason.
- Partial extraction cannot be marked complete. A failed asset is separately reported and may be retried under a new attempt ID.
- Missing/corrupt model files fail closed; do not silently download or switch models.
- Model, preprocessing or dependency changes invalidate affected descriptors/index generations.
- If CPU/MPS parity or deterministic replay fails, do not mix embeddings from those backends in one index generation.
- Database write failure must not leave a review event half-written; use a transaction.
- Export failure must not replace a prior complete export.

## 10. Deployment boundary

The first release binds only to loopback (`127.0.0.1`) and stores data locally. No public URL, cloud bucket, multi-user account, telemetry service or external API is required.

Remote deployment requires a new gate covering authentication/authorization, upload isolation, TLS, CSRF/CORS, secrets, backups, data residency/retention, tenant isolation, storage costs, incident recovery and the right to host every imported image. A local MVP must not be described as production-ready.
