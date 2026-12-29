"""Deterministic, sanitized JSONL audit export service (review_audit_export_v1)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from adaptivevision.provenance.hashing import canonical_json_bytes
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import open_connection
from adaptivevision.visual_review.errors import CollectionNotFoundError
from adaptivevision.visual_review.repositories import CollectionRepository, ReviewRepository
from adaptivevision.visual_review.services.collection_service import utc_now_iso
from adaptivevision.visual_review.storage import validate_uuid_str

EXPORT_SCHEMA_VERSION = "review_audit_export_v1"
NON_CLAIM_NOTICE = (
    "Human review assertions recorded with rationale and evidence are auditable judgments, "
    "NOT automatically verified physical-unit ground truth or calibrated identity probabilities."
)


@dataclass(frozen=True)
class AuditExportBundle:
    collection_id: str
    jsonl_bytes: bytes
    record_count: int
    current_pair_count: int
    content_sha256: str
    exported_at: str


class AuditExportService:
    def __init__(self, config: VisualReviewAppConfig) -> None:
        self._config = config

    def build_jsonl_export(self, collection_id: str) -> AuditExportBundle:
        """Build a reproducible, sanitized JSONL export without mutating the database.

        Line 1 is the manifest record (exported_at excluded from content_sha256).
        Subsequent lines are immutable review events sorted by (pair_key, created_at, event_id).
        Excludes all local filesystem paths, raw image bytes, embeddings, EXIF/GPS,
        OS usernames, hostnames, environment variables, secrets, and idempotency keys.
        """
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc

        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            rows = ReviewRepository(conn).list_all_for_export(collection_id)
        finally:
            conn.close()

        event_lines: list[bytes] = []
        current_pairs: set[str] = set()
        for event, sha_a, sha_b, is_current in rows:
            if is_current:
                current_pairs.add(event.pair_key)
            snapshot_obj = (
                None
                if event.retrieval_snapshot_json is None
                else json.loads(event.retrieval_snapshot_json)
            )
            payload = {
                "record_type": "review_event",
                "event_id": event.event_id,
                "collection_id": event.collection_id,
                "pair_key": event.pair_key,
                "asset_id_a": event.asset_id_a,
                "asset_id_b": event.asset_id_b,
                "asset_a_content_sha256": sha_a,
                "asset_b_content_sha256": sha_b,
                "presented_query_asset_id": event.presented_query_asset_id,
                "presented_candidate_asset_id": event.presented_candidate_asset_id,
                "index_generation_id": event.index_generation_id,
                "retrieval_source": event.retrieval_source,
                "retrieval_snapshot": snapshot_obj,
                "physical_unit_relationship": event.physical_unit_relationship,
                "product_model_relationship": event.product_model_relationship,
                "visual_relationship": event.visual_relationship,
                "assessment_quality": event.assessment_quality,
                "evidence_codes": list(event.evidence_codes),
                "evidence_note": event.evidence_note,
                "rationale": event.rationale,
                "reviewer_label": event.reviewer_label,
                "supersedes_event_id": event.supersedes_event_id,
                "is_current": is_current,
                "schema_version": event.schema_version,
                "created_at": event.created_at,
            }
            event_lines.append(canonical_json_bytes(payload))

        events_blob = (b"\n".join(event_lines) + b"\n") if event_lines else b""
        content_sha256 = hashlib.sha256(events_blob).hexdigest()
        exported_at = utc_now_iso()

        manifest = {
            "record_type": "manifest",
            "export_schema_version": EXPORT_SCHEMA_VERSION,
            "collection_id": collection_id,
            "record_count": len(event_lines),
            "current_pair_count": len(current_pairs),
            "checksum_algorithm": "sha256",
            "checksum_scope": "canonical_jsonl_events_excluding_manifest_line",
            "content_sha256": content_sha256,
            "ordering": ["pair_key_asc", "created_at_asc", "event_id_asc"],
            "exported_at": exported_at,
            "non_claim_notice": NON_CLAIM_NOTICE,
        }
        full_jsonl = canonical_json_bytes(manifest) + b"\n" + events_blob
        return AuditExportBundle(
            collection_id=collection_id,
            jsonl_bytes=full_jsonl,
            record_count=len(event_lines),
            current_pair_count=len(current_pairs),
            content_sha256=content_sha256,
            exported_at=exported_at,
        )
