"""Secure copy-only image ingestion service with DB/filesystem failure recovery."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import open_connection, write_transaction
from adaptivevision.visual_review.errors import (
    AssetNotFoundError,
    CollectionNotFoundError,
    RequestValidationDomainError,
)
from adaptivevision.visual_review.repositories import (
    AssetRecord,
    AssetRepository,
    CollectionRepository,
    ImportEventRepository,
)
from adaptivevision.visual_review.services.collection_service import utc_now_iso
from adaptivevision.visual_review.storage import (
    ImmutableImageStore,
    StagedFile,
    StoredObject,
    VerifiedContentHandle,
    validate_uuid_str,
)
from adaptivevision.visual_review.validation import FORMAT_MEDIA_TYPES, validate_image_file


@dataclass(frozen=True)
class AssetWithDuplicateInfo:
    asset: AssetRecord
    exact_duplicate_candidate_count: int


class IngestionService:
    def __init__(self, config: VisualReviewAppConfig) -> None:
        self._config = config
        self._store = ImmutableImageStore(
            data_root=config.data_root_path,
            object_store_root=config.object_store_path,
            temp_root=config.temp_root_path,
        )

    @property
    def store(self) -> ImmutableImageStore:
        return self._store

    def _require_collection_id(self, collection_id: str) -> str:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
        finally:
            conn.close()
        return collection_id

    def finalize_staged_upload(
        self,
        *,
        collection_id: str,
        staged: StagedFile,
        original_filename: str | None,
    ) -> AssetWithDuplicateInfo:
        """Validate staged bytes, promote atomically, and persist asset + append-only event."""
        stored: StoredObject | None = None
        try:
            validated = validate_image_file(
                staged.path,
                original_filename=original_filename,
                file_size_bytes=staged.file_size_bytes,
                max_width=self._config.max_width,
                max_height=self._config.max_height,
                max_pixels=self._config.max_pixels,
                allowed_formats=self._config.allowed_formats_set,
            )

            asset_id = str(uuid.uuid4())
            stored = self._store.promote_immutable(
                staged,
                collection_id=collection_id,
                asset_id=asset_id,
                canonical_ext=validated.canonical_ext,
            )
            created_at = utc_now_iso()
            record = AssetRecord(
                asset_id=asset_id,
                collection_id=collection_id,
                content_sha256=stored.content_sha256,
                object_relpath=stored.object_relpath,
                original_filename=validated.sanitized_filename,
                detected_format=validated.detected_format,
                width=validated.width,
                height=validated.height,
                file_size_bytes=stored.file_size_bytes,
                exif_orientation=validated.exif_orientation,
                created_at=created_at,
            )

            conn = open_connection(self._config)
            try:
                with write_transaction(conn):
                    asset_repo = AssetRepository(conn)
                    if CollectionRepository(conn).get(collection_id) is None:
                        raise CollectionNotFoundError("collection not found")
                    existing_same_sha = asset_repo.count_by_sha256(
                        collection_id=collection_id,
                        content_sha256=record.content_sha256,
                    )
                    asset_repo.insert(record)
                    ImportEventRepository(conn).append(
                        event_id=str(uuid.uuid4()),
                        collection_id=collection_id,
                        asset_id=record.asset_id,
                        event_type="asset_imported",
                        created_at=created_at,
                        metadata={
                            "content_sha256": record.content_sha256,
                            "detected_format": record.detected_format,
                            "exact_duplicate_candidate": existing_same_sha > 0,
                            "existing_same_sha256_count": existing_same_sha,
                            "file_size_bytes": record.file_size_bytes,
                            "height": record.height,
                            "width": record.width,
                        },
                    )
            except BaseException:
                # Roll back newly promoted object only if DB transaction did not commit.
                self._store.cleanup_new_object(stored)
                raise
            finally:
                conn.close()

            return AssetWithDuplicateInfo(
                asset=record,
                exact_duplicate_candidate_count=existing_same_sha,
            )
        finally:
            self._store.discard_staging(staged)

    def ensure_collection_exists(self, collection_id: str) -> str:
        return self._require_collection_id(collection_id)

    def ingest_stream(
        self,
        *,
        collection_id: str,
        chunks: Iterator[bytes],
        original_filename: str | None,
    ) -> AssetWithDuplicateInfo:
        self._require_collection_id(collection_id)
        staged = self._store.stream_to_staging(
            chunks, max_file_bytes=self._config.max_file_bytes
        )
        return self.finalize_staged_upload(
            collection_id=collection_id,
            staged=staged,
            original_filename=original_filename,
        )

    def ingest_local_file(
        self,
        *,
        collection_id: str,
        source_path: Path,
        original_filename: str | None = None,
    ) -> AssetWithDuplicateInfo:
        """Copy-only ingest from an existing local regular file (source never modified)."""
        self._require_collection_id(collection_id)
        staged = self._store.copy_source_to_staging(
            source_path, max_file_bytes=self._config.max_file_bytes
        )
        return self.finalize_staged_upload(
            collection_id=collection_id,
            staged=staged,
            original_filename=original_filename or source_path.name,
        )

    def get_asset(self, asset_id: str) -> AssetWithDuplicateInfo:
        try:
            validate_uuid_str(asset_id, field_name="asset_id")
        except ValueError as exc:
            raise AssetNotFoundError("asset not found") from exc
        conn = open_connection(self._config)
        try:
            repo = AssetRepository(conn)
            record = repo.get(asset_id)
            if record is None:
                raise AssetNotFoundError("asset not found")
            total_same = repo.count_by_sha256(
                collection_id=record.collection_id,
                content_sha256=record.content_sha256,
            )
        finally:
            conn.close()
        return AssetWithDuplicateInfo(
            asset=record,
            exact_duplicate_candidate_count=max(0, total_same - 1),
        )

    def list_assets(
        self, *, collection_id: str, limit: int = 50, offset: int = 0
    ) -> tuple[list[AssetWithDuplicateInfo], int]:
        if limit < 1 or limit > 200 or offset < 0:
            raise RequestValidationDomainError("invalid pagination parameters")
        self._require_collection_id(collection_id)
        conn = open_connection(self._config)
        try:
            rows, total = AssetRepository(conn).list_by_collection(
                collection_id=collection_id, limit=limit, offset=offset
            )
        finally:
            conn.close()
        return (
            [
                AssetWithDuplicateInfo(
                    asset=rec,
                    exact_duplicate_candidate_count=dup_count,
                )
                for rec, dup_count in rows
            ],
            total,
        )

    def open_asset_content(self, asset_id: str) -> tuple[AssetRecord, str, VerifiedContentHandle]:
        info = self.get_asset(asset_id)
        rec = info.asset
        handle = self._store.open_verified_content(
            rec.object_relpath,
            expected_sha256=rec.content_sha256,
            expected_size=rec.file_size_bytes,
        )
        media_type = FORMAT_MEDIA_TYPES[rec.detected_format]
        return rec, media_type, handle
