"""Pairwise human review service with VR-ADR-018 validation, supersession, and idempotency."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from adaptivevision.provenance.hashing import canonical_json_bytes, sha256_bytes
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import open_connection, write_transaction
from adaptivevision.visual_review.errors import (
    AssetNotFoundError,
    CollectionNotFoundError,
    CrossCollectionPairError,
    IdempotencyConflictError,
    InvalidOntologyError,
    InvalidPairError,
    RequestValidationDomainError,
    ReviewNotFoundError,
    StaleSupersessionError,
)
from adaptivevision.visual_review.repositories import (
    REVIEW_SCHEMA_VERSION,
    AssetRepository,
    CollectionRepository,
    ImportEventRepository,
    IndexRepository,
    ReviewEventRecord,
    ReviewPairCurrentRecord,
    ReviewRepository,
    canonicalize_pair,
    validate_review_ontology,
)
from adaptivevision.visual_review.services.collection_service import utc_now_iso
from adaptivevision.visual_review.storage import validate_uuid_str


@dataclass(frozen=True)
class PairReviewDetail:
    pair_key: str
    collection_id: str
    asset_id_a: str
    asset_id_b: str
    current_event: ReviewEventRecord
    history: list[ReviewEventRecord]


@dataclass(frozen=True)
class SubmitReviewResult:
    event: ReviewEventRecord
    replayed: bool


def _validate_retrieval_snapshot(
    *,
    retrieval_source: str,
    retrieval_snapshot: Mapping[str, Any] | None,
    presented_query_asset_id: str,
    presented_candidate_asset_id: str,
) -> tuple[str | None, str | None]:
    if retrieval_source not in {"retrieval", "manual"}:
        raise RequestValidationDomainError("retrieval_source must be 'retrieval' or 'manual'")
    if retrieval_source == "manual":
        if retrieval_snapshot is not None:
            raise RequestValidationDomainError("manual review must not include retrieval_snapshot")
        return None, None
    if retrieval_snapshot is None:
        raise RequestValidationDomainError("retrieval review requires retrieval_snapshot")

    forbidden = {"confidence", "identity_probability", "probability", "auto_merge"}
    if set(retrieval_snapshot.keys()) & forbidden:
        raise RequestValidationDomainError("retrieval snapshot must not contain probability/confidence fields")

    if retrieval_snapshot.get("query_asset_id") != presented_query_asset_id:
        raise RequestValidationDomainError("retrieval snapshot query_asset_id mismatch")
    if retrieval_snapshot.get("candidate_asset_id") != presented_candidate_asset_id:
        raise RequestValidationDomainError("retrieval snapshot candidate_asset_id mismatch")

    gen_id = retrieval_snapshot.get("generation_id")
    if not isinstance(gen_id, str) or len(gen_id) != 64:
        raise RequestValidationDomainError("retrieval snapshot generation_id must be 64-char hex")

    try:
        snapshot_json = canonical_json_bytes(retrieval_snapshot).decode("utf-8")
    except ValueError as exc:
        raise RequestValidationDomainError("retrieval snapshot must be strict canonical JSON") from exc
    return gen_id, snapshot_json


class ReviewService:
    def __init__(self, config: VisualReviewAppConfig) -> None:
        self._config = config

    def submit_review(
        self,
        *,
        collection_id: str,
        presented_query_asset_id: str,
        presented_candidate_asset_id: str,
        physical_unit_relationship: str,
        product_model_relationship: str,
        visual_relationship: str,
        assessment_quality: str,
        evidence_codes: Sequence[str],
        evidence_note: str | None = None,
        rationale: str | None = None,
        reviewer_label: str | None = None,
        retrieval_source: str = "manual",
        retrieval_snapshot: Mapping[str, Any] | None = None,
        supersedes_event_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> SubmitReviewResult:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc

        pair_key, asset_id_a, asset_id_b = canonicalize_pair(
            presented_query_asset_id, presented_candidate_asset_id
        )

        if supersedes_event_id is not None:
            try:
                validate_uuid_str(supersedes_event_id, field_name="supersedes_event_id")
            except ValueError as exc:
                raise StaleSupersessionError("invalid supersedes_event_id") from exc

        clean_idem: str | None = None
        if idempotency_key is not None:
            if "\x00" in idempotency_key or not idempotency_key.strip() or len(idempotency_key) > 128:
                raise RequestValidationDomainError("invalid idempotency_key")
            clean_idem = idempotency_key.strip()

        norm_codes, clean_note, clean_rationale, clean_reviewer = validate_review_ontology(
            physical_unit_relationship=physical_unit_relationship,
            product_model_relationship=product_model_relationship,
            visual_relationship=visual_relationship,
            assessment_quality=assessment_quality,
            evidence_codes=evidence_codes,
            evidence_note=evidence_note,
            rationale=rationale,
            reviewer_label=reviewer_label,
        )

        gen_id, snapshot_json = _validate_retrieval_snapshot(
            retrieval_source=retrieval_source,
            retrieval_snapshot=retrieval_snapshot,
            presented_query_asset_id=presented_query_asset_id,
            presented_candidate_asset_id=presented_candidate_asset_id,
        )

        payload_digest = sha256_bytes(
            canonical_json_bytes(
                {
                    "collection_id": collection_id,
                    "presented_query_asset_id": presented_query_asset_id,
                    "presented_candidate_asset_id": presented_candidate_asset_id,
                    "physical_unit_relationship": physical_unit_relationship,
                    "product_model_relationship": product_model_relationship,
                    "visual_relationship": visual_relationship,
                    "assessment_quality": assessment_quality,
                    "evidence_codes": list(norm_codes),
                    "evidence_note": clean_note,
                    "rationale": clean_rationale,
                    "reviewer_label": clean_reviewer,
                    "retrieval_source": retrieval_source,
                    "retrieval_snapshot_json": snapshot_json,
                    "supersedes_event_id": supersedes_event_id,
                }
            )
        )

        conn = open_connection(self._config)
        try:
            with write_transaction(conn):
                review_repo = ReviewRepository(conn)

                # Idempotency check strictly inside the write transaction.
                if clean_idem is not None:
                    prior = review_repo.get_event_by_idempotency_key(clean_idem)
                    if prior is not None:
                        if prior.request_payload_digest == payload_digest:
                            return SubmitReviewResult(event=prior, replayed=True)
                        raise IdempotencyConflictError(
                            "idempotency key already used with a different review payload"
                        )

                if CollectionRepository(conn).get(collection_id) is None:
                    raise CollectionNotFoundError("collection not found")

                asset_repo = AssetRepository(conn)
                asset_a = asset_repo.get(asset_id_a)
                asset_b = asset_repo.get(asset_id_b)
                if asset_a is None or asset_b is None:
                    raise AssetNotFoundError("one or both pair assets not found")
                if asset_a.collection_id != collection_id or asset_b.collection_id != collection_id:
                    raise CrossCollectionPairError("both assets must belong to the specified collection")

                if gen_id is not None:
                    gen_rec = IndexRepository(conn).get_generation(gen_id)
                    if gen_rec is None or gen_rec.collection_id != collection_id:
                        raise RequestValidationDomainError(
                            "retrieval snapshot generation does not belong to collection"
                        )

                current = review_repo.get_current(pair_key)
                if current is None:
                    if supersedes_event_id is not None:
                        raise StaleSupersessionError("cannot supersede without an active review for this pair")
                else:
                    if supersedes_event_id is None:
                        raise StaleSupersessionError(
                            "pair already has a current review; supply supersedes_event_id to record a correction"
                        )
                    if supersedes_event_id != current.current_event_id:
                        raise StaleSupersessionError(
                            "supersedes_event_id does not match the current review event for this pair"
                        )
                    ref = review_repo.get_event(supersedes_event_id)
                    if ref is None or ref.pair_key != pair_key or ref.collection_id != collection_id:
                        raise StaleSupersessionError("referenced superseded event is invalid for this pair")

                now = utc_now_iso()
                event = ReviewEventRecord(
                    event_id=str(uuid.uuid4()),
                    collection_id=collection_id,
                    pair_key=pair_key,
                    asset_id_a=asset_id_a,
                    asset_id_b=asset_id_b,
                    presented_query_asset_id=presented_query_asset_id,
                    presented_candidate_asset_id=presented_candidate_asset_id,
                    index_generation_id=gen_id,
                    retrieval_source=retrieval_source,
                    retrieval_snapshot_json=snapshot_json,
                    physical_unit_relationship=physical_unit_relationship,
                    product_model_relationship=product_model_relationship,
                    visual_relationship=visual_relationship,
                    assessment_quality=assessment_quality,
                    evidence_codes=norm_codes,
                    evidence_note=clean_note,
                    rationale=clean_rationale,
                    reviewer_label=clean_reviewer,
                    supersedes_event_id=supersedes_event_id,
                    idempotency_key=clean_idem,
                    request_payload_digest=payload_digest,
                    schema_version=REVIEW_SCHEMA_VERSION,
                    created_at=now,
                )
                review_repo.insert_event(event)
                review_repo.upsert_current(
                    ReviewPairCurrentRecord(
                        pair_key=pair_key,
                        collection_id=collection_id,
                        asset_id_a=asset_id_a,
                        asset_id_b=asset_id_b,
                        current_event_id=event.event_id,
                        updated_at=now,
                    )
                )
                ImportEventRepository(conn).append(
                    event_id=str(uuid.uuid4()),
                    collection_id=collection_id,
                    asset_id=None,
                    event_type=(
                        "review_superseded" if supersedes_event_id is not None else "review_submitted"
                    ),
                    created_at=now,
                    metadata={
                        "pair_key": pair_key,
                        "review_event_id": event.event_id,
                        "supersedes_event_id": supersedes_event_id,
                    },
                )
                return SubmitReviewResult(event=event, replayed=False)
        finally:
            conn.close()

    def get_pair_review(self, pair_key: str) -> PairReviewDetail:
        if len(pair_key) != 64 or not all(c in "0123456789abcdef" for c in pair_key):
            raise InvalidPairError("invalid pair_key format")
        conn = open_connection(self._config)
        try:
            repo = ReviewRepository(conn)
            current = repo.get_current(pair_key)
            if current is None:
                raise ReviewNotFoundError("no review found for pair")
            current_event = repo.get_event(current.current_event_id)
            if current_event is None:
                raise ReviewNotFoundError("current review event missing")
            history = repo.list_pair_events(pair_key)
            return PairReviewDetail(
                pair_key=pair_key,
                collection_id=current.collection_id,
                asset_id_a=current.asset_id_a,
                asset_id_b=current.asset_id_b,
                current_event=current_event,
                history=history,
            )
        finally:
            conn.close()

    def lookup_pair_review_by_assets(
        self, *, collection_id: str, asset_id_1: str, asset_id_2: str
    ) -> PairReviewDetail:
        """Targeted canonical unordered-pair lookup inside a collection (no unbounded list scan)."""
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        pair_key, _, _ = canonicalize_pair(asset_id_1, asset_id_2)

        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            repo = ReviewRepository(conn)
            current = repo.get_current(pair_key)
            if current is None or current.collection_id != collection_id:
                raise ReviewNotFoundError("no review found for pair")
            current_event = repo.get_event(current.current_event_id)
            if current_event is None:
                raise ReviewNotFoundError("current review event missing")
            history = repo.list_pair_events(pair_key)
            return PairReviewDetail(
                pair_key=pair_key,
                collection_id=current.collection_id,
                asset_id_a=current.asset_id_a,
                asset_id_b=current.asset_id_b,
                current_event=current_event,
                history=history,
            )
        finally:
            conn.close()

    def list_current_reviews(
        self, *, collection_id: str, limit: int = 50, offset: int = 0
    ) -> tuple[list[ReviewEventRecord], int]:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        if limit < 1 or limit > 200 or offset < 0:
            raise RequestValidationDomainError("invalid pagination parameters")
        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            return ReviewRepository(conn).list_current_by_collection(
                collection_id=collection_id, limit=limit, offset=offset
            )
        finally:
            conn.close()

    def list_collection_events(
        self, *, collection_id: str, limit: int = 50, offset: int = 0
    ) -> tuple[list[ReviewEventRecord], int]:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        if limit < 1 or limit > 200 or offset < 0:
            raise RequestValidationDomainError("invalid pagination parameters")
        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            return ReviewRepository(conn).list_events_by_collection(
                collection_id=collection_id, limit=limit, offset=offset
            )
        finally:
            conn.close()
