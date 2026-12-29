# Data Model & API Contracts — Visual Retrieval & Review

**Version:** 0.1 (proposed baseline)  
**Status:** Design only. Schemas are logical contracts; final implementation types and DB migrations are selected after V1 repository/environment inspection.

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

### ReviewEvent

- `review_event_id`, `candidate_pair_id`, `retrieval_run_id`
- `reviewer_id` (local reviewer pseudonym/identity; do not expose private user info in exports by default)
- `relation` (Product Specification §5 enum)
- `assessed_identity_level`
- `evidence_level`
- `rationale` (text with length limit)
- `evidence_refs` (validated list of local artifact/region references; no arbitrary file URLs)
- `created_at`
- `supersedes_review_event_id` (nullable)
- `supersession_reason` (required when superseding)

The database must reject an update/delete of a historical `ReviewEvent` through application code. Corrections create a new row and preserve the old one.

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

## 8. JSON and serialization

Reuse the existing `adaptivevision.provenance.hashing` canonical JSON helpers only after V1 confirms the current public API and tests. For any new canonicalization, specify UTF-8 encoding, key order, separators, numeric handling, non-finite rejection and Unicode behavior. Never serialize Python objects with `pickle` for persistent artifacts.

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
