"""Fail-closed, provenance-keyed atomic byte cache (no pickle/unsafe deser).

Implements the atomic write and validated read contract specified in
docs/architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md §4.
"""

from __future__ import annotations

import os
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from adaptivevision.provenance.hashing import (
    canonical_json_bytes,
    derive_cache_key,
    normalize_json_value,
    parse_strict_json_bytes,
    sha256_bytes,
)

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_SIDECAR_KEYS = frozenset(
    {"schema_version", "cache_key", "payload_sha256", "payload_size_bytes", "provenance"}
)


class CacheError(RuntimeError):
    """Base error for atomic cache failures."""


class CacheKeyError(CacheError):
    """Raised when a cache key, schema version, or provenance metadata is invalid."""


class CacheMissingError(CacheError):
    """Raised when the cache payload or metadata sidecar is missing."""


class CacheCorruptError(CacheError):
    """Raised when a cache payload or sidecar is partial, malformed, or checksum-invalid."""


class CacheKeyMismatchError(CacheError):
    """Raised when the provided cache key does not match derived or stored identity."""


class CacheSchemaMismatchError(CacheError):
    """Raised when the stored cache schema version does not match the caller expectation."""


class CacheProvenanceMismatchError(CacheError):
    """Raised when stored provenance metadata does not match the caller expectation."""


class CacheWriteError(CacheError):
    """Raised when an atomic write or replacement fails."""


@dataclass(frozen=True)
class CacheEntry:
    """Metadata returned after a validated atomic cache write."""

    cache_key: str
    schema_version: str
    payload_sha256: str
    payload_size_bytes: int
    payload_path: Path
    meta_path: Path


def _validate_hex_sha256(value: Any, *, field_name: str, error_cls: type[CacheError]) -> str:
    if not isinstance(value, str) or not _SHA256_HEX_RE.match(value):
        raise error_cls(f"{field_name} must be a 64-character lowercase SHA-256 hex digest")
    return value


def _write_temp_fsync(directory: Path, *, prefix: str, suffix: str, data: bytes) -> Path:
    fd, raw_path = tempfile.mkstemp(prefix=prefix, suffix=suffix, dir=directory)
    tmp_path = Path(raw_path)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return tmp_path


