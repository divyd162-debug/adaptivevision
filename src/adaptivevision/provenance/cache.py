"""Fail-closed, generation-based provenance-keyed atomic byte cache (no pickle).

Implements the atomic write and validated read contract specified in
docs/architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md §4 with safe generation
replacement:

- Immutable content-addressed payload files: `<cache_key>.<payload_sha256>.bin`
- Stable metadata sidecar per cache key (the generation commit point):
  `<cache_key>.meta.json`

Write sequence:
1. Write & fsync new payload to a unique same-directory `.tmp` file.
2. Atomically promote it to its immutable content-addressed filename via `os.replace`.
3. Write & fsync new sidecar (referencing the exact payload filename, checksum,
   size, schema version, cache key, and provenance) to a unique same-directory `.tmp` file.
4. Atomically replace the stable sidecar LAST via `os.replace` (commit point).

If step 3 or 4 fails or is interrupted, the previous valid sidecar continues to
point to its previous immutable payload, leaving the prior generation readable
and byte-for-byte unchanged. An unreferenced newly promoted payload may be
removed only when it is not referenced by the currently valid sidecar; old
generations are never garbage-collected prematurely.
"""

from __future__ import annotations

import errno
import os
import re
import stat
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

CACHE_FORMAT_VERSION = "atomic_cache_gen_v2"
_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_SAFE_FILENAME_RE = re.compile(r"^[0-9a-f]{64}\.[0-9a-f]{64}\.bin$")
_SIDECAR_KEYS = frozenset(
    {
        "cache_format_version",
        "schema_version",
        "cache_key",
        "payload_filename",
        "payload_sha256",
        "payload_size_bytes",
        "provenance",
    }
)


class CacheError(RuntimeError):
    """Base error for atomic cache failures."""


class CacheKeyError(CacheError):
    """Raised when a cache key, schema version, or provenance metadata is invalid."""


class CacheMissingError(CacheError):
    """Raised when the cache metadata sidecar or referenced payload is missing."""


class CacheCorruptError(CacheError):
    """Raised when a cache sidecar or payload is partial, malformed, unsafe, or checksum-invalid."""


class CacheKeyMismatchError(CacheError):
    """Raised when the provided cache key does not match derived or stored identity."""


class CacheSchemaMismatchError(CacheError):
    """Raised when the stored cache schema or format version does not match expectations."""


class CacheProvenanceMismatchError(CacheError):
    """Raised when stored provenance metadata does not match the caller expectation."""


class CacheWriteError(CacheError):
    """Raised when an atomic write or generation commit fails."""


@dataclass(frozen=True)
class CacheEntry:
    """Metadata returned after a committed generation write."""

    cache_key: str
    schema_version: str
    payload_filename: str
    payload_sha256: str
    payload_size_bytes: int
    payload_path: Path
    meta_path: Path


def _validate_hex_sha256(value: Any, *, field_name: str, error_cls: type[CacheError]) -> str:
    if not isinstance(value, str) or not _SHA256_HEX_RE.match(value):
        raise error_cls(f"{field_name} must be a 64-character lowercase SHA-256 hex digest")
    return value


def _expected_payload_filename(cache_key: str, payload_sha256: str) -> str:
    return f"{cache_key}.{payload_sha256}.bin"


def _validate_payload_filename(
    filename: Any,
    *,
    expected_key: str,
    expected_sha256: str,
) -> str:
    if not isinstance(filename, str):
        raise CacheCorruptError("sidecar payload_filename must be a string")
    if (
        "/" in filename
        or "\\" in filename
        or ".." in filename
        or "\x00" in filename
        or Path(filename).is_absolute()
        or Path(filename).name != filename
        or not _SAFE_FILENAME_RE.match(filename)
    ):
        raise CacheCorruptError(f"unsafe or invalid payload_filename: {filename!r}")
    expected_name = _expected_payload_filename(expected_key, expected_sha256)
    if filename != expected_name:
        raise CacheCorruptError(
            f"payload_filename mismatch: stored={filename!r}, expected={expected_name!r}"
        )
    return filename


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


