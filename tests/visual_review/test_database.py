"""V2 tests for stdlib SQLite migrations, PRAGMAs, FK, triggers, and transactions."""

from __future__ import annotations

import os
import sqlite3
import stat
from pathlib import Path

import pytest

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import (
    DB_SCHEMA_VERSION,
    initialize_database,
    open_connection,
    run_migrations,
    write_transaction,
)
from adaptivevision.visual_review.errors import DatabaseError
from adaptivevision.visual_review.repositories import (
    AssetRecord,
    AssetRepository,
    CollectionRecord,
    CollectionRepository,
    ImportEventRepository,
)


def test_migration_fresh_idempotent_wal_fk_and_file_modes(
    app_config: VisualReviewAppConfig,
) -> None:
    v1 = initialize_database(app_config)
    assert v1 == 3

    # Idempotent rerun leaves schema untouched.
    v2 = initialize_database(app_config)
    assert v2 == 3

    db_mode = stat.S_IMODE(os.lstat(app_config.database_file_path).st_mode)
    dir_mode = stat.S_IMODE(os.lstat(app_config.database_file_path.parent).st_mode)
    assert db_mode == 0o600
    assert dir_mode == 0o700

    conn = open_connection(app_config)
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower() == "wal"
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {
            "collections",
            "assets",
            "import_events",
            "index_generations",
            "index_generation_members",
            "collection_active_index",
            "review_events",
            "review_pair_current",
        }.issubset(tables)
        # Ensure binary vector embeddings are NOT stored inside SQLite.
        assert "embeddings" not in tables
    finally:
        conn.close()


def test_foreign_key_enforcement_and_append_only_triggers(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    conn = open_connection(app_config)
    try:
        with pytest.raises(DatabaseError):
            with write_transaction(conn):
                ImportEventRepository(conn).append(
                    event_id="11111111-1111-4111-8111-111111111111",
                    collection_id="00000000-0000-4000-8000-000000000000",
                    asset_id=None,
                    event_type="orphan_test",
                    created_at="2026-12-29T00:00:00Z",
                    metadata={"ok": False},
                )

        cid = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        eid = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
        with write_transaction(conn):
            CollectionRepository(conn).insert(
                CollectionRecord(cid, "Test", None, DB_SCHEMA_VERSION, "2026-12-29T00:00:00Z")
            )
            ImportEventRepository(conn).append(
                event_id=eid,
                collection_id=cid,
                asset_id=None,
                event_type="collection_created",
                created_at="2026-12-29T00:00:00Z",
                metadata={"note": "created"},
            )

        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute(
                "UPDATE import_events SET event_type = 'tampered' WHERE event_id = ?", (eid,)
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("DELETE FROM import_events WHERE event_id = ?", (eid,))
    finally:
        conn.close()


def test_transaction_rollback_and_duplicate_content_records_preserved(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    conn = open_connection(app_config)
    try:
        cid = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        with write_transaction(conn):
            CollectionRepository(conn).insert(
                CollectionRecord(cid, "Dups", None, DB_SCHEMA_VERSION, "2026-12-29T00:00:00Z")
            )

        # Failed write transaction rolls back completely.
        sha = "a" * 64
        with pytest.raises(RuntimeError, match="boom"):
            with write_transaction(conn):
                AssetRepository(conn).insert(
                    AssetRecord(
                        asset_id="11111111-1111-4111-8111-111111111111",
                        collection_id=cid,
                        content_sha256=sha,
                        object_relpath=f"{cid}/originals/aa/11111111-1111-4111-8111-111111111111.png",
                        original_filename="dup.png",
                        detected_format="PNG",
                        width=8,
                        height=8,
                        file_size_bytes=123,
                        exif_orientation=None,
                        created_at="2026-12-29T00:00:01Z",
                    )
                )
                raise RuntimeError("boom")

        assert AssetRepository(conn).count_by_sha256(collection_id=cid, content_sha256=sha) == 0

        # Two assets with identical SHA-256 remain distinct auditable rows.
        for idx in ("1", "2"):
            aid = f"{idx}1111111-1111-4111-8111-111111111111"
            with write_transaction(conn):
                AssetRepository(conn).insert(
                    AssetRecord(
                        asset_id=aid,
                        collection_id=cid,
                        content_sha256=sha,
                        object_relpath=f"{cid}/originals/aa/{aid}.png",
                        original_filename=f"dup_{idx}.png",
                        detected_format="PNG",
                        width=8,
                        height=8,
                        file_size_bytes=123,
                        exif_orientation=None,
                        created_at=f"2026-12-29T00:00:0{idx}Z",
                    )
                )

        rows, total = AssetRepository(conn).list_by_collection(
            collection_id=cid, limit=10, offset=0
        )
        assert total == 2
        assert [dup for _, dup in rows] == [1, 1]
    finally:
        conn.close()


def test_migration_rejects_newer_schema_and_rolls_back_failed_migration(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    initialize_database(app_config)
    bad_dir = tmp_path / "bad_migrations"
    bad_dir.mkdir()
    (bad_dir / "0001_initial.sql").write_text("SELECT 1;\n", encoding="utf-8")
    (bad_dir / "0002_index_generations.sql").write_text("SELECT 1;\n", encoding="utf-8")
    (bad_dir / "0003_pairwise_reviews.sql").write_text("SELECT 1;\n", encoding="utf-8")
    (bad_dir / "0004_broken.sql").write_text(
        "CREATE TABLE temp_ok (id INTEGER PRIMARY KEY) STRICT;\nTHIS IS INVALID SQL;\n",
        encoding="utf-8",
    )

    conn = open_connection(app_config)
    try:
        with pytest.raises(DatabaseError, match="migration 4 failed"):
            run_migrations(conn, migrations_dir=bad_dir)
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
        assert (
            conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='temp_ok'"
            ).fetchone()
            is None
        )

        # Simulate newer schema version -> fail closed.
        conn.execute("PRAGMA user_version = 99")
        with pytest.raises(DatabaseError, match="newer than supported"):
            run_migrations(conn)
    finally:
        conn.close()
