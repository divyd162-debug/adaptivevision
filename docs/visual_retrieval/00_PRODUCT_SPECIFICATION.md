# Product Specification — AdaptiveVision Visual Retrieval & Review

**Version:** 0.2 (V4-reconciled `VR-ADR-018` baseline; see [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md))

**Date:** 29 December 2026

**Status:** Product specification reconciled with the implemented `V2`–`V4` local-first MVP (`V0`–`V4` complete locally, not pushed). `V5` has **not** started and requires separate authorization.

## 1. Product summary

AdaptiveVision Visual Retrieval & Review is a local-first, software-only tool for inspecting an image collection, retrieving visually similar candidate pairs, and recording structured human review decisions with provenance.

Its purpose is to reduce the manual effort required to find potentially related images while preserving a clear boundary between **similarity** and **identity**. The system returns candidates with independent retrieval evidence (exact hashes, perceptual hashes and visual embeddings). A reviewer decides what the relationship means. The system records that decision, its rationale, evidence references, reviewer and time.

The application is a retrieval and decision-support system. It is not an autonomous deduplication or physical-object recognition system.

### Product promise

> Given an imported image collection, produce reproducible, explainable candidate lists and an auditable review workflow—without silently equating visual similarity, product-model equivalence, and physical-unit identity.

## 2. Problem and users

### Primary problem

Industrial and product image collections often contain repeated views, near-duplicate captures, similar products, shared templates, background changes, lighting changes and distinct physical units that look alike. Manual pair discovery is expensive. Simple perceptual hashes can collapse visually repetitive templates; global embeddings can retrieve semantically or categorically similar images without proving instance identity.

The application must help a reviewer inspect plausible candidates, not replace the reviewer.

### Intended users

- A single researcher, engineer or small review team organizing a licensed image collection.
- A reviewer who needs to decide whether two images show the same capture, the same product model, the same physical unit, different items, or insufficient evidence.
- A project owner who needs reproducible retrieval runs, review history, and exportable audit records.

The first release is single-user/local-first. Multi-tenant collaboration, operator identity management and production deployment are later concerns.

## 3. Goals

1. Import images safely and build a provenance-aware inventory.
2. Identify exact byte duplicates and canonical decoded-pixel duplicates deterministically.
3. Generate separate candidate lists from pHash, dHash and DINOv2-small global descriptors.
4. Preserve per-method scores/ranks and disclose the retrieval channel; do not expose an uncalibrated score as an identity probability.
5. Provide a human review interface with explicit relation labels, abstention, rationale and evidence links.
6. Maintain an append-only review and audit history.
7. Export inventories, candidate pairs, retrieval evidence and review records in machine-readable form.
8. Make all dataset/model/index provenance reproducible and keep large artifacts outside Git.

## 4. Non-goals

The first release will not:

- Automatically merge, delete, overwrite or suppress source images based on similarity.
- Claim that two images depict the same serial-numbered or physical specimen unless there is explicit, reviewable evidence and an authorized validation protocol.
- Treat product/SKU/model equivalence as physical-unit identity.
- Treat TWIN's released row labels as independently verified serial-level ground truth.
- Treat VisA labels, VisA similarity geometry or the 1,602-pair v3 packet as physical-instance identity ground truth.
- Resume the original PatchCore controlled-memory experiment or stages S4–S14.
- Train or fine-tune a vision model in the MVP.
- Require FAISS, a hosted vector database, a paid API or a third-party LLM.
- Provide production multi-user security or remote-hosted customer-data storage in the MVP.

## 5. Relationship ontology (core product contract — `VR-ADR-018`)

> **V4 reconciliation (`VR-ADR-018`, 29 December 2026):** The earlier flat single-enum draft (which mixed deterministic file hashes with human product-model/physical-unit judgments and overloaded `different`) has been superseded by the four-dimension structured ontology below. Deterministic exact-byte and canonical decoded-pixel matches remain **retrieval evidence** in the snapshot (`retrieval_source = "retrieval"`); they are never silently inferred to be physical-unit identity.

