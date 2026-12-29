# Data Model & API Contracts — Visual Retrieval & Review

**Version:** 0.2 (V4-updated baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md), [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md))

**Status:** V2 implemented `collections`, `assets`, and append-only `import_events` (`0001_initial.sql`, `user_version = 1`). V3 implemented `index_generations`, `index_generation_members` (immutable via triggers), `collection_active_index` (`0002_index_generations.sql`, `user_version = 2`), and `/api/v1` retrieval endpoints. V4 implemented `review_events` (append-only via `BEFORE UPDATE`/`BEFORE DELETE` triggers), `review_pair_current` (`0003_pairwise_reviews.sql`, `user_version = 3`), `VR-ADR-018` structured four-dimension review APIs, and `review_audit_export_v1` deterministic JSONL export (see [`V2_IMPLEMENTATION_REPORT.md`](V2_IMPLEMENTATION_REPORT.md), [`V3_IMPLEMENTATION_REPORT.md`](V3_IMPLEMENTATION_REPORT.md), [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md)).

## 1. Core entities

| Entity | Purpose | Mutability |
|---|---|---|
| `Collection` | Logical grouping of imported image assets with source/rights metadata. | Metadata may be edited with audit event; archive is reversible. |
| `ImportBatch` | One import attempt with source manifest, settings, counts and failures. | Append-only lifecycle/status transitions. |
| `ImageAsset` | Stable reference to immutable original bytes and canonical metadata. | Core identity immutable; metadata corrections are versioned. |
| `AssetArtifact` | Thumbnail, hash descriptor, embedding or derived image pointer with provenance. | Immutable per profile/version. |
| `IndexGeneration` | Immutable inventory/model/feature profile and index snapshot. | Immutable after complete or failed. |
| `RetrievalRun` | One query/search request against one index generation. | Immutable result snapshot. |
| `CandidatePair` | Canonical unordered pair proposed for review. | Stable pair key; retrieval evidence is append-only per run. |
| `RetrievalEvidence` | Method, rank, raw score/distance and profile for a candidate. | Immutable. |
| `ReviewEvent` | A human's decision about a candidate pair, with rationale/evidence. | Append-only; supersedes earlier events by reference. |
| `AuditEvent` | Security/administrative event for import, export, archive, settings or review. | Append-only. |

## 2. Stable identifiers

- `collection_id`, `import_batch_id`, `asset_id`, `index_generation_id`, `retrieval_run_id`, `candidate_pair_id`, `review_event_id`, `audit_event_id` are opaque UUIDv7/UUID4 values. Select a single ID strategy before implementation and pin it in the schema; timestamp ordering must not be relied upon for correctness.
- Asset content identity is represented by SHA-256 of the original bytes. It is not the primary database ID because the same byte sequence can appear in separate collections or import contexts.
- Canonical unordered pair key is derived from the lexically sorted asset IDs: `pair_key = SHA256(canonical_json([min(asset_id_a, asset_id_b), max(asset_id_a, asset_id_b)]))` using the project's canonical JSON helper if that helper is verified and appropriate.
- A pair cannot contain the same asset twice. Self-pairs are excluded from every retrieval output.

## 3. Key field contracts

### Collection

- `collection_id`
- `name`
- `description` (optional)
- `source_type`: `owner_supplied`, `public_dataset`, `synthetic_fixture`, `other`
- `source_reference` (optional; URL or local description)
- `rights_status`: `verified`, `owner_asserted`, `restricted`, `unknown`
- `rights_notes` (required when `rights_status` is not `verified`)
- `created_at`, `updated_at`, `archived_at` (nullable)

A collection with `rights_status=unknown` or `restricted` may be inventoried for metadata review, but indexing/display/export policy must be conservative. The owner must resolve rights before public demo or redistribution.

### ImageAsset

- `asset_id`, `collection_id`, `import_batch_id`
- `source_relpath` (relative to selected import root; never store arbitrary absolute paths in public exports)
- `original_filename` (sanitized display name)
- `media_type`, `byte_size`, `width`, `height`, `mode`, `format`
- `original_sha256`
- `canonical_pixel_sha256` (nullable until decode succeeds)
- `canonicalization_profile_id`
- `exif_orientation_applied` (boolean) and safe metadata summary
- `ingest_status`: `accepted`, `rejected`, `decode_failed`, `unsupported`, `quarantined`
- `storage_key` (opaque path/key, not caller-controlled)
- `created_at`

No user-provided path is concatenated into the storage root without path normalization and containment checks. The original file is immutable after ingest.

### RetrievalEvidence

