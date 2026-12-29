"""V2 tests for streaming hashing, immutable atomic storage, and DB/FS recovery."""

from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

import pytest

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database, open_connection
from adaptivevision.visual_review.errors import (
    AssetIntegrityError,
    DatabaseError,
    FileTooLargeError,
    StorageError,
)
from adaptivevision.visual_review.repositories import AssetRepository, ImportEventRepository
from adaptivevision.visual_review.services import CollectionService, IngestionService
from adaptivevision.visual_review.storage import ImmutableImageStore

from conftest import make_config_dict, make_image_bytes


def _leftover_tmp(app_config: VisualReviewAppConfig) -> list[Path]:
    if not app_config.temp_root_path.exists():
        return []
    return list(app_config.temp_root_path.iterdir())


def test_copy_only_ingest_preserves_source_and_matches_independent_sha256(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="Synthetic")
    img_bytes = make_image_bytes("PNG", size=(24, 24), color=(12, 34, 56))
    src = tmp_path / "source_original.png"
    src.write_bytes(img_bytes)
    expected_sha = hashlib.sha256(img_bytes).hexdigest()

    ingestion = IngestionService(app_config)
    info = ingestion.ingest_local_file(collection_id=col.collection_id, source_path=src)

    assert info.asset.content_sha256 == expected_sha
    assert info.asset.file_size_bytes == len(img_bytes)
    assert info.exact_duplicate_candidate_count == 0
    assert src.read_bytes() == img_bytes
    assert _leftover_tmp(app_config) == []

    stored_path = app_config.object_store_path / info.asset.object_relpath
    assert stored_path.is_file()
    assert stored_path.read_bytes() == img_bytes
    assert stat.S_IMODE(os.lstat(stored_path).st_mode) == 0o600
    assert stat.S_IMODE(os.lstat(stored_path.parent).st_mode) == 0o700

    # Retrieve verified stream matches byte-for-byte.
    _, media_type, handle = ingestion.open_asset_content(info.asset.asset_id)
    assert media_type == "image/png"
    assert b"".join(handle.iter_chunks()) == img_bytes


def test_two_identical_imports_create_two_auditable_records(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="DupCheck")
    data = make_image_bytes("JPEG", size=(20, 20))

    ingestion = IngestionService(app_config)
    first = ingestion.ingest_stream(
        collection_id=col.collection_id,
        chunks=iter([data[:50], data[50:]]),
        original_filename="copy1.jpg",
    )
    second = ingestion.ingest_stream(
        collection_id=col.collection_id,
        chunks=iter([data]),
        original_filename="copy2.jpg",
    )

    assert first.asset.asset_id != second.asset.asset_id
    assert first.asset.content_sha256 == second.asset.content_sha256
    assert first.asset.object_relpath != second.asset.object_relpath
    assert second.exact_duplicate_candidate_count == 1

    items, total = ingestion.list_assets(collection_id=col.collection_id)
    assert total == 2
    assert [i.exact_duplicate_candidate_count for i in items] == [1, 1]

    conn = open_connection(app_config)
    try:
        events = ImportEventRepository(conn).list_by_collection(col.collection_id)
        types = [e.event_type for e in events]
        assert types == ["collection_created", "asset_imported", "asset_imported"]
    finally:
        conn.close()


def test_streaming_byte_limit_enforced_and_cleans_staging(tmp_path: Path) -> None:
    from adaptivevision.visual_review.config import load_visual_review_config

    cfg = load_visual_review_config(
        make_config_dict(tmp_path / "vr_small", max_file_bytes=120)
    )
    initialize_database(cfg)
    col = CollectionService(cfg).create_collection(name="Small")
    data = make_image_bytes("PNG", size=(64, 64))
    assert len(data) > 120

    with pytest.raises(FileTooLargeError):
        IngestionService(cfg).ingest_stream(
            collection_id=col.collection_id,
            chunks=iter([data[:120], data[120:]]),
            original_filename="too_big.png",
        )
    assert _leftover_tmp(cfg) == []


