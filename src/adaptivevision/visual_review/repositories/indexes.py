"""Parameterized SQLite repository for immutable index generations and active pointers."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

from adaptivevision.visual_review.errors import DatabaseError


@dataclass(frozen=True)
class IndexGenerationRecord:
    generation_id: str
    collection_id: str
    generation_relpath: str
    manifest_sha256: str
    source_manifest_digest: str
    asset_count: int
    vector_dim: int
    vector_dtype: str
    canonical_pixel_hash_version: str
    alpha_composite_policy: str
    icc_color_policy: str
    phash_version: str
    dhash_version: str
    dinov2_model_revision: str
    dinov2_checkpoint_sha256: str
    processor_digest: str
    rank_fusion_version: str
    code_version: str
    created_at: str


@dataclass(frozen=True)
class IndexMemberRecord:
    generation_id: str
    row_index: int
    asset_id: str
    content_sha256: str
    canonical_pixel_sha256: str
    phash_hex: str
    dhash_hex: str


def _row_to_generation(row: sqlite3.Row) -> IndexGenerationRecord:
    return IndexGenerationRecord(
        generation_id=str(row["generation_id"]),
        collection_id=str(row["collection_id"]),
        generation_relpath=str(row["generation_relpath"]),
        manifest_sha256=str(row["manifest_sha256"]),
        source_manifest_digest=str(row["source_manifest_digest"]),
        asset_count=int(row["asset_count"]),
        vector_dim=int(row["vector_dim"]),
        vector_dtype=str(row["vector_dtype"]),
        canonical_pixel_hash_version=str(row["canonical_pixel_hash_version"]),
        alpha_composite_policy=str(row["alpha_composite_policy"]),
        icc_color_policy=str(row["icc_color_policy"]),
        phash_version=str(row["phash_version"]),
        dhash_version=str(row["dhash_version"]),
        dinov2_model_revision=str(row["dinov2_model_revision"]),
        dinov2_checkpoint_sha256=str(row["dinov2_checkpoint_sha256"]),
        processor_digest=str(row["processor_digest"]),
        rank_fusion_version=str(row["rank_fusion_version"]),
        code_version=str(row["code_version"]),
        created_at=str(row["created_at"]),
    )


def _row_to_member(row: sqlite3.Row) -> IndexMemberRecord:
    return IndexMemberRecord(
        generation_id=str(row["generation_id"]),
        row_index=int(row["row_index"]),
        asset_id=str(row["asset_id"]),
        content_sha256=str(row["content_sha256"]),
        canonical_pixel_sha256=str(row["canonical_pixel_sha256"]),
        phash_hex=str(row["phash_hex"]),
        dhash_hex=str(row["dhash_hex"]),
    )


class IndexRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def get_generation(self, generation_id: str) -> IndexGenerationRecord | None:
        try:
            row = self._conn.execute(
                "SELECT * FROM index_generations WHERE generation_id = ?",
                (generation_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query index generation") from exc
        return None if row is None else _row_to_generation(row)

    def insert_generation(self, record: IndexGenerationRecord) -> None:
        try:
            self._conn.execute(
                """
                INSERT INTO index_generations (
                    generation_id, collection_id, generation_relpath, manifest_sha256,
                    source_manifest_digest, asset_count, vector_dim, vector_dtype,
                    canonical_pixel_hash_version, alpha_composite_policy, icc_color_policy,
                    phash_version, dhash_version, dinov2_model_revision,
                    dinov2_checkpoint_sha256, processor_digest, rank_fusion_version,
                    code_version, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.generation_id,
                    record.collection_id,
                    record.generation_relpath,
                    record.manifest_sha256,
                    record.source_manifest_digest,
                    record.asset_count,
                    record.vector_dim,
                    record.vector_dtype,
                    record.canonical_pixel_hash_version,
                    record.alpha_composite_policy,
                    record.icc_color_policy,
                    record.phash_version,
                    record.dhash_version,
                    record.dinov2_model_revision,
                    record.dinov2_checkpoint_sha256,
                    record.processor_digest,
                    record.rank_fusion_version,
                    record.code_version,
                    record.created_at,
                ),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to insert index generation") from exc

    def insert_members(self, members: Sequence[IndexMemberRecord]) -> None:
        try:
            self._conn.executemany(
                """
                INSERT INTO index_generation_members (
                    generation_id, row_index, asset_id, content_sha256,
                    canonical_pixel_sha256, phash_hex, dhash_hex
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        m.generation_id,
                        m.row_index,
                        m.asset_id,
                        m.content_sha256,
                        m.canonical_pixel_sha256,
                        m.phash_hex,
                        m.dhash_hex,
                    )
                    for m in members
                ],
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to insert index generation members") from exc

    def list_members(self, generation_id: str) -> list[IndexMemberRecord]:
        try:
            rows = self._conn.execute(
                """
                SELECT * FROM index_generation_members
                WHERE generation_id = ?
                ORDER BY row_index ASC
                """,
                (generation_id,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query index generation members") from exc
        return [_row_to_member(r) for r in rows]

    def get_active_generation(self, collection_id: str) -> tuple[IndexGenerationRecord, str] | None:
        try:
            row = self._conn.execute(
                """
                SELECT g.*, a.activated_at
                FROM collection_active_index a
                JOIN index_generations g ON g.generation_id = a.generation_id
                WHERE a.collection_id = ?
                """,
                (collection_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query active index generation") from exc
        if row is None:
            return None
        return _row_to_generation(row), str(row["activated_at"])

    def set_active_generation(
        self, *, collection_id: str, generation_id: str, activated_at: str
    ) -> None:
        try:
            self._conn.execute(
                """
                INSERT INTO collection_active_index (collection_id, generation_id, activated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(collection_id) DO UPDATE SET
                    generation_id = excluded.generation_id,
                    activated_at = excluded.activated_at
                """,
                (collection_id, generation_id, activated_at),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to update active index pointer") from exc

    def list_all_collection_asset_digests(self, collection_id: str) -> list[tuple[str, str]]:
        try:
            rows = self._conn.execute(
                """
                SELECT asset_id, content_sha256
                FROM assets
                WHERE collection_id = ?
                ORDER BY asset_id ASC
                """,
                (collection_id,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to snapshot collection asset digests") from exc
        return [(str(r["asset_id"]), str(r["content_sha256"])) for r in rows]