Every immutable pairwise review event (`review_event_v1`) stores one canonical unordered asset pair (`pair_key`) with all four explicit dimensions:

| Dimension | Allowed enum values | Meaning |
|---|---|---|
| `assessment_quality` | `sufficient`, `insufficient_image_quality` | Whether the two images permit a meaningful visual comparison. |
| `physical_unit_relationship` | `same`, `different`, `unknown` | Whether both images depict the same individual physical unit. |
| `product_model_relationship` | `same`, `different`, `unknown` | Whether both images depict the same product model/type, independent of physical unit. |
| `visual_relationship` | `similar`, `not_similar`, `unknown` | Reviewer's assessment of visual resemblance (never proof of physical identity). |

### Controlled evidence codes

Reviewers select zero or more controlled codes (plus an optional `evidence_note` up to 1,000 chars and `rationale` up to 4,000 chars):

- `distinct_serial_or_identifier`
- `distinct_physical_markings`
- `unique_damage_or_wear`
- `viewpoint_consistency`
- `manufacturing_detail`
- `packaging_or_label_evidence`
- `insufficient_reference_evidence`
- `other`

No single evidence code automatically proves physical identity; the reviewer must explain the concrete observation in `rationale`.

### Required semantic rules

1. All four dimensions are explicitly persisted and validated on every API request and constrained in SQLite (`0003_pairwise_reviews.sql`).
2. `unknown` is always a valid outcome; reviewers are never forced to guess and forms never default to `same`.
3. `assessment_quality = insufficient_image_quality` requires `physical_unit_relationship = unknown`, `product_model_relationship = unknown`, and `visual_relationship = unknown`.
4. `physical_unit_relationship = same` requires `assessment_quality = sufficient`, a non-empty `rationale`, and at least one supporting evidence code (excluding `insufficient_reference_evidence`).
5. `physical_unit_relationship = different` requires `assessment_quality = sufficient` and a non-empty `rationale`.
6. `product_model_relationship = same` or `different` requires `assessment_quality = sufficient` and a non-empty `rationale`.
7. `physical_unit_relationship = same` cannot be combined with `product_model_relationship = different`.
8. **Derived display descriptions (UI only, not separate DB enums):**
   - `physical_unit_relationship = different` + `product_model_relationship = same` → **same product model, different physical units**;
   - `visual_relationship = similar` + both identity dimensions `unknown` → **visually similar only**.
9. Never infer `physical_unit_relationship` from raw-byte equality, decoded-pixel equality, `pHash`, `dHash`, `DINOv2` cosine similarity, or `RRF` rank.
10. A `same` physical-unit decision is an auditable **human review assertion**, not automatically verified scientific ground truth.

Each event also records `presented_query_asset_id`, `presented_candidate_asset_id`, `index_generation_id` (where available), `retrieval_source` (`retrieval` or `manual`), validated `retrieval_snapshot`, optional unverified `reviewer_label` (no authentication in V4), `supersedes_event_id`, `idempotency_key` (server-side only; excluded from exports), `schema_version`, and `created_at`.

### Transitivity and grouping

Pairwise assertions must not be automatically converted into transitive clusters. For example, `A` and `B` sharing a product model while `B` and `C` share a product model does not prove `A` and `C` depict the same physical unit. The MVP records pairwise events only. Any future group/cluster operation must be a separate feature with explicit relation type, conflict detection, reviewer confirmation and rollback history.

## 6. Core user workflows

### W1 — Create a collection

1. User creates a named collection and records its source/rights declaration.
2. User imports a folder of supported image files or a prepared manifest.
3. Importer validates file type, size, dimensions, decodeability and path safety.
4. System assigns stable asset IDs, records source paths relative to the import root, computes byte hashes and canonical decode metadata, and stores immutable originals outside Git.
5. Import report lists accepted, duplicate, rejected and unsupported assets with reasons.

### W2 — Build or refresh an index

