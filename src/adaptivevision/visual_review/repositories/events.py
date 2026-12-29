"""Append-only SQLite repository for import events (uses S1 canonical JSON)."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from adaptivevision.provenance.hashing import canonical_json_bytes
from adaptivevision.visual_review.errors import DatabaseError


@dataclass(frozen=True)
class ImportEventRecord:
    event_id: str
    collection_id: str
    asset_id: str | None
    event_type: str
    created_at: str
    metadata_json: str


def _row_to_record(row: sqlite3.Row) -> ImportEventRecord:
    return ImportEventRecord(
        event_id=str(row["event_id"]),
        collection_id=str(row["collection_id"]),
        asset_id=None if row["asset_id"] is None else str(row["asset_id"]),
        event_type=str(row["event_type"]),
        created_at=str(row["created_at"]),
        metadata_json=str(row["metadata_json"]),
    )


class ImportEventRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def append(
        self,
        *,
        event_id: str,
        collection_id: str,
        asset_id: str | None,
        event_type: str,
        created_at: str,
        metadata: Mapping[str, Any],
    ) -> ImportEventRecord:
        try:
            canonical = canonical_json_bytes(metadata).decode("utf-8")
        except ValueError as exc:
            raise DatabaseError("import event metadata is not valid canonical JSON") from exc

        try:
            self._conn.execute(
                """
                INSERT INTO import_events (
                    event_id, collection_id, asset_id, event_type, created_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (event_id, collection_id, asset_id, event_type, created_at, canonical),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to append import event") from exc

        return ImportEventRecord(
            event_id=event_id,
            collection_id=collection_id,
            asset_id=asset_id,
            event_type=event_type,
            created_at=created_at,
            metadata_json=canonical,
        )

    def list_by_collection(self, collection_id: str) -> list[ImportEventRecord]:
        try:
            rows = self._conn.execute(
                """
                SELECT event_id, collection_id, asset_id, event_type, created_at, metadata_json
                FROM import_events
                WHERE collection_id = ?
                ORDER BY created_at ASC, event_id ASC
                """,
                (collection_id,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query import events") from exc
        return [_row_to_record(r) for r in rows]