- `retrieval_evidence_id`
- `retrieval_run_id`, `candidate_pair_id`, `query_asset_id`, `candidate_asset_id`
- `channel`: `exact_sha256`, `decoded_pixel_sha256`, `phash`, `dhash`, `dinov2_cls`
- `rank` (positive integer per run/query/channel)
- `raw_score` or `raw_distance` (exactly one where applicable)
- `profile_id`, `index_generation_id`
- `evidence_metadata` (strict JSON object; no arbitrary executable/pickle content)

Do not store a derived `identity_probability` field in v1.

### ReviewEvent (`VR-ADR-018` implemented in V4 — `review_event_v1`)

> **Superseded flat-enum note:** V4 adopted the structured four-dimension `VR-ADR-018` ontology in `0003_pairwise_reviews.sql` and `repositories/reviews.py` (see [`00_PRODUCT_SPECIFICATION.md`](00_PRODUCT_SPECIFICATION.md) §5 and [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md)).

- `event_id` (UUID), `collection_id`, canonical unordered `pair_key = SHA256(b"adaptivevision:pair_key:v1\x00" + canonical_json([min(a, b), max(a, b)]))`, `asset_id_a`, `asset_id_b`, `presented_query_asset_id`, `presented_candidate_asset_id`;
- `index_generation_id` (nullable), `retrieval_source` (`retrieval` | `manual`), validated `retrieval_snapshot_json` (preserves raw per-channel scores/distances, ranks, reasons, and optional `rrf_score`/`fusion_rank`; forbids `confidence`/`identity_probability`/`probability`/`auto_merge`);
- `physical_unit_relationship` (`same` | `different` | `unknown`), `product_model_relationship` (`same` | `different` | `unknown`), `visual_relationship` (`similar` | `not_similar` | `unknown`), `assessment_quality` (`sufficient` | `insufficient_image_quality`);
- `evidence_codes_json` (sorted subset of the 8 controlled codes), optional `evidence_note` (`<= 1,000` chars), `rationale` (`<= 4,000` chars; mandatory when required by `VR-ADR-018`), optional unverified `reviewer_label` (`<= 100` chars);
- `supersedes_event_id` (must equal `review_pair_current.current_event_id` for same pair/collection when correcting), `idempotency_key` (`UNIQUE`, server-side only, excluded from exports), `request_payload_digest`, `schema_version` (`review_event_v1`), `created_at`.

Database `CHECK` constraints enforce pair ordering, `insufficient_image_quality` → all three relations `unknown`, and `physical_unit_relationship = 'same'` ≠ `product_model_relationship = 'different'`. SQLite `BEFORE UPDATE` and `BEFORE DELETE` triggers enforce append-only immutability on `review_events`. Corrections insert a new row and move `review_pair_current.current_event_id` inside one `BEGIN IMMEDIATE` transaction.

## 4. Candidate generation invariants

1. Retrieval receives only the query image/asset, collection/index metadata and selected retrieval profile; it does not receive ground-truth relation labels.
2. Exact hashes can define deterministic duplicate candidates. Perceptual hashes and visual embeddings only propose candidates.
3. pHash, dHash and DINOv2 ranks/scores stay separately accessible.
4. Candidate union deduplicates unordered asset pairs, preserving all evidence channels and their independent ranks.
5. Candidate ordering is deterministic: channel-specific rank first; stable asset ID as final tie-breaker.
6. No undocumented weighted fusion or threshold is used. Any later fusion policy must be versioned and evaluated on a separate labelled set.
7. Candidate generation never mutates assets or creates reviewer decisions.

## 5. API surface (proposed v1)

All endpoints are under `/api/v1`. Use typed Pydantic request/response schemas, strict extra-field rejection, explicit pagination and stable error codes.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness/readiness and active schema version; never expose local paths/secrets. |
| `POST` | `/collections` | Create collection and source/rights declaration. |
| `GET` | `/collections` | List collections with pagination. |
| `GET` | `/collections/{collection_id}` | Collection details and import/index status. |
| `POST` | `/collections/{collection_id}/imports` | Start a bounded import from accepted upload/manifest workflow. |
| `GET` | `/imports/{import_batch_id}` | Import status, counts and per-file failures. |
| `GET` | `/collections/{collection_id}/assets` | Paginated asset list and safe metadata. |
| `GET` | `/assets/{asset_id}/thumbnail` | Serve generated thumbnail after collection/asset authorization checks. |
| `POST` | `/collections/{collection_id}/index-generations` | Request an explicit index build using an available profile. |
| `GET` | `/index-generations/{index_generation_id}` | Index status and provenance summary. |
| `POST` | `/retrieval-runs` | Search a query asset or uploaded query against a specified index/profile. |
| `GET` | `/retrieval-runs/{retrieval_run_id}` | Retrieval-run metadata and completion state. |
| `GET` | `/retrieval-runs/{retrieval_run_id}/candidates` | Paginated candidate pairs with separate evidence channels. |
| `POST` | `/candidate-pairs/{candidate_pair_id}/reviews` | Append a review decision. |
| `GET` | `/candidate-pairs/{candidate_pair_id}/reviews` | Return decision history, newest first, with supersession links. |
| `GET` | `/collections/{collection_id}/exports` | List export artifacts. |
| `POST` | `/collections/{collection_id}/exports` | Create a sanitized audit export. |

