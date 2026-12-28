"""Provenance hashing and fail-closed generation-based atomic cache utilities."""

from adaptivevision.provenance.cache import (
    CACHE_FORMAT_VERSION,
    AtomicCache,
    CacheCorruptError,
    CacheEntry,
    CacheError,
    CacheKeyError,
    CacheKeyMismatchError,
    CacheMissingError,
    CacheProvenanceMismatchError,
    CacheSchemaMismatchError,
    CacheWriteError,
)
from adaptivevision.provenance.hashing import (
    canonical_json_bytes,
    derive_cache_key,
    normalize_json_value,
    parse_strict_json_bytes,
    sha256_bytes,
)

__all__ = [
    "CACHE_FORMAT_VERSION",
    "AtomicCache",
    "CacheCorruptError",
    "CacheEntry",
    "CacheError",
    "CacheKeyError",
    "CacheKeyMismatchError",
    "CacheMissingError",
    "CacheProvenanceMismatchError",
    "CacheSchemaMismatchError",
    "CacheWriteError",
    "canonical_json_bytes",
    "derive_cache_key",
    "normalize_json_value",
    "parse_strict_json_bytes",
    "sha256_bytes",
]