def _read_regular_file_nofollow(path: Path, *, label: str) -> bytes:
    """Read a regular file without following symlinks; reject symlinks/non-regular objects."""
    try:
        st = os.lstat(path)
    except FileNotFoundError as exc:
        raise CacheMissingError(f"missing {label}: {path.name}") from exc
    except OSError as exc:
        raise CacheCorruptError(f"failed to stat {label} {path.name}: {exc}") from exc

    if stat.S_ISLNK(st.st_mode):
        raise CacheCorruptError(f"unsafe {label} is a symlink: {path.name}")
    if not stat.S_ISREG(st.st_mode):
        raise CacheCorruptError(f"unsafe {label} is not a regular file: {path.name}")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise CacheCorruptError(f"unsafe {label} is a symlink: {path.name}") from exc
        if exc.errno == errno.ENOENT:
            raise CacheMissingError(f"missing {label}: {path.name}") from exc
        raise CacheCorruptError(f"failed to open {label} {path.name}: {exc}") from exc

    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise CacheCorruptError(f"unsafe {label} is not a regular file: {path.name}")
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            return handle.read()
    except CacheError:
        raise
    except OSError as exc:
        raise CacheCorruptError(f"failed to read {label} {path.name}: {exc}") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def _inspect_existing_payload(
    path: Path,
    *,
    expected_bytes: bytes,
    expected_sha256: str,
) -> str:
    """Return 'missing', 'valid', or 'corrupt'; raise CacheCorruptError for symlinks/non-regular."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return "missing"
    except OSError as exc:
        raise CacheCorruptError(f"failed to stat existing payload {path.name}: {exc}") from exc

    if stat.S_ISLNK(st.st_mode):
        raise CacheCorruptError(f"refusing to trust or follow symlink payload: {path.name}")
    if not stat.S_ISREG(st.st_mode):
        raise CacheCorruptError(f"existing payload path is not a regular file: {path.name}")

    try:
        existing = _read_regular_file_nofollow(path, label="existing payload")
    except CacheMissingError:
        return "missing"

    if (
        len(existing) == len(expected_bytes)
        and sha256_bytes(existing) == expected_sha256
        and existing == expected_bytes
    ):
        return "valid"
    return "corrupt"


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
    """Generation-based atomic byte cache with immutable content-addressed payloads."""

    def __init__(self, cache_dir: Path | str) -> None:
        self.cache_dir = Path(cache_dir)

    def _meta_path(self, cache_key: str) -> Path:
        _validate_hex_sha256(cache_key, field_name="cache_key", error_cls=CacheKeyError)
        return self.cache_dir / f"{cache_key}.meta.json"

    def _referenced_payload_filename(self, meta_path: Path) -> str | None:
        try:
            raw = _read_regular_file_nofollow(meta_path, label="cache metadata sidecar")
            sidecar = parse_strict_json_bytes(raw)
        except (CacheError, ValueError):
            return None
        if isinstance(sidecar, Mapping):
            name = sidecar.get("payload_filename")
            if isinstance(name, str) and _SAFE_FILENAME_RE.match(name):
                return name
        return None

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
        """Write an immutable payload generation and atomically commit the stable sidecar last."""
        if not isinstance(payload, bytes):
            raise CacheWriteError(f"payload must be bytes, got {type(payload).__name__}")
        validated_key, normalized_provenance = self._derive_and_check_key(
            cache_key,
            schema_version=schema_version,
            provenance=provenance,
        )
        meta_path = self._meta_path(validated_key)
        payload_sha256 = sha256_bytes(payload)
        payload_filename = _expected_payload_filename(validated_key, payload_sha256)
        payload_path = self.cache_dir / payload_filename

        sidecar = {
            "cache_format_version": CACHE_FORMAT_VERSION,
            "schema_version": schema_version,
            "cache_key": validated_key,
            "payload_filename": payload_filename,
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
        promoted_new_payload = False
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            # Track currently committed payload before touching anything.
            prior_payload_filename = self._referenced_payload_filename(meta_path)

            payload_state = _inspect_existing_payload(
                payload_path,
                expected_bytes=payload,
                expected_sha256=payload_sha256,
            )
            if payload_state in {"missing", "corrupt"}:
                # Never trust a pre-existing filename without verifying contents.
                # For missing or corrupt regular files, write and fsync a fresh temp
                # file and atomically replace payload_path before committing sidecar.
                payload_tmp = _write_temp_fsync(
                    self.cache_dir,
                    prefix=f".{validated_key}.payload.",
                    suffix=".tmp",
                    data=payload,
                )
                os.replace(payload_tmp, payload_path)
                payload_tmp = None
                promoted_new_payload = payload_state == "missing"
                _fsync_dir_best_effort(self.cache_dir)

            meta_tmp = _write_temp_fsync(
                self.cache_dir,
                prefix=f".{validated_key}.meta.",
                suffix=".tmp",
                data=sidecar_bytes,
            )
            # Generation commit point: stable sidecar replaced LAST.
            os.replace(meta_tmp, meta_path)
            meta_tmp = None
            _fsync_dir_best_effort(self.cache_dir)
        except BaseException as exc:
            if payload_tmp is not None:
                payload_tmp.unlink(missing_ok=True)
            if meta_tmp is not None:
                meta_tmp.unlink(missing_ok=True)
            if promoted_new_payload:
                # Only remove the newly promoted payload if the currently committed
                # sidecar does NOT reference it; never remove a valid live payload.
                current_ref = self._referenced_payload_filename(meta_path)
                if payload_filename not in {prior_payload_filename, current_ref}:
                    try:
                        payload_path.unlink(missing_ok=True)
                    except OSError:
                        pass
            if isinstance(exc, CacheError):
                raise
            raise CacheWriteError(f"atomic cache write failed for {validated_key}: {exc}") from exc

        return CacheEntry(
            cache_key=validated_key,
            schema_version=schema_version,
            payload_filename=payload_filename,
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
        """Validate sidecar first, then read and verify the referenced immutable payload."""
        validated_key, expected_norm_prov = self._derive_and_check_key(
            expected_key,
            schema_version=expected_schema_version,
            provenance=expected_provenance,
        )
        meta_path = self._meta_path(validated_key)
        sidecar_raw = _read_regular_file_nofollow(meta_path, label="cache metadata sidecar")
        try:
            sidecar = parse_strict_json_bytes(sidecar_raw)
        except ValueError as exc:
            raise CacheCorruptError(f"corrupt cache sidecar {meta_path.name}: {exc}") from exc

        if not isinstance(sidecar, Mapping) or set(sidecar.keys()) != _SIDECAR_KEYS:
            raise CacheCorruptError(f"invalid sidecar schema keys in {meta_path.name}")

        stored_format = sidecar["cache_format_version"]
        if not isinstance(stored_format, str):
            raise CacheCorruptError("sidecar cache_format_version must be a string")
        if stored_format != CACHE_FORMAT_VERSION:
            raise CacheSchemaMismatchError(
                f"cache format mismatch: stored={stored_format!r}, expected={CACHE_FORMAT_VERSION!r}"
            )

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

        payload_filename = _validate_payload_filename(
            sidecar["payload_filename"],
            expected_key=validated_key,
            expected_sha256=expected_sha256,
        )
        payload_path = self.cache_dir / payload_filename
        payload = _read_regular_file_nofollow(payload_path, label="referenced cache payload")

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