Long-running import/index actions should return a job/resource ID and a status URL. Do not depend on in-process ephemeral background tasks for durable work. The exact job mechanism is selected during implementation after measuring the MVP workload.

### 5.1 Implemented V2 `/api/v1` routes (ingestion foundation)

Actual V2 routes implemented in `src/adaptivevision/visual_review/api/routes.py` (`48` passing tests):
- `GET /api/v1/healthz` — liveness, schema versions, loopback bind config (no paths);
- `POST /api/v1/collections`, `GET /api/v1/collections`, `GET /api/v1/collections/{collection_id}`;
- `POST /api/v1/collections/{collection_id}/assets` — single streaming multipart upload (client MIME ignored; canonical format validated; `25 MiB`, `10,000×10,000`, `25M` px, JPEG/PNG/WebP non-animated only; no archives);
- `GET /api/v1/collections/{collection_id}/assets` — paginated assets with `exact_duplicate_candidate` and count;
- `GET /api/v1/assets/{asset_id}` — metadata only (no `object_relpath` or local paths);
- `GET /api/v1/assets/{asset_id}/content` — single-`fd` `O_NOFOLLOW` SHA-256-verified stream (`nosniff`, `no-store`, `ETag`).

V2 error codes implemented: `COLLECTION_NOT_FOUND` (404), `ASSET_NOT_FOUND` (404), `IMPORT_LIMIT_EXCEEDED` (413), `UNSUPPORTED_MEDIA_TYPE` (415), `IMAGE_DECODE_FAILED` (422), `IMAGE_PIXEL_LIMIT_EXCEEDED` (422), `VALIDATION_ERROR` (422), `STORAGE_ERROR` (500), `ASSET_INTEGRITY_ERROR` (500), `DATABASE_ERROR` (500), `INTERNAL_ERROR` (500).

### 5.2 Implemented V3 `/api/v1` routes (read-only retrieval & index status)

Implemented in `src/adaptivevision/visual_review/api/routes.py` (`HTTP` never executes long index builds; use `indexing.cli`):
- `GET /api/v1/collections/{collection_id}/index` — `ready` / `missing` / `stale` status, deterministic `generation_id`, algorithm versions, model revision, and checkpoint digest (zero paths);
- `POST /api/v1/collections/{collection_id}/search` — exact blocked cosine + `pHash` + `dHash` + exact raw/canonical-pixel union, optional `rrf_k60_v1` display rank, explicit non-confidence `score_disclosure` (`409 INDEX_MISSING`, `409 INDEX_STALE`, `500 INDEX_CORRUPT`);
- `GET /api/v1/assets/{asset_id}/retrieval-candidates` — convenience GET returning the same validated, sanitized response.

V3 error codes added: `INDEX_MISSING` (409), `INDEX_STALE` (409), `INDEX_CORRUPT` (500), `WORKER_ERROR` (500).

### 5.3 Implemented V4 `/api/v1` routes (pairwise reviews & sanitized export)

Implemented in `src/adaptivevision/visual_review/api/routes.py` and `services/{review_service,audit_export_service}.py`:
- `POST /api/v1/reviews` — create an immutable review event (`201`) or superseding correction; idempotent replay returns `200` (`replayed: true`), mismatched payload returns `409 IDEMPOTENCY_CONFLICT`;
- `GET /api/v1/reviews/pairs/{pair_key}` — current review plus full immutable pair history (`history`);
- `GET /api/v1/collections/{collection_id}/reviews` — paginated current pair reviews (`limit` 1–200, `offset` >= 0);
- `GET /api/v1/collections/{collection_id}/review-events` — paginated immutable review events (including superseded records);
- `GET /api/v1/collections/{collection_id}/reviews/export` — deterministic sanitized JSONL (`application/x-ndjson`, `review_audit_export_v1`, manifest line + events sorted by `(pair_key, created_at, event_id)`, `X-Export-Content-Sha256` excluding `exported_at`, `X-Export-Record-Count`).