1. User chooses the pinned visual feature profile and retrieval channels.
2. System creates an index generation tied to collection manifest, model revision, preprocessing version, software environment and execution backend.
3. Exact and decoded-pixel duplicate groups are generated deterministically.
4. pHash/dHash and DINOv2 descriptor candidates are generated independently.
5. Every candidate points back to its asset IDs and retrieval evidence. Any incomplete or failed item is visible; no silent partial index is marked complete.

### W3 — Review candidates

1. Reviewer opens the candidate queue and sees both images, metadata and independent evidence panels.
2. Reviewer chooses a relationship label and assessed identity level.
3. Required evidence/rationale validation is performed before saving.
4. The decision is appended as a new review event. Previous decisions remain immutable.
5. Reviewer may supersede a decision by creating a new event that references the prior event; history is never overwritten.

### W4 — Export an audit package

Export the collection manifest, index manifest, candidate evidence, decision history, and validation summary. Exports must state the identity labels' provenance and must not describe model scores as calibrated confidence unless a future calibration protocol validates that claim.

## 7. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Create, list and archive collections without deleting their source assets. | P0 |
| FR-02 | Import JPEG, PNG and WebP images with file-size/pixel-count limits and fail-closed decoding. | P0 |
| FR-03 | Generate stable asset IDs and SHA-256 original-byte digests. | P0 |
| FR-04 | Detect exact byte and canonical decoded-pixel duplicates. | P0 |
| FR-05 | Generate pHash and dHash candidate evidence, separately. | P0 |
| FR-06 | Generate DINOv2-small global CLS embeddings using a pinned model/preprocessor profile. | P0 |
| FR-07 | Search by image or choose an asset and retrieve Top-K candidates per enabled channel. | P0 |
| FR-08 | Persist index generation metadata and candidate-level provenance. | P0 |
| FR-09 | Record reviewer decisions using the relationship ontology and rationale rules. | P0 |
| FR-10 | Append-only corrections/superseding decisions and immutable audit history. | P0 |
| FR-11 | Export CSV/JSON audit artifacts and a human-readable review summary. | P1 |
| FR-12 | Show thumbnail, source metadata, score/rank by channel, and retrieval-run provenance. | P0 |
| FR-13 | Record failures and incomplete processing per asset; no false `complete` status. | P0 |
| FR-14 | Optional crop/region annotation for reviewer evidence. | P2 |
| FR-15 | Multi-user review assignments and conflict adjudication. | P2 |

## 8. Non-functional requirements

- **Reproducibility:** stable asset IDs, explicit canonicalization, immutable feature profile, deterministic candidate ordering and manifest hashes.
- **Safety:** source assets immutable; no automatic merge/delete; fail-closed import and cache behavior.
- **Auditability:** every retrieval result and human decision can be traced to the exact index generation and asset versions.
- **Privacy:** local-first storage; no image upload to external services; redact local absolute paths from exported/public reports by default.
- **Usability:** reviewer sees why a candidate appeared (method, rank, raw score/distance), not a misleading single confidence number.
- **Resource awareness:** batch/stream processing; do not load all images into RAM; measure performance on the actual Mac before selecting concurrency or index technology.

## 9. Success definition for MVP

MVP success is an engineering outcome, not a scientific identity-accuracy claim:
- a user can import a licensed fixture collection, build a complete index, inspect multi-channel candidates, record and supersede human decisions, and export a verifiable audit package;
- core data invariants and fail-closed conditions pass automated tests;
- retrieval metrics are reported only on an appropriately labelled pair set, with source and construct limitations stated;
- no image is auto-merged or deleted;
- no claim of automatic physical-unit identity is made.

## 10. Terminology guardrails

Use **candidate**, **retrieval evidence**, **similarity**, **review decision**, **product-model relation**, and **physical-unit relation** precisely. Avoid **identity confidence**, **same object detector**, **auto-deduplication**, or **verified physical match** unless independently validated by a separately approved study.
