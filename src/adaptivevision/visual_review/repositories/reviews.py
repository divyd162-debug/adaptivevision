"""Canonical pair keys, VR-ADR-018 ontology rules, and SQLite review repositories."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

from adaptivevision.provenance.hashing import canonical_json_bytes, sha256_bytes
from adaptivevision.visual_review.errors import (
    DatabaseError,
    InvalidOntologyError,
    InvalidPairError,
)
from adaptivevision.visual_review.storage import validate_uuid_str

REVIEW_SCHEMA_VERSION = "review_event_v1"
PAIR_KEY_DOMAIN = b"adaptivevision:pair_key:v1\x00"

PHYSICAL_UNIT_VALUES = frozenset({"same", "different", "unknown"})
PRODUCT_MODEL_VALUES = frozenset({"same", "different", "unknown"})
VISUAL_RELATION_VALUES = frozenset({"similar", "not_similar", "unknown"})
ASSESSMENT_QUALITY_VALUES = frozenset({"sufficient", "insufficient_image_quality"})

EVIDENCE_CODES = frozenset(
    {
        "distinct_serial_or_identifier",
        "distinct_physical_markings",
        "unique_damage_or_wear",
        "viewpoint_consistency",
        "manufacturing_detail",
        "packaging_or_label_evidence",
        "insufficient_reference_evidence",
        "other",
    }
)


def canonicalize_pair(asset_id_1: str, asset_id_2: str) -> tuple[str, str, str]:
    """Return (pair_key, asset_id_a, asset_id_b) for an unordered non-self UUID pair."""
    try:
        a = validate_uuid_str(asset_id_1, field_name="asset_id_1")
        b = validate_uuid_str(asset_id_2, field_name="asset_id_2")
    except ValueError as exc:
        raise InvalidPairError("pair asset IDs must be canonical lowercase UUIDs") from exc
    if a == b:
        raise InvalidPairError("self-pair reviews are not allowed")
    asset_id_a, asset_id_b = (a, b) if a < b else (b, a)
    pair_key = sha256_bytes(PAIR_KEY_DOMAIN + canonical_json_bytes([asset_id_a, asset_id_b]))
    return pair_key, asset_id_a, asset_id_b


def validate_review_ontology(
    *,
    physical_unit_relationship: str,
    product_model_relationship: str,
    visual_relationship: str,
    assessment_quality: str,
    evidence_codes: Sequence[str],
    evidence_note: str | None,
    rationale: str | None,
    reviewer_label: str | None,
) -> tuple[tuple[str, ...], str | None, str | None, str | None]:
    """Validate VR-ADR-018 four-dimension ontology rules and return normalized values."""
    if physical_unit_relationship not in PHYSICAL_UNIT_VALUES:
        raise InvalidOntologyError("invalid physical_unit_relationship value")
    if product_model_relationship not in PRODUCT_MODEL_VALUES:
        raise InvalidOntologyError("invalid product_model_relationship value")
    if visual_relationship not in VISUAL_RELATION_VALUES:
        raise InvalidOntologyError("invalid visual_relationship value")
    if assessment_quality not in ASSESSMENT_QUALITY_VALUES:
        raise InvalidOntologyError("invalid assessment_quality value")

    for code in evidence_codes:
        if code not in EVIDENCE_CODES:
            raise InvalidOntologyError("unsupported evidence code")
    norm_codes = tuple(sorted(set(evidence_codes)))

    clean_note: str | None = None
    if evidence_note is not None:
        if "\x00" in evidence_note or len(evidence_note) > 1000:
            raise InvalidOntologyError("evidence_note must be <= 1000 characters with no NUL bytes")
        clean_note = evidence_note.strip() or None

    clean_rationale: str | None = None
    if rationale is not None:
        if "\x00" in rationale or len(rationale) > 4000:
            raise InvalidOntologyError("rationale must be <= 4000 characters with no NUL bytes")
        clean_rationale = rationale.strip() or None

    clean_reviewer: str | None = None
    if reviewer_label is not None:
        if "\x00" in reviewer_label or len(reviewer_label) > 100:
            raise InvalidOntologyError("reviewer_label must be <= 100 characters with no NUL bytes")
        clean_reviewer = reviewer_label.strip() or None

    # Rule 3: insufficient_image_quality requires all three relationship dimensions = unknown.
    if assessment_quality == "insufficient_image_quality":
        if (
            physical_unit_relationship != "unknown"
            or product_model_relationship != "unknown"
            or visual_relationship != "unknown"
        ):
            raise InvalidOntologyError(
                "insufficient_image_quality requires all relationship dimensions to be unknown"
            )

    # Rule 7: same physical unit cannot have different product model.
    if physical_unit_relationship == "same" and product_model_relationship == "different":
        raise InvalidOntologyError(
            "physical_unit_relationship=same cannot be combined with product_model_relationship=different"
        )

    # Rule 4: same physical unit requires sufficient quality, rationale, and supporting evidence.
    if physical_unit_relationship == "same":
        if assessment_quality != "sufficient":
            raise InvalidOntologyError("physical_unit_relationship=same requires sufficient quality")
        if not clean_rationale:
            raise InvalidOntologyError("physical_unit_relationship=same requires a non-empty rationale")
        supporting = [c for c in norm_codes if c != "insufficient_reference_evidence"]
        if not supporting:
            raise InvalidOntologyError(
                "physical_unit_relationship=same requires at least one supporting evidence code"
            )

    # Rule 5: different physical unit requires sufficient quality and rationale.
    if physical_unit_relationship == "different":
        if assessment_quality != "sufficient":
            raise InvalidOntologyError(
                "physical_unit_relationship=different requires sufficient quality"
            )
        if not clean_rationale:
            raise InvalidOntologyError(
                "physical_unit_relationship=different requires a non-empty rationale"
            )

    # Rule 6: same/different product model requires sufficient quality and rationale.
    if product_model_relationship in {"same", "different"}:
        if assessment_quality != "sufficient":
            raise InvalidOntologyError(
                "decided product_model_relationship requires sufficient quality"
            )
        if not clean_rationale:
            raise InvalidOntologyError(
                "decided product_model_relationship requires a non-empty rationale"
            )

    return norm_codes, clean_note, clean_rationale, clean_reviewer


@dataclass(frozen=True)
class ReviewEventRecord:
    event_id: str
    collection_id: str
    pair_key: str
    asset_id_a: str
    asset_id_b: str
    presented_query_asset_id: str
    presented_candidate_asset_id: str
    index_generation_id: str | None
    retrieval_source: str
    retrieval_snapshot_json: str | None
    physical_unit_relationship: str
    product_model_relationship: str
    visual_relationship: str
    assessment_quality: str
    evidence_codes: tuple[str, ...]
    evidence_note: str | None
    rationale: str | None
    reviewer_label: str | None
    supersedes_event_id: str | None
    idempotency_key: str | None
    request_payload_digest: str
    schema_version: str
    created_at: str
    is_current: bool | None = None


@dataclass(frozen=True)
class ReviewPairCurrentRecord:
    pair_key: str
    collection_id: str
    asset_id_a: str
    asset_id_b: str
    current_event_id: str
    updated_at: str


def _row_to_event(row: sqlite3.Row) -> ReviewEventRecord:
    codes_raw = json.loads(str(row["evidence_codes_json"]))
    return ReviewEventRecord(
        event_id=str(row["event_id"]),
        collection_id=str(row["collection_id"]),
        pair_key=str(row["pair_key"]),
        asset_id_a=str(row["asset_id_a"]),
        asset_id_b=str(row["asset_id_b"]),
        presented_query_asset_id=str(row["presented_query_asset_id"]),
        presented_candidate_asset_id=str(row["presented_candidate_asset_id"]),
        index_generation_id=(
            None if row["index_generation_id"] is None else str(row["index_generation_id"])
        ),
        retrieval_source=str(row["retrieval_source"]),
        retrieval_snapshot_json=(
            None
            if row["retrieval_snapshot_json"] is None
            else str(row["retrieval_snapshot_json"])
        ),
        physical_unit_relationship=str(row["physical_unit_relationship"]),
        product_model_relationship=str(row["product_model_relationship"]),
        visual_relationship=str(row["visual_relationship"]),
        assessment_quality=str(row["assessment_quality"]),
        evidence_codes=tuple(str(c) for c in codes_raw),
        evidence_note=None if row["evidence_note"] is None else str(row["evidence_note"]),
        rationale=None if row["rationale"] is None else str(row["rationale"]),
        reviewer_label=None if row["reviewer_label"] is None else str(row["reviewer_label"]),
        supersedes_event_id=(
            None if row["supersedes_event_id"] is None else str(row["supersedes_event_id"])
        ),
        idempotency_key=None if row["idempotency_key"] is None else str(row["idempotency_key"]),
        request_payload_digest=str(row["request_payload_digest"]),
        schema_version=str(row["schema_version"]),
        created_at=str(row["created_at"]),
        is_current=(
            bool(row["is_current"])
            if "is_current" in row.keys() and row["is_current"] is not None
            else None
        ),
    )


def _row_to_current(row: sqlite3.Row) -> ReviewPairCurrentRecord:
    return ReviewPairCurrentRecord(
        pair_key=str(row["pair_key"]),
        collection_id=str(row["collection_id"]),
        asset_id_a=str(row["asset_id_a"]),
        asset_id_b=str(row["asset_id_b"]),
        current_event_id=str(row["current_event_id"]),
        updated_at=str(row["updated_at"]),
    )


class ReviewRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def get_event(self, event_id: str) -> ReviewEventRecord | None:
        try:
            row = self._conn.execute(
                "SELECT * FROM review_events WHERE event_id = ?", (event_id,)
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query review event") from exc
        return None if row is None else _row_to_event(row)

    def get_event_by_idempotency_key(self, key: str) -> ReviewEventRecord | None:
        try:
            row = self._conn.execute(
                "SELECT * FROM review_events WHERE idempotency_key = ?", (key,)
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to check idempotency key") from exc
        return None if row is None else _row_to_event(row)

    def get_current(self, pair_key: str) -> ReviewPairCurrentRecord | None:
        try:
            row = self._conn.execute(
                "SELECT * FROM review_pair_current WHERE pair_key = ?", (pair_key,)
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query current pair review") from exc
        return None if row is None else _row_to_current(row)

    def insert_event(self, record: ReviewEventRecord) -> None:
        codes_json = canonical_json_bytes(list(record.evidence_codes)).decode("utf-8")
        try:
            self._conn.execute(
                """
                INSERT INTO review_events (
                    event_id, collection_id, pair_key, asset_id_a, asset_id_b,
                    presented_query_asset_id, presented_candidate_asset_id,
                    index_generation_id, retrieval_source, retrieval_snapshot_json,
                    physical_unit_relationship, product_model_relationship,
                    visual_relationship, assessment_quality, evidence_codes_json,
                    evidence_note, rationale, reviewer_label, supersedes_event_id,
                    idempotency_key, request_payload_digest, schema_version, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.event_id,
                    record.collection_id,
                    record.pair_key,
                    record.asset_id_a,
                    record.asset_id_b,
                    record.presented_query_asset_id,
                    record.presented_candidate_asset_id,
                    record.index_generation_id,
                    record.retrieval_source,
                    record.retrieval_snapshot_json,
                    record.physical_unit_relationship,
                    record.product_model_relationship,
                    record.visual_relationship,
                    record.assessment_quality,
                    codes_json,
                    record.evidence_note,
                    record.rationale,
                    record.reviewer_label,
                    record.supersedes_event_id,
                    record.idempotency_key,
                    record.request_payload_digest,
                    record.schema_version,
                    record.created_at,
                ),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to insert review event") from exc

    def upsert_current(self, record: ReviewPairCurrentRecord) -> None:
        try:
            self._conn.execute(
                """
                INSERT INTO review_pair_current (
                    pair_key, collection_id, asset_id_a, asset_id_b,
                    current_event_id, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(pair_key) DO UPDATE SET
                    current_event_id = excluded.current_event_id,
                    updated_at = excluded.updated_at
                """,
                (
                    record.pair_key,
                    record.collection_id,
                    record.asset_id_a,
                    record.asset_id_b,
                    record.current_event_id,
                    record.updated_at,
                ),
            )
        except sqlite3.Error as exc:
            raise DatabaseError("failed to update current review pointer") from exc

    def list_pair_events(self, pair_key: str) -> list[ReviewEventRecord]:
        try:
            rows = self._conn.execute(
                """
                SELECT
                    e.*,
                    CASE WHEN c.current_event_id = e.event_id THEN 1 ELSE 0 END AS is_current
                FROM review_events e
                LEFT JOIN review_pair_current c ON c.pair_key = e.pair_key
                WHERE e.pair_key = ?
                ORDER BY e.created_at DESC, e.event_id DESC
                """,
                (pair_key,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to query pair review history") from exc
        return [_row_to_event(r) for r in rows]

    def list_current_by_collection(
        self, *, collection_id: str, limit: int, offset: int
    ) -> tuple[list[ReviewEventRecord], int]:
        try:
            total_row = self._conn.execute(
                "SELECT COUNT(*) FROM review_pair_current WHERE collection_id = ?",
                (collection_id,),
            ).fetchone()
            total = int(total_row[0]) if total_row is not None else 0
            rows = self._conn.execute(
                """
                SELECT e.*, 1 AS is_current
                FROM review_pair_current c
                JOIN review_events e ON e.event_id = c.current_event_id
                WHERE c.collection_id = ?
                ORDER BY c.updated_at DESC, c.pair_key ASC
                LIMIT ? OFFSET ?
                """,
                (collection_id, limit, offset),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to list current pair reviews") from exc
        return [_row_to_event(r) for r in rows], total

    def list_events_by_collection(
        self, *, collection_id: str, limit: int, offset: int
    ) -> tuple[list[ReviewEventRecord], int]:
        try:
            total_row = self._conn.execute(
                "SELECT COUNT(*) FROM review_events WHERE collection_id = ?",
                (collection_id,),
            ).fetchone()
            total = int(total_row[0]) if total_row is not None else 0
            rows = self._conn.execute(
                """
                SELECT
                    e.*,
                    CASE WHEN c.current_event_id = e.event_id THEN 1 ELSE 0 END AS is_current
                FROM review_events e
                LEFT JOIN review_pair_current c ON c.pair_key = e.pair_key
                WHERE e.collection_id = ?
                ORDER BY e.created_at DESC, e.event_id DESC
                LIMIT ? OFFSET ?
                """,
                (collection_id, limit, offset),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to list review events") from exc
        return [_row_to_event(r) for r in rows], total

    def list_all_for_export(
        self, collection_id: str
    ) -> list[tuple[ReviewEventRecord, str, str, bool]]:
        """Deterministic export order: (pair_key ASC, created_at ASC, event_id ASC)."""
        try:
            rows = self._conn.execute(
                """
                SELECT
                    e.*,
                    a.content_sha256 AS asset_a_sha,
                    b.content_sha256 AS asset_b_sha,
                    CASE WHEN c.current_event_id = e.event_id THEN 1 ELSE 0 END AS is_current
                FROM review_events e
                JOIN assets a ON a.asset_id = e.asset_id_a
                JOIN assets b ON b.asset_id = e.asset_id_b
                LEFT JOIN review_pair_current c ON c.pair_key = e.pair_key
                WHERE e.collection_id = ?
                ORDER BY e.pair_key ASC, e.created_at ASC, e.event_id ASC
                """,
                (collection_id,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError("failed to export review events") from exc
        return [
            (
                _row_to_event(r),
                str(r["asset_a_sha"]),
                str(r["asset_b_sha"]),
                bool(r["is_current"]),
            )
            for r in rows
        ]
