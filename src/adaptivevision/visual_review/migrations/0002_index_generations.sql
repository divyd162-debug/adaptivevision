-- AdaptiveVision Visual Retrieval & Review — V3 immutable index generations (user_version = 2).
-- Binary FP32 embedding arrays remain strictly outside SQLite under object_store_root.
-- Generation and member records are immutable after publication; only collection_active_index
-- points mutably to the latest fully verified active generation.

CREATE TABLE index_generations (
    generation_id TEXT PRIMARY KEY CHECK (length(generation_id) = 64),
    collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE RESTRICT,
    generation_relpath TEXT NOT NULL UNIQUE CHECK (length(trim(generation_relpath)) > 0),
    manifest_sha256 TEXT NOT NULL CHECK (length(manifest_sha256) = 64),
    source_manifest_digest TEXT NOT NULL CHECK (length(source_manifest_digest) = 64),
    asset_count INTEGER NOT NULL CHECK (asset_count > 0),
    vector_dim INTEGER NOT NULL CHECK (vector_dim > 0),
    vector_dtype TEXT NOT NULL CHECK (vector_dtype = 'float32'),
    canonical_pixel_hash_version TEXT NOT NULL CHECK (length(trim(canonical_pixel_hash_version)) > 0),
    alpha_composite_policy TEXT NOT NULL CHECK (length(trim(alpha_composite_policy)) > 0),
    icc_color_policy TEXT NOT NULL CHECK (length(trim(icc_color_policy)) > 0),
    phash_version TEXT NOT NULL CHECK (length(trim(phash_version)) > 0),
    dhash_version TEXT NOT NULL CHECK (length(trim(dhash_version)) > 0),
    dinov2_model_revision TEXT NOT NULL CHECK (length(dinov2_model_revision) = 40),
    dinov2_checkpoint_sha256 TEXT NOT NULL CHECK (length(dinov2_checkpoint_sha256) = 64),
    processor_digest TEXT NOT NULL CHECK (length(processor_digest) = 64),
    rank_fusion_version TEXT NOT NULL CHECK (length(trim(rank_fusion_version)) > 0),
    code_version TEXT NOT NULL CHECK (length(trim(code_version)) > 0),
    created_at TEXT NOT NULL
) STRICT;

CREATE INDEX idx_index_generations_collection
    ON index_generations (collection_id, created_at, generation_id);

CREATE TABLE index_generation_members (
    generation_id TEXT NOT NULL REFERENCES index_generations(generation_id) ON DELETE RESTRICT,
    row_index INTEGER NOT NULL CHECK (row_index >= 0),
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    content_sha256 TEXT NOT NULL CHECK (length(content_sha256) = 64),
    canonical_pixel_sha256 TEXT NOT NULL CHECK (length(canonical_pixel_sha256) = 64),
    phash_hex TEXT NOT NULL CHECK (length(phash_hex) = 16),
    dhash_hex TEXT NOT NULL CHECK (length(dhash_hex) = 16),
    PRIMARY KEY (generation_id, asset_id),
    UNIQUE (generation_id, row_index)
) STRICT;

-- Separate mutable active pointer updated transactionally only after full verification.
CREATE TABLE collection_active_index (
    collection_id TEXT PRIMARY KEY REFERENCES collections(collection_id) ON DELETE RESTRICT,
    generation_id TEXT NOT NULL REFERENCES index_generations(generation_id) ON DELETE RESTRICT,
    activated_at TEXT NOT NULL
) STRICT;

-- Enforce immutability of published generations and members.
CREATE TRIGGER trg_index_generations_no_update
BEFORE UPDATE ON index_generations
BEGIN
    SELECT RAISE(ABORT, 'index_generations is immutable');
END;

CREATE TRIGGER trg_index_generations_no_delete
BEFORE DELETE ON index_generations
BEGIN
    SELECT RAISE(ABORT, 'index_generations is immutable');
END;

CREATE TRIGGER trg_index_generation_members_no_update
BEFORE UPDATE ON index_generation_members
BEGIN
    SELECT RAISE(ABORT, 'index_generation_members is immutable');
END;

CREATE TRIGGER trg_index_generation_members_no_delete
BEFORE DELETE ON index_generation_members
BEGIN
    SELECT RAISE(ABORT, 'index_generation_members is immutable');
END;
