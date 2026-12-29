"""Parameterized SQLite repository for collections."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from adaptivevision.visual_review.errors import DatabaseError


@dataclass(frozen=True)
class CollectionRecord:
    collection_id: str
    name: str
    description: str | None
    schema_version: str
    created_at: str


def _row_to_record(row: sqlite3.Row) -> CollectionRecord:
    return CollectionRecord(
        collection_id=str(row["collection_id"]),
        name=str(row["name"]),
        description=None if row["description"] is None else str(row["description"]),
        schema_version=str(row["schema_version"]),
        created_at=str(row["created_at"]),
    )


class CollectionRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def insert(self, record: CollectionRecord) -> CollectionRecord:
        try:
            self._conn.execute(
                """
                INSERT INTO collections (
                    collection_id, name, description, schema_version, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    record.collection_id,
                    record.name,
                    record.description,
                    record.schema_version,
                    record.created_at,
                ),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to persist collection") from exc
        return record

    def get(self, collection_id: str) -> CollectionRecord | None:
        try:
            row = self._conn.execute(
                """
                SELECT collection_id, name, description, schema_version, created_at
                FROM collections
                WHERE collection_id = ?
                """,
                (collection_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query collection") from exc
        return None if row is None else _row_to_record(row)

    def list_paginated(self, *, limit: int, offset: int) -> tuple[list[CollectionRecord], int]:
        try:
            total_row = self._conn.execute("SELECT COUNT(*) FROM collections").fetchone()
            total = int(total_row[0]) if total_row is not None else 0
            rows = self._conn.execute(
                """
                SELECT collection_id, name, description, schema_version, created_at
                FROM collections
                ORDER BY created_at ASC, collection_id ASC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to list collections") from exc
        return [_row_to_record(r) for r in rows], total
