-- AdaptiveVision Visual Retrieval & Review — initial schema (V2, user_version = 1).
-- Scope: collections, immutable original-image assets, and append-only import events.
-- Explicitly excludes embedding vectors and pairwise review-decision tables (later milestones).

CREATE TABLE collections (
    collection_id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0 AND length(name) <= 200),
    description TEXT CHECK (description IS NULL OR length(description) <= 2000),
    schema_version TEXT NOT NULL DEFAULT 'visual_review_db_v1'
        CHECK (length(trim(schema_version)) > 0),
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE assets (
    asset_id TEXT PRIMARY KEY,
    collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE RESTRICT,
    content_sha256 TEXT NOT NULL CHECK (length(content_sha256) = 64),
    object_relpath TEXT NOT NULL UNIQUE CHECK (length(trim(object_relpath)) > 0),
    original_filename TEXT NOT NULL CHECK (length(original_filename) <= 255),
    detected_format TEXT NOT NULL CHECK (detected_format IN ('JPEG', 'PNG', 'WEBP')),
    width INTEGER NOT NULL CHECK (width > 0),
    height INTEGER NOT NULL CHECK (height > 0),
    file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes > 0),
    exif_orientation INTEGER
        CHECK (exif_orientation IS NULL OR (exif_orientation >= 1 AND exif_orientation <= 8)),
    created_at TEXT NOT NULL
) STRICT;

CREATE INDEX idx_assets_collection_created
    ON assets (collection_id, created_at, asset_id);

CREATE INDEX idx_assets_collection_sha256
    ON assets (collection_id, content_sha256);

CREATE TABLE import_events (
    event_id TEXT PRIMARY KEY,
    collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE RESTRICT,
    asset_id TEXT REFERENCES assets(asset_id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0 AND length(event_type) <= 64),
    created_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL
) STRICT;

CREATE INDEX idx_import_events_collection_created
    ON import_events (collection_id, created_at, event_id);

-- Append-only guard for import_events (protects against accidental updates/deletes;
-- does not prevent tampering by a local OS administrator with direct DB file access).
CREATE TRIGGER trg_import_events_no_update
BEFORE UPDATE ON import_events
BEGIN
    SELECT RAISE(ABORT, 'import_events is append-only');
END;

CREATE TRIGGER trg_import_events_no_delete
BEFORE DELETE ON import_events
BEGIN
    SELECT RAISE(ABORT, 'import_events is append-only');
END;