def test_destination_collision_mismatch_and_symlink_escape_rejected(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    store = ImmutableImageStore(
        data_root=app_config.data_root_path,
        object_store_root=app_config.object_store_path,
        temp_root=app_config.temp_root_path,
    )
    cid = "11111111-1111-4111-8111-111111111111"
    aid = "22222222-2222-4222-8222-222222222222"
    payload = make_image_bytes("PNG")
    staged = store.stream_to_staging(iter([payload]), max_file_bytes=1024 * 1024)
    dest_dir = app_config.object_store_path / cid / "originals" / staged.content_sha256[:2]
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{aid}.png"
    dest.write_bytes(b"different-existing-bytes")

    with pytest.raises(StorageError, match="collision"):
        store.promote_immutable(
            staged, collection_id=cid, asset_id=aid, canonical_ext=".png"
        )
    # Pre-existing file must remain untouched!
    assert dest.read_bytes() == b"different-existing-bytes"
    store.discard_staging(staged)

    # Path traversal & symlink rejection on retrieval.
    with pytest.raises(AssetIntegrityError):
        store.open_verified_content("../escape.png", expected_sha256="a" * 64, expected_size=10)

    outside = tmp_path / "outside.png"
    outside.write_bytes(payload)
    link_name = f"{cid}/originals/aa/symlink.png"
    link_path = app_config.object_store_path / link_name
    link_path.parent.mkdir(parents=True, exist_ok=True)
    link_path.symlink_to(outside)
    with pytest.raises(AssetIntegrityError, match="symlink"):
        store.open_verified_content(
            link_name,
            expected_sha256=hashlib.sha256(payload).hexdigest(),
            expected_size=len(payload),
        )


def test_storage_failure_leaves_no_db_row_and_db_failure_cleans_new_object(
    app_config: VisualReviewAppConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="Recovery")
    ingestion = IngestionService(app_config)
    data = make_image_bytes("PNG")

    # 1. Storage promotion fails -> zero DB rows, zero temp files.
    def fail_promote(*args: object, **kwargs: object) -> object:
        raise StorageError("simulated promotion error")

    monkeypatch.setattr(ingestion.store, "promote_immutable", fail_promote)
    with pytest.raises(StorageError, match="promotion error"):
        ingestion.ingest_stream(
            collection_id=col.collection_id,
            chunks=iter([data]),
            original_filename="a.png",
        )
    monkeypatch.undo()

    _, total = ingestion.list_assets(collection_id=col.collection_id)
    assert total == 0
    assert _leftover_tmp(app_config) == []

    # 2. DB insert fails after promotion -> newly created object cleaned up.
    def fail_insert(self: object, record: object) -> object:
        raise DatabaseError("simulated db insert failure")

    monkeypatch.setattr(AssetRepository, "insert", fail_insert)
    with pytest.raises(DatabaseError, match="db insert failure"):
        ingestion.ingest_stream(
            collection_id=col.collection_id,
            chunks=iter([data]),
            original_filename="b.png",
        )
    monkeypatch.undo()

    _, total_after = ingestion.list_assets(collection_id=col.collection_id)
    assert total_after == 0
    remaining_objects = [
        p for p in app_config.object_store_path.rglob("*") if p.is_file()
    ]
    assert remaining_objects == []
    assert _leftover_tmp(app_config) == []


def test_content_retrieval_rejects_corrupted_stored_object(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="Corrupt")
    ingestion = IngestionService(app_config)
    info = ingestion.ingest_stream(
        collection_id=col.collection_id,
        chunks=iter([make_image_bytes("PNG")]),
        original_filename="ok.png",
    )
    stored = app_config.object_store_path / info.asset.object_relpath
    raw = bytearray(stored.read_bytes())
    raw[-1] ^= 0xFF
    stored.write_bytes(bytes(raw))

    with pytest.raises(AssetIntegrityError, match="checksum"):
        ingestion.open_asset_content(info.asset.asset_id)
