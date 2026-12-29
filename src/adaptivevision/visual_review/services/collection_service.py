"""Collection management service (no deletion in V2)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import (
    DB_SCHEMA_VERSION,
    open_connection,
    write_transaction,
)
from adaptivevision.visual_review.errors import (
    CollectionNotFoundError,
    RequestValidationDomainError,
)
from adaptivevision.visual_review.repositories import (
    CollectionRecord,
    CollectionRepository,
    ImportEventRepository,
)
from adaptivevision.visual_review.storage import validate_uuid_str


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class CollectionService:
    def __init__(self, config: VisualReviewAppConfig) -> None:
        self._config = config

    def create_collection(
        self, *, name: str, description: str | None = None
    ) -> CollectionRecord:
        clean_name = name.strip()
        if not clean_name or len(clean_name) > 200 or "\x00" in clean_name:
            raise RequestValidationDomainError("collection name must be 1..200 non-blank characters")
        clean_desc: str | None = None
        if description is not None:
            if "\x00" in description or len(description) > 2000:
                raise RequestValidationDomainError("collection description must be <= 2000 characters")
            clean_desc = description.strip() or None

        record = CollectionRecord(
            collection_id=str(uuid.uuid4()),
            name=clean_name,
            description=clean_desc,
            schema_version=DB_SCHEMA_VERSION,
            created_at=utc_now_iso(),
        )
        conn = open_connection(self._config)
        try:
            with write_transaction(conn):
                CollectionRepository(conn).insert(record)
                ImportEventRepository(conn).append(
                    event_id=str(uuid.uuid4()),
                    collection_id=record.collection_id,
                    asset_id=None,
                    event_type="collection_created",
                    created_at=record.created_at,
                    metadata={"schema_version": DB_SCHEMA_VERSION},
                )
        finally:
            conn.close()
        return record

    def get_collection(self, collection_id: str) -> CollectionRecord:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        conn = open_connection(self._config)
        try:
            record = CollectionRepository(conn).get(collection_id)
        finally:
            conn.close()
        if record is None:
            raise CollectionNotFoundError("collection not found")
        return record

    def list_collections(
        self, *, limit: int = 50, offset: int = 0
    ) -> tuple[list[CollectionRecord], int]:
        if limit < 1 or limit > 200 or offset < 0:
            raise RequestValidationDomainError("invalid pagination parameters")
        conn = open_connection(self._config)
        try:
            return CollectionRepository(conn).list_paginated(limit=limit, offset=offset)
        finally:
            conn.close()
