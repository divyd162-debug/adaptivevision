"""Parameterized SQLite repository for immutable original-image assets."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from adaptivevision.visual_review.errors import DatabaseError


@dataclass(frozen=True)
class AssetRecord:
    asset_id: str
    collection_id: str
    content_sha256: str
    object_relpath: str
    original_filename: str
    detected_format: str
    width: int
    height: int
    file_size_bytes: int
    exif_orientation: int | None
    created_at: str


def _row_to_record(row: sqlite3.Row) -> AssetRecord:
    return AssetRecord(
        asset_id=str(row["asset_id"]),
        collection_id=str(row["collection_id"]),
        content_sha256=str(row["content_sha256"]),
        object_relpath=str(row["object_relpath"]),
        original_filename=str(row["original_filename"]),
        detected_format=str(row["detected_format"]),
        width=int(row["width"]),
        height=int(row["height"]),
        file_size_bytes=int(row["file_size_bytes"]),
        exif_orientation=(
            None if row["exif_orientation"] is None else int(row["exif_orientation"])
        ),
        created_at=str(row["created_at"]),
    )


class AssetRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def insert(self, record: AssetRecord) -> AssetRecord:
        try:
            self._conn.execute(
                """
                INSERT INTO assets (
                    asset_id, collection_id, content_sha256, object_relpath,
                    original_filename, detected_format, width, height,
                    file_size_bytes, exif_orientation, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.asset_id,
                    record.collection_id,
                    record.content_sha256,
                    record.object_relpath,
                    record.original_filename,
                    record.detected_format,
                    record.width,
                    record.height,
                    record.file_size_bytes,
                    record.exif_orientation,
                    record.created_at,
                ),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to persist asset record") from exc
        return record

    def get(self, asset_id: str) -> AssetRecord | None:
        try:
            row = self._conn.execute(
                """
                SELECT asset_id, collection_id, content_sha256, object_relpath,
                       original_filename, detected_format, width, height,
                       file_size_bytes, exif_orientation, created_at
                FROM assets
                WHERE asset_id = ?
                """,
                (asset_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query asset") from exc
        return None if row is None else _row_to_record(row)

    def count_by_sha256(self, *, collection_id: str, content_sha256: str) -> int:
        try:
            row = self._conn.execute(
                """
                SELECT COUNT(*) FROM assets
                WHERE collection_id = ? AND content_sha256 = ?
                """,
                (collection_id, content_sha256),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to count duplicate candidates") from exc
        return int(row[0]) if row is not None else 0

    def list_by_collection(
        self, *, collection_id: str, limit: int, offset: int
    ) -> tuple[list[tuple[AssetRecord, int]], int]:
        """Return (asset, exact_duplicate_candidate_count_excluding_self) rows + total."""
        try:
            total_row = self._conn.execute(
                "SELECT COUNT(*) FROM assets WHERE collection_id = ?",
                (collection_id,),
            ).fetchone()
            total = int(total_row[0]) if total_row is not None else 0
            rows = self._conn.execute(
                """
                SELECT a.asset_id, a.collection_id, a.content_sha256, a.object_relpath,
                       a.original_filename, a.detected_format, a.width, a.height,
                       a.file_size_bytes, a.exif_orientation, a.created_at,
                       (
                           SELECT COUNT(*) - 1
                           FROM assets d
                           WHERE d.collection_id = a.collection_id
                             AND d.content_sha256 = a.content_sha256
                       ) AS dup_count
                FROM assets a
                WHERE a.collection_id = ?
                ORDER BY a.created_at ASC, a.asset_id ASC
                LIMIT ? OFFSET ?
                """,
                (collection_id, limit, offset),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to list collection assets") from exc
        return [(_row_to_record(r), max(0, int(r["dup_count"]))) for r in rows], total