def _fsync_dir_best_effort(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


class AtomicCache:
    """Provenance-keyed atomic byte cache storing `<key>.bin` and `<key>.meta.json`."""

    def __init__(self, cache_dir: Path | str) -> None:
        self.cache_dir = Path(cache_dir)

    def _entry_paths(self, cache_key: str) -> tuple[Path, Path]:
        _validate_hex_sha256(cache_key, field_name="cache_key", error_cls=CacheKeyError)
        return (
            self.cache_dir / f"{cache_key}.bin",
            self.cache_dir / f"{cache_key}.meta.json",
        )

    def _derive_and_check_key(
        self,
        provided_key: str,
        *,
        schema_version: str,
        provenance: Mapping[str, Any],
    ) -> tuple[str, Any]:
        _validate_hex_sha256(provided_key, field_name="cache_key", error_cls=CacheKeyError)
        try:
            normalized_provenance = normalize_json_value(provenance)
            derived_key = derive_cache_key(
                schema_version=schema_version,
                provenance=normalized_provenance,
            )
        except ValueError as exc:
            raise CacheKeyError(f"invalid cache key inputs: {exc}") from exc
        if derived_key != provided_key:
            raise CacheKeyMismatchError(
                f"cache key mismatch: provided={provided_key}, derived={derived_key}"
            )
        return derived_key, normalized_provenance

    def write(
        self,
        cache_key: str,
        payload: bytes,
        *,
        schema_version: str,
        provenance: Mapping[str, Any],
    ) -> CacheEntry:
        """Atomically persist raw bytes and canonical metadata/checksum sidecar."""
        if not isinstance(payload, bytes):
            raise CacheWriteError(f"payload must be bytes, got {type(payload).__name__}")
        validated_key, normalized_provenance = self._derive_and_check_key(
            cache_key,
            schema_version=schema_version,
            provenance=provenance,
        )
        payload_path, meta_path = self._entry_paths(validated_key)
        payload_sha256 = sha256_bytes(payload)
        sidecar = {
            "schema_version": schema_version,
            "cache_key": validated_key,
            "payload_sha256": payload_sha256,
            "payload_size_bytes": len(payload),
            "provenance": normalized_provenance,
        }
        try:
            sidecar_bytes = canonical_json_bytes(sidecar)
        except ValueError as exc:
            raise CacheKeyError(f"invalid sidecar metadata: {exc}") from exc

        payload_tmp: Path | None = None
        meta_tmp: Path | None = None
        payload_replaced = False
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            payload_tmp = _write_temp_fsync(
                self.cache_dir,
                prefix=f".{validated_key}.payload.",
                suffix=".tmp",
                data=payload,
            )
            meta_tmp = _write_temp_fsync(
                self.cache_dir,
                prefix=f".{validated_key}.meta.",
                suffix=".tmp",
                data=sidecar_bytes,
            )
            os.replace(payload_tmp, payload_path)
            payload_tmp = None
            payload_replaced = True
            os.replace(meta_tmp, meta_path)
            meta_tmp = None
            _fsync_dir_best_effort(self.cache_dir)
        except BaseException as exc:
            if payload_tmp is not None:
                payload_tmp.unlink(missing_ok=True)
            if meta_tmp is not None:
                meta_tmp.unlink(missing_ok=True)
            if payload_replaced:
                # Avoid leaving a new payload paired with a stale sidecar.
                payload_path.unlink(missing_ok=True)
            if isinstance(exc, CacheError):
                raise
            raise CacheWriteError(f"atomic cache write failed for {validated_key}: {exc}") from exc

        return CacheEntry(
            cache_key=validated_key,
            schema_version=schema_version,
            payload_sha256=payload_sha256,
            payload_size_bytes=len(payload),
            payload_path=payload_path,
            meta_path=meta_path,
        )

    def read(
        self,
        expected_key: str,
        *,
        expected_schema_version: str,
        expected_provenance: Mapping[str, Any],
    ) -> bytes:
        """Strictly validate schema, key, provenance, size, and SHA-256 before returning bytes."""
        validated_key, expected_norm_prov = self._derive_and_check_key(
            expected_key,
            schema_version=expected_schema_version,
            provenance=expected_provenance,
        )
        payload_path, meta_path = self._entry_paths(validated_key)
        if not payload_path.is_file():
            raise CacheMissingError(f"missing cache payload: {payload_path.name}")
        if not meta_path.is_file():
            raise CacheMissingError(f"missing cache metadata sidecar: {meta_path.name}")

        try:
            sidecar_raw = meta_path.read_bytes()
            sidecar = parse_strict_json_bytes(sidecar_raw)
        except (OSError, ValueError) as exc:
            raise CacheCorruptError(f"corrupt cache sidecar {meta_path.name}: {exc}") from exc

        if not isinstance(sidecar, Mapping) or set(sidecar.keys()) != _SIDECAR_KEYS:
            raise CacheCorruptError(f"invalid sidecar schema keys in {meta_path.name}")

        stored_schema = sidecar["schema_version"]
        if not isinstance(stored_schema, str):
            raise CacheCorruptError("sidecar schema_version must be a string")
        if stored_schema != expected_schema_version:
            raise CacheSchemaMismatchError(
                f"schema mismatch: stored={stored_schema!r}, expected={expected_schema_version!r}"
            )

        stored_key = _validate_hex_sha256(
            sidecar["cache_key"], field_name="sidecar cache_key", error_cls=CacheCorruptError
        )
        if stored_key != validated_key:
            raise CacheKeyMismatchError(
                f"stored key mismatch: stored={stored_key}, expected={validated_key}"
            )

        try:
            stored_norm_prov = normalize_json_value(sidecar["provenance"])
            stored_prov_bytes = canonical_json_bytes(stored_norm_prov)
            expected_prov_bytes = canonical_json_bytes(expected_norm_prov)
        except ValueError as exc:
            raise CacheCorruptError(f"invalid sidecar provenance: {exc}") from exc
        if stored_prov_bytes != expected_prov_bytes:
            raise CacheProvenanceMismatchError("stored provenance does not match expected provenance")

        expected_sha256 = _validate_hex_sha256(
            sidecar["payload_sha256"],
            field_name="sidecar payload_sha256",
            error_cls=CacheCorruptError,
        )
        expected_size = sidecar["payload_size_bytes"]
        if isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size < 0:
            raise CacheCorruptError("sidecar payload_size_bytes must be a non-negative integer")

        try:
            payload = payload_path.read_bytes()
        except OSError as exc:
            raise CacheCorruptError(f"failed to read cache payload {payload_path.name}: {exc}") from exc

        if len(payload) != expected_size:
            raise CacheCorruptError(
                f"payload size mismatch: actual={len(payload)}, expected={expected_size}"
            )
        actual_sha256 = sha256_bytes(payload)
        if actual_sha256 != expected_sha256:
            raise CacheCorruptError(
                f"payload checksum mismatch: actual={actual_sha256}, expected={expected_sha256}"
            )

        return payload