V4 error codes added: `INVALID_PAIR` (422), `CROSS_COLLECTION_PAIR` (422), `INVALID_ONTOLOGY` (422), `REVIEW_NOT_FOUND` (404), `REVIEW_SUPERSESSION_CONFLICT` (409), `IDEMPOTENCY_CONFLICT` (409). Optional `spa_dist_dir` serves built Vite SPA files while returning JSON `404` for `/api` and `/api/*`.

## 6. Error contract

Suggested stable error codes:

- `COLLECTION_NOT_FOUND`
- `ASSET_NOT_FOUND`
- `IMPORT_LIMIT_EXCEEDED`
- `UNSUPPORTED_MEDIA_TYPE`
- `IMAGE_DECODE_FAILED`
- `IMAGE_PIXEL_LIMIT_EXCEEDED`
- `RIGHTS_NOT_RESOLVED`
- `INDEX_PROFILE_UNAVAILABLE`
- `INDEX_PROVENANCE_MISMATCH`
- `INDEX_INCOMPLETE`
- `RETRIEVAL_RUN_FAILED`
- `REVIEW_VALIDATION_FAILED`
- `REVIEW_SUPERSESSION_CONFLICT`
- `EXPORT_FAILED`

Errors must not leak filesystem paths, stack traces, secret values, or raw uploaded content.

## 7. Transaction and immutability rules

- Collection creation and audit event write are one DB transaction.
- An import batch may be `queued`, `running`, `complete`, `partial`, `failed`, or `cancelled`; each transition is recorded.
- Asset metadata and file-store writes must have a recoverable two-phase pattern. A DB row must not refer to a missing asset artifact as accepted.
- An index generation is marked `complete` only when expected asset count, descriptor count, all checksums and index manifest reconcile.
- A retrieval run snapshots the index generation ID and all returned evidence rows.
- A review event and related audit event are one DB transaction.
- Export writes to a unique temporary generation, verifies all files, then atomically publishes the final export manifest.

### 7.1 SQLite persistence contract (V1 decision `VR-ADR-005`)

- **Driver:** Python standard-library `sqlite3` (`3.54.0` verified in `.venv` CPython `3.12.16`); no ORM in MVP.
- **Location & permissions:** `$DATA_ROOT/visual_review/database/visual_review.sqlite3` (strictly outside Git, non-symlink parent dir `0700`, DB and `-wal`/`-shm` files `0600`).
- **Required connection PRAGMAs:** `foreign_keys = ON`, `journal_mode = WAL`, `synchronous = FULL`, `busy_timeout = 5000`, `temp_store = MEMORY` (bounded by small temp sets) or `FILE` inside `$DATA_ROOT/visual_review/temp/`.
- **Concurrency & transactions:** single-user loopback MVP; serialize write transactions with `BEGIN IMMEDIATE` and keep transactions short (no image decoding, hashing, or subprocess calls inside a write lock).
- **Migrations:** forward-only numbered SQL files tracked by `PRAGMA user_version` (never auto-drop or silently mutate historical `ReviewEvent` rows).
- **Backup & recovery:** hot backups via SQLite Online Backup API or `VACUUM INTO` to a new timestamped file outside Git (never copy an active WAL DB with raw `cp`), paired with checksum verification before restoring.
- **Immutability enforcement:** enforce append-only `ReviewEvent` and `AuditEvent` both in repository code and via SQLite `BEFORE UPDATE`/`BEFORE DELETE` `RAISE(ABORT, ...)` triggers.

## 8. JSON and serialization

V1 verified `adaptivevision.provenance.hashing` (`normalize_json_value`, `canonical_json_bytes`, `parse_strict_json_bytes`, `sha256_bytes`, `derive_cache_key`) directly in `src/adaptivevision/provenance/hashing.py` (see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md) §3). Reuse those helpers for JSON metadata, provenance digests, and cache keys; note `sha256_bytes` is in-memory only, so V2 must add streaming chunked `sha256_file(path, chunk_size)` and `canonical_pair_key(a, b)` wrappers without modifying `hashing.py`. Keep JSON integers within IEEE-754 safe bounds (`<= 2^53 - 1`) or encode IDs as strings for UI compatibility. Never serialize Python objects with `pickle` for persistent artifacts.

## 9. Export contract

Every export includes:
- schema version;
- export creation time and collection ID;
- collection rights/source declaration;
- asset manifest with relative or opaque storage keys only;
- index generation/model/preprocessing provenance;
- retrieval runs and channel-specific evidence;
- complete append-only review history including supersession references;
- counts and checksum manifest;
- limitations stating whether any physical-unit ground truth exists.

Default export excludes absolute paths, usernames, email addresses, machine hostnames, serial numbers not explicitly designated as non-sensitive evidence, credentials and secrets.
