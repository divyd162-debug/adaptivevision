"""Explicit error hierarchy for the Visual Retrieval & Review backend.

Every error carries a stable machine-readable code, an HTTP status code, and a
sanitized public message that must never embed local filesystem paths, stack
traces, credentials, or raw uploaded content.
"""

from __future__ import annotations


class VisualReviewError(RuntimeError):
    """Base domain error with a safe, client-facing code and message."""

    code: str = "INTERNAL_ERROR"
    http_status: int = 500

    def __init__(
        self,
        public_message: str,
        *,
        code: str | None = None,
        http_status: int | None = None,
    ) -> None:
        super().__init__(public_message)
        self.public_message = public_message
        if code is not None:
            self.code = code
        if http_status is not None:
            self.http_status = http_status


class AppConfigError(ValueError):
    """Raised when VisualReviewAppConfig loading or validation fails."""


class RequestValidationDomainError(VisualReviewError):
    code = "VALIDATION_ERROR"
    http_status = 422


class CollectionNotFoundError(VisualReviewError):
    code = "COLLECTION_NOT_FOUND"
    http_status = 404


class AssetNotFoundError(VisualReviewError):
    code = "ASSET_NOT_FOUND"
    http_status = 404


class UnsupportedMediaError(VisualReviewError):
    code = "UNSUPPORTED_MEDIA_TYPE"
    http_status = 415


class InvalidImageError(VisualReviewError):
    code = "IMAGE_DECODE_FAILED"
    http_status = 422


class FileTooLargeError(VisualReviewError):
    code = "IMPORT_LIMIT_EXCEEDED"
    http_status = 413


class ImageLimitExceededError(VisualReviewError):
    code = "IMAGE_PIXEL_LIMIT_EXCEEDED"
    http_status = 422


class StorageError(VisualReviewError):
    code = "STORAGE_ERROR"
    http_status = 500


class AssetIntegrityError(VisualReviewError):
    code = "ASSET_INTEGRITY_ERROR"
    http_status = 500


class DatabaseError(VisualReviewError):
    code = "DATABASE_ERROR"
    http_status = 500


class IndexMissingError(VisualReviewError):
    code = "INDEX_MISSING"
    http_status = 409


class IndexStaleError(VisualReviewError):
    code = "INDEX_STALE"
    http_status = 409


class IndexCorruptError(VisualReviewError):
    code = "INDEX_CORRUPT"
    http_status = 500


class WorkerError(VisualReviewError):
    code = "WORKER_ERROR"
    http_status = 500


class InvalidPairError(VisualReviewError):
    code = "INVALID_PAIR"
    http_status = 422


class CrossCollectionPairError(VisualReviewError):
    code = "CROSS_COLLECTION_PAIR"
    http_status = 422


class InvalidOntologyError(VisualReviewError):
    code = "INVALID_ONTOLOGY"
    http_status = 422


class ReviewNotFoundError(VisualReviewError):
    code = "REVIEW_NOT_FOUND"
    http_status = 404


class StaleSupersessionError(VisualReviewError):
    code = "REVIEW_SUPERSESSION_CONFLICT"
    http_status = 409


class IdempotencyConflictError(VisualReviewError):
    code = "IDEMPOTENCY_CONFLICT"
    http_status = 409
