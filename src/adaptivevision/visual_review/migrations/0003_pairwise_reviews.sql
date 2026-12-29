-- AdaptiveVision Visual Retrieval & Review — V4 pairwise human reviews (user_version = 3).
-- Implements VR-ADR-018 four-dimension structured ontology, append-only review_events,
-- and separate mutable review_pair_current projection updated transactionally.

CREATE TABLE review_events (
    event_id TEXT PRIMARY KEY CHECK (length(event_id) = 36),
    collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE RESTRICT,
    pair_key TEXT NOT NULL CHECK (length(pair_key) = 64),
    asset_id_a TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    asset_id_b TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    presented_query_asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    presented_candidate_asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    index_generation_id TEXT REFERENCES index_generations(generation_id) ON DELETE RESTRICT,
    retrieval_source TEXT NOT NULL CHECK (retrieval_source IN ('retrieval', 'manual')),
    retrieval_snapshot_json TEXT,
    physical_unit_relationship TEXT NOT NULL
        CHECK (physical_unit_relationship IN ('same', 'different', 'unknown')),
    product_model_relationship TEXT NOT NULL
        CHECK (product_model_relationship IN ('same', 'different', 'unknown')),
    visual_relationship TEXT NOT NULL
        CHECK (visual_relationship IN ('similar', 'not_similar', 'unknown')),
    assessment_quality TEXT NOT NULL
        CHECK (assessment_quality IN ('sufficient', 'insufficient_image_quality')),
    evidence_codes_json TEXT NOT NULL,
    evidence_note TEXT CHECK (evidence_note IS NULL OR length(evidence_note) <= 1000),
    rationale TEXT CHECK (rationale IS NULL OR length(rationale) <= 4000),
    reviewer_label TEXT CHECK (reviewer_label IS NULL OR length(reviewer_label) <= 100),
    supersedes_event_id TEXT REFERENCES review_events(event_id) ON DELETE RESTRICT,
    idempotency_key TEXT UNIQUE CHECK (idempotency_key IS NULL OR (length(trim(idempotency_key)) > 0 AND length(idempotency_key) <= 128)),
    request_payload_digest TEXT NOT NULL CHECK (length(request_payload_digest) = 64),
    schema_version TEXT NOT NULL DEFAULT 'review_event_v1'
        CHECK (length(trim(schema_version)) > 0),
    created_at TEXT NOT NULL,
    CHECK (asset_id_a < asset_id_b),
    CHECK (presented_query_asset_id != presented_candidate_asset_id),
    CHECK (
        (presented_query_asset_id = asset_id_a AND presented_candidate_asset_id = asset_id_b)
        OR (presented_query_asset_id = asset_id_b AND presented_candidate_asset_id = asset_id_a)
    ),
    CHECK (
        (assessment_quality = 'insufficient_image_quality'
            AND physical_unit_relationship = 'unknown'
            AND product_model_relationship = 'unknown'
            AND visual_relationship = 'unknown')
        OR assessment_quality = 'sufficient'
    ),
    CHECK (NOT (physical_unit_relationship = 'same' AND product_model_relationship = 'different'))
) STRICT;

CREATE INDEX idx_review_events_pair_created
    ON review_events (pair_key, created_at, event_id);

CREATE INDEX idx_review_events_collection_created
    ON review_events (collection_id, created_at, event_id);

CREATE TABLE review_pair_current (
    pair_key TEXT PRIMARY KEY CHECK (length(pair_key) = 64),
    collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE RESTRICT,
    asset_id_a TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    asset_id_b TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    current_event_id TEXT NOT NULL UNIQUE REFERENCES review_events(event_id) ON DELETE RESTRICT,
    updated_at TEXT NOT NULL,
    CHECK (asset_id_a < asset_id_b)
) STRICT;

CREATE INDEX idx_review_pair_current_collection
    ON review_pair_current (collection_id, updated_at, pair_key);

-- Append-only guards on review_events (protects against accidental UPDATE/DELETE;
-- does not prevent tampering by a local OS administrator with direct DB file access).
CREATE TRIGGER trg_review_events_no_update
BEFORE UPDATE ON review_events
BEGIN
    SELECT RAISE(ABORT, 'review_events is append-only');
END;

CREATE TRIGGER trg_review_events_no_delete
BEFORE DELETE ON review_events
BEGIN
    SELECT RAISE(ABORT, 'review_events is append-only');
END;
